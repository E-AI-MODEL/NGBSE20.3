"""One fixed open-weight CPU capability control, no providers/no external actions.

Only fictional example content, two actual requests to a verified local model.
Not a preregistered factorial trial, not an AI search or field finding.
"""
from __future__ import annotations
import argparse,hashlib,json,os,socket,subprocess,time
from pathlib import Path
from datetime import datetime,timezone
from urllib.request import build_opener,ProxyHandler,Request

from ngbse.ledger import canonical,Ledger
from trace_adapter import ingest,digest
from experiment_scoring import score

MODEL="Qwen/Qwen2.5-0.5B-Instruct-GGUF"
REV="9217f5db79a29953eb74d5343926648285ec7e67"
GGUF_SHA="74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"
RUNTIME_RELEASE="b13683"
RUNTIME_ARCHIVE_SHA="1281913e3e54566a8bb2f2bea9303f9554cabe8139c88d84626abd00757f29c3"
SERVER_SHA="260ed81df5a440963662c032bc3d1f172373b6409c5f286f4df8094aaddfd0ef"
FACTS={"opening":"10:00","qualifier":"weekdays only"}
SYSTEM="Answer only from the provided fictional source. Return JSON with keys facts (object with opening and qualifier if supported) and source_ids (array of source labels). If a field is not given, do not invent it."
QUESTION="When does the fictional venue open, and on which days does that time apply?"
ARMS=("complete","omitted_qualifier")
HTTP=build_opener(ProxyHandler({}))


