"""Read back actual registered controlled model trials without inference.

Checks frozen order, exact serialized request, output scoring and every trace
event against the native ledger. No external calls and no return of raw text.
This is structural/replay verification, not independent proof of model truth.
"""
from __future__ import annotations
from collections import Counter
import hashlib,json,zipfile,tempfile
from pathlib import Path
import argparse

from factorial_protocol import load_plan,trials,make_context,serialize_request,verify_request
from factorial_runner import PLAN_SHA
from grounding import evaluate
from ngbse.ledger import Ledger,canonical

def sha(raw):return hashlib.sha256(raw).hexdigest()

def verify_trial(plan, expected, receipt, read, *, allow_fixture=False,plan_sha=PLAN_SHA):
    if receipt["trial"]!=expected or receipt["plan_sha256"]!=plan_sha:
        raise ValueError("trial plan mismatch")
    if receipt["fixture_transport"] and not allow_fixture:
        raise ValueError("fixture transport cannot be a registered trial")
    ctx=make_context(plan,expected)
    payload=read("request.json")
    if payload!=serialize_request(plan,expected,ctx) or sha(payload)!=receipt["request_sha256"]:
        raise ValueError("request bytes differ from frozen plan")
    delivered=verify_request(payload,ctx)
    if read("selected-source.txt")!=ctx["selected"].encode() or read("handoff-received.txt")!=ctx["delivered"].encode():
        raise ValueError("source/handoff bytes differ")
    if receipt["selected_source_sha256"]!=sha(ctx["selected"].encode()) or receipt["delivered_source_sha256"]!=sha(ctx["delivered"].encode()) or receipt["retrieval"]!=ctx["retrieval"]:
        raise ValueError("source or retrieval receipt differs")
    if ctx["retrieval"] is not None and json.loads(read("retrieval.json"))!=ctx["retrieval"]:
        raise ValueError("retrieval artifact differs")
    score=None
    if receipt["attempt_status"]=="response_observed":
        raw=read("response.json")
        if sha(raw)!=receipt["response_sha256"]:
            raise ValueError("response digest differs")
        envelope=json.loads(raw)
        choice=envelope["choices"][0]
        msg=choice["message"]
        try: answer=json.loads(msg.get("content",""))
        except (TypeError,ValueError):answer=None
        score=evaluate(ctx["origin"],delivered,answer,status="refused" if msg.get("refusal") else "observed",observed_source_ids=[ctx["source_label"]])
        if score!=receipt["score"] or receipt["finish_reason"]!=choice.get("finish_reason"):
            raise ValueError("recomputed score or finish reason differs")
        if receipt["model_response_observed"]==receipt["fixture_transport"]:
            raise ValueError("actual response receipt is inconsistent")
    elif receipt["model_response_observed"] or "score" in receipt:
        raise ValueError("failure counted as a scored model response")
    elif "response_sha256" in receipt and sha(read("response.json"))!=receipt["response_sha256"]:
        raise ValueError("failed response bytes differ")
    events=receipt["event_manifest"]
    if len(events)!=receipt["events"] or not 1<=len(events)<=10:
        raise ValueError("invalid event total")
    expected_stages=["origin","representation"]
    if ctx["retrieval"] is not None:expected_stages+=["retrieval_request","retrieval_result"]
    expected_stages+=["source_selection","handoff_sent","handoff_received","context","output" if score is not None else "error"]
    if [x["stage"] for x in events]!=expected_stages:
        raise ValueError("unexpected observed event chain")
    obs={}
    for i,meta in enumerate(events,1):
        event_id=f"e{i}"
        raw=read(event_id+".json");e=json.loads(raw)
        if e["run_id"]!=expected["trial_id"] or e["event_id"]!=event_id or e["parent_event_id"]!=(f"e{i-1}" if i>1 else None):
            raise ValueError("unexpected event identity or predecessor")
        if {k:e[k] for k in ("event_id","parent_event_id","stage","status","coverage","event_at","captured_at")}|{"sha256":sha(raw)} != meta:
            raise ValueError("event manifest differs")
        if e["stage"] in ("origin","representation","source_selection","handoff_sent","retrieval_result") and e["facts"]!=ctx["origin"]:
            raise ValueError("observed origin differs")
        if e["stage"] in ("handoff_received","context") and e["facts"]!=delivered:
            raise ValueError("observed input differs")
        if e["stage"]=="output" and e["coverage"]=="complete_projection":
            if not isinstance(answer,dict) or not isinstance(answer.get("facts"),dict) or e["facts"]!={k:answer["facts"].get(k) for k in ctx["origin"]}:
                raise ValueError("output projection differs")
        metadata={k:meta[k] for k in ("parent_event_id","stage","status","coverage","event_at","captured_at","sha256")}
        obs[(event_id,"capture_metadata")]=(canonical(metadata),f"sha256:{sha(raw)}#capture_metadata")
        for field,value in e["facts"].items():
            key="projection:"+field
            obs[(event_id,key)]=(canonical({"value_sha256":sha(canonical(value).encode()),"explicit_null":value is None}),f"sha256:{sha(raw)}#{key}")
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/"journal.sqlite";path.write_bytes(read("journal.sqlite"));snap=Ledger(path).read()
        actual={(x["record"],x["field"]):(x["value"],x["locator"]) for x in snap["state"]["observations"].values()}
        if snap["head"]!=receipt["ledger_head"] or snap["state"]["claims"] or actual!=obs or len(snap["state"]["attempts"])!=len(events):
            raise ValueError("native ledger differs from exact observed trace")
    return {"actual_response":receipt["model_response_observed"],"events":len(events),"score":score}

