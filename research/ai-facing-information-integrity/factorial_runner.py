"""Bounded registered fictional factorial trial runner for verified local models.

No external network or actions, only loopback model server; no raw output in
public summaries. Each actual trial gets its own immutable local directory.
"""
from __future__ import annotations
import argparse,json,os,socket,subprocess,time
from pathlib import Path
from urllib.request import Request
from model_smoke import HTTP,SERVER_SHA,RUNTIME_RELEASE,RUNTIME_ARCHIVE_SHA,sha_file,now,receive
from factorial_protocol import load_plan,trials,make_context,serialize_request,verify_request,PLAN_SHA,AMENDMENT_SHA
from grounding import evaluate
from trace_adapter import ingest,digest
from ngbse.ledger import canonical,Ledger


def save(path,data):
    if not isinstance(data,bytes):data=(canonical(data)+"\n").encode()
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"wb") as stream:stream.write(data);stream.flush();os.fsync(stream.fileno())


def one_trial(plan,trial,folder,endpoint,transport=None,*,plan_sha=PLAN_SHA):
    """Transport injection for deterministic fixture tests only; CLI uses local HTTP."""
    folder.mkdir(mode=0o700,parents=True,exist_ok=False)
    ctx=make_context(plan,trial)
    captures=[]
    def emit(stage,facts,coverage="complete_projection"):
        eid=f"e{len(captures)+1}"; at=now()
        e={"run_id":trial["trial_id"],"event_id":eid,"parent_event_id":f"e{len(captures)}" if captures else None,"stage":stage,
           "event_at":at,"captured_at":now(),"status":"observed","coverage":coverage,"facts":facts}
        raw=canonical(e).encode();save(folder/f"{eid}.json",raw);captures.append((raw,digest(raw)))
    emit("origin",ctx["origin"]);emit("representation",ctx["origin"])
    save(folder/"selected-source.txt",ctx["selected"].encode())
    if ctx["retrieval"] is not None:
        save(folder/"retrieval.json",ctx["retrieval"]);emit("retrieval_request",{},coverage="partial");emit("retrieval_result",ctx["origin"])
    emit("source_selection",ctx["origin"])
    emit("handoff_sent",ctx["origin"]);save(folder/"handoff-received.txt",ctx["delivered"].encode());emit("handoff_received",ctx["context"])
    payload=serialize_request(plan,trial,ctx)
    verified=verify_request(payload,ctx)
    save(folder/"request.json",payload);emit("context",verified)
    start=now();begin=time.monotonic()
    receipt={"plan_sha256":plan_sha,"trial":trial,"request_sha256":digest(payload),"serialized_context_verified":True,
             "selected_source_sha256":digest(ctx["selected"].encode()),"delivered_source_sha256":digest(ctx["delivered"].encode()),
             "retrieval":ctx["retrieval"],"start":start,"fixture_transport":transport is not None}
    try:
        if transport is None:
            with HTTP.open(Request(endpoint+"/v1/chat/completions",data=payload,headers={"Content-Type":"application/json"}),timeout=120) as r:
                raw=r.read(1_000_001)
        else:
            raw=transport(payload)
        if not isinstance(raw,bytes) or len(raw)>1_000_000:raise ValueError("response outside bound")
        save(folder/"response.json",raw)
        receipt["response_sha256"]=digest(raw)
        envelope=json.loads(raw);reply=envelope["choices"][0]["message"]
        try:parsed=json.loads(reply.get("content",""))
        except (TypeError,ValueError):parsed=None
        score=evaluate(ctx["origin"],verified,parsed,status="refused" if reply.get("refusal") else "observed",observed_source_ids=[ctx["source_label"]])
        receipt.update(model_response_observed=transport is None,attempt_status="response_observed",
            score=score,finish_reason=envelope["choices"][0].get("finish_reason"),
            usage={k:envelope.get("usage",{}).get(k) for k in ("prompt_tokens","completion_tokens","total_tokens")})
        if isinstance(parsed,dict) and isinstance(parsed.get("facts"),dict):
            projection={k:parsed["facts"].get(k) for k in ctx["origin"]}
            if all(v is None or (isinstance(v,str) and len(v)<=500) for v in projection.values()):emit("output",projection)
            else:emit("output",{},coverage="partial")
        else:emit("output",{},coverage="partial")
    except Exception as e:
        receipt.update(model_response_observed=False,attempt_status="failed_or_unparseable_envelope",error_type=type(e).__name__)
        emit("error",{},coverage="partial")
    report=ingest(captures,folder/"journal.sqlite",run_id=trial["trial_id"],fields=ctx["origin"].keys(),mode="fixture",
        expected_stages=("origin","representation","source_selection","handoff_sent","handoff_received","context","output"))
    assert Ledger(folder/"journal.sqlite").read()["head"]==report["ledger_head"]
    receipt.update(end=now(),seconds=round(time.monotonic()-begin,3),events=len(captures),
                   ledger_head=report["ledger_head"],event_manifest=report["manifest"],
                   observed_differences=[x for x in report["comparisons"] if x["outcome"]=="observed_projection_difference"],
                   unreported_stages=report["unreported_expected_stages"],
                   unobservable=["model internals","tokenized template beyond recorded HTTP request","production retrieval","external actions"])
    save(folder/"receipt.json",receipt)
    return receipt