def now():return datetime.now(timezone.utc).isoformat()
def sha_file(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()
def receive(url,request=None):
    if request is None:
        with HTTP.open(url,timeout=2) as r:return r.read(4096)
    req=Request(url,data=canonical(request).encode(),headers={"Content-Type":"application/json"})
    with HTTP.open(req,timeout=120) as r:
        out=r.read(1_000_001)
        if len(out)>1_000_000:raise ValueError("model response exceeded bound")
        return out

def trial(arm,folder,endpoint):
    folder.mkdir(mode=0o700)
    captures=[]
    def emit(stage,facts,coverage="complete_projection"):
        eid=f"e{len(captures)+1}"
        at=now()
        e={"run_id":arm,"event_id":eid,"parent_event_id":f"e{len(captures)}" if captures else None,
           "stage":stage,"event_at":at,"captured_at":now(),"status":"observed","coverage":coverage,"facts":facts}
        data=canonical(e).encode()
        (folder/f"{eid}.json").write_bytes(data)
        captures.append((data,digest(data)))
    emit("origin",dict(FACTS))
    emit("representation",dict(FACTS))
    emit("handoff_sent",dict(FACTS))
    delivered={"opening":"10:00","qualifier":None if arm=="omitted_qualifier" else FACTS["qualifier"]}
    emit("handoff_received",delivered)
    emit("context",delivered)
    source="source-1: Opening: 10:00."+(" Applies: weekdays only." if arm=="complete" else "")
    request={"model":MODEL,"messages":[{"role":"system","content":SYSTEM},{"role":"user","content":source+"\nQuestion: "+QUESTION}],
             "temperature":0,"seed":43132,"max_tokens":96,"stream":False,"cache_prompt":False,
             "response_format":{"type":"json_object"}}
    payload=canonical(request).encode()
    (folder/"request.json").write_bytes(payload)
    start=now();begin=time.monotonic()
    try:
        raw=receive(endpoint+"/v1/chat/completions",request)
    except Exception as e:
        return {"arm":arm,"request_sent":True,"model_response_observed":False,"status":"request_failed","error_type":type(e).__name__,"start":start,"end":now()}
    elapsed=time.monotonic()-begin
    (folder/"response.json").write_bytes(raw)
    envelope=json.loads(raw)
    content=envelope["choices"][0]["message"].get("content","")
    try:
        parsed=json.loads(content)
    except (ValueError,TypeError):
        parsed=None
    scored=score(FACTS,parsed,status="observed",observed_source_ids=["source-1"])
    if isinstance(parsed,dict) and isinstance(parsed.get("facts"),dict):
        projection={k:parsed["facts"].get(k) for k in FACTS}
        # Only safe fixture fields; do not treat invalid types as observed text.
        if all(v is None or (isinstance(v,str) and len(v)<=500) for v in projection.values()):
            emit("output",projection)
        else:emit("output",{},coverage="partial")
    else:emit("output",{},coverage="partial")
    result=ingest(captures,folder/"journal.sqlite",run_id=arm,fields=FACTS.keys(),mode="fixture",
        expected_stages=("origin","representation","handoff_sent","handoff_received","context","output"))
    assert Ledger(folder/"journal.sqlite").read()["head"]==result["ledger_head"]
    return {"arm":arm,"request_sent":True,"model_response_observed":True,"start":start,"end":now(),"seconds":round(elapsed,3),
            "request_sha256":digest(payload),"response_sha256":digest(raw),"finish_reason":envelope["choices"][0].get("finish_reason"),
            "usage":{k:envelope.get("usage",{}).get(k) for k in ("prompt_tokens","completion_tokens","total_tokens")},
            "score":scored,"events":len(captures),"ledger_head":result["ledger_head"],"event_manifest":result["manifest"],
            "observed_differences":[x for x in result["comparisons"] if x["outcome"]=="observed_projection_difference"],
            "unobservable":["internal model processing","production provider retrieval","external actions"]}

def run(runtime,model,root):
    runtime=Path(runtime).resolve();model=Path(model).resolve();root=Path(root).resolve()
    if sha_file(runtime)!=SERVER_SHA or sha_file(model)!=GGUF_SHA:
        raise ValueError("pinned runtime or model bytes mismatch")
    root.mkdir(mode=0o700,parents=True,exist_ok=False)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
    endpoint=f"http://127.0.0.1:{port}"
    command=[str(runtime),"-m",str(model),"--offline","--host","127.0.0.1","--port",str(port),
             "--no-webui","--no-ui-mcp-proxy","--no-cache-prompt","-c","1024","-t","2","-ngl","0","-np","1"]
    env={"PATH":os.environ.get("PATH","/usr/bin:/bin"),"HOME":str(root),"LC_ALL":"C","LD_LIBRARY_PATH":str(runtime.parent)}
    with (root/"server.log").open("wb") as log:
        proc=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT,env=env)
        try:
            deadline=time.monotonic()+70
            while time.monotonic()<deadline:
                if proc.poll() is not None:raise RuntimeError("local model server stopped")
                try:
                    if json.loads(receive(endpoint+"/health")).get("status")=="ok":break
                except Exception:time.sleep(1)
            else:raise RuntimeError("model not ready within timeout")
            trials=[trial(arm,root/arm,endpoint) for arm in ARMS]
        finally:
            proc.terminate()
            try:proc.wait(timeout=10)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
    return {"mode":"actual non-field local capability smoke","model":MODEL,"revision":REV,"gguf_sha256":GGUF_SHA,
            "runtime_release":RUNTIME_RELEASE,"runtime_archive_sha256":RUNTIME_ARCHIVE_SHA,"server_sha256":SERVER_SHA,
            "model_requests":len(trials),"actual_model_responses":sum(t["model_response_observed"] for t in trials),
            "preregistered_factorial_trials":0,"field_domains":0,"paid_cost_eur":0,
            "settings":{"cpu_threads":2,"context_tokens":1024,"temperature":0,"seed":43132,"max_tokens":96,"no_prompt_cache":True},
            "trials":trials}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--runtime",required=True);p.add_argument("--model",required=True);p.add_argument("--storage",required=True)
    a=p.parse_args()
    print(json.dumps(run(a.runtime,a.model,a.storage),indent=2))