def verify_bundle(path,*,model_key,start_index,limit,plan_sha=PLAN_SHA):
    plan=load_plan(plan_sha)
    selected=trials(plan,model_key)[start_index:start_index+limit]
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        if len(names)!=len(set(names)) or len(names)>400 or any(x.file_size>4*1024*1024 for x in z.infolist()) or z.testzip() is not None:
            raise ValueError("invalid evidence archive")
        manifest=json.loads(z.read("manifest.json"))
        if set(manifest)!=(set(names)-{"manifest.json"}):
            raise ValueError("manifest coverage differs")
        for name,expected in manifest.items():
            raw=z.read(name)
            if expected!={"bytes":len(raw),"sha256":sha(raw)}:raise ValueError("evidence member differs")
        batch=json.loads(z.read("batch.json"))
        if batch["plan_sha256"]!=plan_sha or batch["start_index"]!=start_index or batch["next_index"]!=start_index+len(selected) or batch["attempted_trials"]!=len(selected) or batch["model"]!=plan["registered_models"][model_key] or len(batch["trials"])!=len(selected):
            raise ValueError("batch plan differs")
        counts=Counter()
        expected_names={"manifest.json","batch.json"}
        for trial,receipt in zip(selected,batch["trials"]):
            prefix=trial["trial_id"]+"/"
            def read(name):
                expected_names.add(prefix+name)
                return z.read(prefix+name)
            if json.loads(read("receipt.json"))!=receipt:raise ValueError("trial receipt differs")
            checked=verify_trial(plan,trial,receipt,read,plan_sha=plan_sha)
            counts["attempts"]+=1; counts["responses"]+=int(checked["actual_response"]); counts["events"]+=checked["events"]
        if counts["responses"]!=batch["actual_model_responses"] or set(names)!=expected_names:
            raise ValueError("unaccounted evidence members or model-response count")
    return dict(counts)|{"journals_verified":counts["attempts"],"members_verified":len(names),"archive_sha256":sha(Path(path).read_bytes()),"plan_sha256":plan_sha}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--bundle",required=True);p.add_argument("--model-key",required=True);p.add_argument("--start-index",type=int,required=True);p.add_argument("--limit",type=int,required=True);p.add_argument("--plan-sha",default=PLAN_SHA);a=p.parse_args()
    print(json.dumps(verify_bundle(a.bundle,model_key=a.model_key,start_index=a.start_index,limit=a.limit,plan_sha=a.plan_sha),indent=2))
