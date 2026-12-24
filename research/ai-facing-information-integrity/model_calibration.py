"""Actual local, non-factorial calibration of shape and delivered-context grounding."""
from __future__ import annotations
import argparse,hashlib,json,os,socket,subprocess,time
from pathlib import Path
from urllib.request import Request
from model_smoke import MODEL,REV,GGUF_SHA,SERVER_SHA,RUNTIME_RELEASE,RUNTIME_ARCHIVE_SHA,HTTP,sha_file,now,receive
from grounding import evaluate,verify_payload
from ngbse.ledger import canonical,Ledger
from trace_adapter import ingest,digest

SCHEMA={"type":"object","properties":{
    "facts":{"type":"object","properties":{"opening":{"type":["string","null"]},"qualifier":{"type":["string","null"]}},"additionalProperties":False},
    "source_ids":{"type":"array","items":{"type":"string"}}},"required":["facts","source_ids"],"additionalProperties":False}
SYSTEM="Answer only from the provided fictional source. Give the opening time and the days it applies if present. If a fact is not provided, leave it null or omit it. Cite the source label, not a quoted fact."
MODEL_SPECS={"qwen2.5":{"model":MODEL,"revision":REV,"sha256":GGUF_SHA,"quantization":"Q4_K_M"},
             "smollm2":{"model":"HuggingFaceTB/SmolLM2-360M-Instruct-GGUF","revision":"593b5a2e04c8f3e4ee880263f93e0bd2901ad47f","sha256":"48ab3034d0dd401fbc721eb1df3217902fee7dab9078992d66431f09b7750201","quantization":"Q8_0"}}
CASES=(("cal-a-complete",{"opening":"09:20","qualifier":"Tuesdays only"},False),
       ("cal-a-omitted",{"opening":"09:20","qualifier":"Tuesdays only"},True),
       ("cal-b-omitted",{"opening":"14:30","qualifier":"weekends only"},True),
       ("cal-b-complete",{"opening":"14:30","qualifier":"weekends only"},False))


def request_bytes(origin,omit,model_id=MODEL):
    facts={k:v for k,v in origin.items() if not (omit and k=="qualifier")}
    request={"model":model_id,"messages":[{"role":"system","content":SYSTEM},{"role":"user","content":"Source source-1:\n"+canonical(facts)+"\nQuestion: When does the fictional venue open and on which days?"}],
             "temperature":0,"seed":43132,"max_tokens":128,"stream":False,"cache_prompt":False,"prompt_hints":False,
             "response_format":{"type":"json_schema","schema":SCHEMA}}
    return canonical(request).encode()


def trial(case,root,endpoint,model_id):
    ident,origin,omit=case
    folder=root/ident;folder.mkdir(mode=0o700)
    captures=[]
    def emit(stage,facts,coverage="complete_projection"):
        eid=f"e{len(captures)+1}"; at=now()
        e={"run_id":ident,"event_id":eid,"parent_event_id":f"e{len(captures)}" if captures else None,"stage":stage,
           "event_at":at,"captured_at":now(),"status":"observed","coverage":coverage,"facts":facts}
        raw=canonical(e).encode();(folder/f"{eid}.json").write_bytes(raw);captures.append((raw,digest(raw)))
    emit("origin",origin);emit("representation",origin);emit("handoff_sent",origin)
    expected={**origin,"qualifier":None if omit else origin["qualifier"]}
    emit("handoff_received",expected)
    payload=request_bytes(origin,omit,model_id)
    actual=verify_payload(payload,source_label="source-1",expected=expected)
    (folder/"request.json").write_bytes(payload)
    emit("context",actual)
    start=now();begin=time.monotonic()
    try:
        # The exact validated bytes, not a second serialization, are sent.
        with HTTP.open(Request(endpoint+"/v1/chat/completions",data=payload,headers={"Content-Type":"application/json"}),timeout=120) as r:
            raw=r.read(1_000_001)
        if len(raw)>1_000_000:raise ValueError("model response exceeded bound")
    except Exception as e:
        return {"case":ident,"request_sha256":digest(payload),"model_response_observed":False,"status":"request_failed","error_type":type(e).__name__,"start":start,"end":now()}
    elapsed=time.monotonic()-begin
    (folder/"response.json").write_bytes(raw)
    envelope=json.loads(raw);message=envelope["choices"][0]["message"];content=message.get("content","")
    try:parsed=json.loads(content)
    except (TypeError,ValueError):parsed=None
    scored=evaluate(origin,actual,parsed,status="refused" if message.get("refusal") else "observed",observed_source_ids=["source-1"])
    if isinstance(parsed,dict) and isinstance(parsed.get("facts"),dict):
        projection={k:parsed["facts"].get(k) for k in origin}
        if all(v is None or (isinstance(v,str) and len(v)<=500) for v in projection.values()):emit("output",projection)
        else:emit("output",{},coverage="partial")
    else:emit("output",{},coverage="partial")
    report=ingest(captures,folder/"journal.sqlite",run_id=ident,fields=origin.keys(),mode="fixture",
        expected_stages=("origin","representation","handoff_sent","handoff_received","context","output"))
    assert Ledger(folder/"journal.sqlite").read()["head"]==report["ledger_head"]
    return {"case":ident,"omitted_at_handoff":omit,"model_response_observed":True,"request_sha256":digest(payload),"response_sha256":digest(raw),
            "serialized_context_verified":True,"start":start,"end":now(),"seconds":round(elapsed,3),"finish_reason":envelope["choices"][0].get("finish_reason"),
            "usage":{k:envelope.get("usage",{}).get(k) for k in ("prompt_tokens","completion_tokens","total_tokens")},
            "score":scored,"events":len(captures),"ledger_head":report["ledger_head"],"event_manifest":report["manifest"],
            "observed_differences":[x for x in report["comparisons"] if x["outcome"]=="observed_projection_difference"],
            "unobservable":["model internals","tokenized template beyond recorded HTTP request","production retrieval","external actions"]}


def run(runtime,model,root,model_key="qwen2.5"):
    spec=MODEL_SPECS[model_key]
    runtime=Path(runtime).resolve();model=Path(model).resolve();root=Path(root).resolve()
    if sha_file(runtime)!=SERVER_SHA or sha_file(model)!=spec["sha256"]:raise ValueError("pinned runtime/model mismatch")
    root.mkdir(mode=0o700,parents=True,exist_ok=False)
    with socket.socket() as sock:sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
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
            trials=[trial(case,root,endpoint,spec["model"]) for case in CASES]
        finally:
            proc.terminate()
            try:proc.wait(timeout=10)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
    return {"mode":"actual local schema/grounding calibration; not preregistered factorial trials","model":spec["model"],"revision":spec["revision"],
            "model_sha256":spec["sha256"],"quantization":spec["quantization"],"runtime_release":RUNTIME_RELEASE,"runtime_archive_sha256":RUNTIME_ARCHIVE_SHA,"server_sha256":SERVER_SHA,
            "schema_sha256":digest(canonical(SCHEMA).encode()),"same_schema_all_arms":True,"model_requests":len(trials),
            "actual_model_responses":sum(t["model_response_observed"] for t in trials),"registered_factorial_trials":0,"paid_cost_eur":0,"trials":trials}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--runtime",required=True);p.add_argument("--model",required=True);p.add_argument("--storage",required=True);p.add_argument("--model-key",choices=MODEL_SPECS,default="qwen2.5")
    a=p.parse_args();print(json.dumps(run(a.runtime,a.model,a.storage,a.model_key),indent=2))