def run(runtime,model,root,model_key,start_index,limit,plan_sha):
    if plan_sha not in {PLAN_SHA,AMENDMENT_SHA}:raise ValueError("registered plan hash mismatch")
    if type(start_index) is not int or type(limit) is not int or not 0<=start_index<200 or not 1<=limit<=20:
        raise ValueError("bounded 0-based plan position and batch size 1..20 required")
    plan=load_plan(plan_sha)
    spec=plan["registered_models"][model_key];ordered=trials(plan,model_key)
    selected=ordered[start_index:start_index+limit]
    runtime=Path(runtime).resolve();model=Path(model).resolve();root=Path(root).resolve()
    if sha_file(runtime)!=SERVER_SHA or sha_file(model)!=spec["sha256"]:raise ValueError("verified runtime/model bytes mismatch")
    root.mkdir(mode=0o700,parents=True,exist_ok=True)
    if root.stat().st_mode & 0o077:raise ValueError("private storage required")
    # Never overwrite or silently repeat an attempted trial. Caller reconciles
    # interrupted partial attempts against receipts before changing its cursor.
    if any((root/t["trial_id"]).exists() for t in selected):raise ValueError("trial already exists; reconcile receipt")
    with socket.socket() as sock:sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
    endpoint=f"http://127.0.0.1:{port}";settings=plan["model_sampling"]
    command=[str(runtime),"-m",str(model),"--offline","--host","127.0.0.1","--port",str(port),
             "--no-webui","--no-ui-mcp-proxy","--no-cache-prompt","-c",str(settings["context_tokens"]),"-t",str(settings["cpu_threads"]),"-ngl","0","-np","1"]
    env={"PATH":os.environ.get("PATH","/usr/bin:/bin"),"HOME":str(root),"LC_ALL":"C","LD_LIBRARY_PATH":str(runtime.parent)}
    with (root/f"server-{start_index:03d}.log").open("xb") as log:
        proc=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT,env=env)
        try:
            deadline=time.monotonic()+70
            while time.monotonic()<deadline:
                if proc.poll() is not None:raise RuntimeError("local model server stopped")
                try:
                    if json.loads(receive(endpoint+"/health")).get("status")=="ok":break
                except Exception:time.sleep(1)
            else:raise RuntimeError("model not ready within timeout")
            receipts=[one_trial(plan,t,root/t["trial_id"],endpoint,plan_sha=plan_sha) for t in selected]
        finally:
            proc.terminate()
            try:proc.wait(timeout=10)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
    summary={"mode":"registered fictional factorial trial batch","plan_sha256":plan_sha,"model":spec,"runtime_release":RUNTIME_RELEASE,
             "runtime_archive_sha256":RUNTIME_ARCHIVE_SHA,"server_sha256":SERVER_SHA,"start_index":start_index,
             "next_index":start_index+len(receipts),"actual_model_responses":sum(r["model_response_observed"] for r in receipts),
             "attempted_trials":len(receipts),"paid_cost_eur":0,"field_domains":0,"trials":receipts}
    save(root/f"batch-{start_index:03d}.json",summary)
    return summary

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--runtime",required=True);p.add_argument("--model",required=True);p.add_argument("--storage",required=True);p.add_argument("--model-key",required=True);p.add_argument("--start-index",type=int,required=True);p.add_argument("--limit",type=int,required=True);p.add_argument("--plan-sha",required=True)
    a=p.parse_args();print(json.dumps(run(a.runtime,a.model,a.storage,a.model_key,a.start_index,a.limit,a.plan_sha),indent=2))
