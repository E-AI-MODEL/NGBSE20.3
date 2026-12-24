"""Instrumented, non-model controlled experiment; synthetic content, actual execution.

This is not a provider behavior study. Every emitted event is recorded at the
actual function boundary. A deliberately uninstrumented hop is unknown.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from collections import Counter

from ngbse.ledger import Ledger, canonical
from trace_adapter import ingest, digest

FACTS={"opening":"10:00","qualifier":"weekdays only"}
FIELDS=tuple(FACTS)
ARMS=("complete","representation_omission","handoff_omission","unobserved_handoff","unobserved_handoff_omission")


def now():
    return datetime.now(timezone.utc).isoformat()


def trial(arm, root):
    if arm not in ARMS:
        raise ValueError("unknown control arm")
    folder=Path(root)/arm
    folder.mkdir(mode=0o700,parents=True,exist_ok=False)
    captured=[]
    def emit(stage, facts):
        # Record actual function arguments/results, not a reconstruction.
        eid=f"e{len(captured)+1}"
        at=now()
        event={"run_id":arm,"event_id":eid,"parent_event_id":f"e{len(captured)}" if captured else None,
               "stage":stage,"event_at":at,"captured_at":now(),"status":"observed",
               "coverage":"complete_projection","facts":{k:facts.get(k) for k in FIELDS}}
        raw=canonical(event).encode()
        (folder/f"{eid}.json").write_bytes(raw)
        captured.append((raw,digest(raw)))
    origin=dict(FACTS)
    emit("origin",origin)
    representation=dict(origin)
    if arm=="representation_omission":
        representation.pop("qualifier")
    emit("representation",representation)
    retrieved=dict(representation)
    emit("retrieval_result",retrieved)
    emit("context",retrieved)
    handoff=dict(retrieved)
    emit("handoff_sent",handoff)
    if arm in {"handoff_omission","unobserved_handoff_omission"}:
        handoff.pop("qualifier")
    if arm not in {"unobserved_handoff","unobserved_handoff_omission"}:
        emit("handoff_received",handoff)
    result=dict(handoff)
    emit("output",result)
    report=ingest(captured,folder/"journal.sqlite",run_id=arm,fields=FIELDS,mode="fixture",
        expected_stages=("origin","representation","retrieval_result","context","handoff_sent","handoff_received","output"))
    head=Ledger(folder/"journal.sqlite").read()["head"]
    assert head==report["ledger_head"]
    # Independent reference compares actual returned values to predeclared facts, not model self-assessment.
    differences=[{"from":r["from"],"to":r["to"],"field":r["field"]} for r in report["comparisons"] if r["outcome"]=="observed_projection_difference"]
    # Do not localize a parent-to-output gap across an unrecorded stage. Only declared adjacent boundaries are resolved.
    expected={"complete":[], "representation_omission":[{"from":"e1","to":"e2","field":"qualifier"}],
        "handoff_omission":[{"from":"e5","to":"e6","field":"qualifier"}],"unobserved_handoff":[],
        "unobserved_handoff_omission":[{"from":"e5","to":"e6","field":"qualifier"}]}
    assert differences==expected[arm]
    assert ("handoff_received" in report["unreported_expected_stages"])==(arm in {"unobserved_handoff","unobserved_handoff_omission"})
    correct=all(result.get(k)==v for k,v in FACTS.items())
    return {"arm":arm,"events":len(captured),"event_manifest":report["manifest"],"comparisons":dict(Counter(r["outcome"] for r in report["comparisons"])),
            "differences":differences,"missing_stages":report["unreported_expected_stages"],
            "difference_localization":"unresolved_between_send_and_output" if arm=="unobserved_handoff_omission" else ("observed_edge" if differences else "no_observed_difference"),"all_reference_fields_correct":correct,
            "ledger_head":head,"model_calls":0,"fixture_only":True}


def run(root):
    root=Path(root)
    root.mkdir(mode=0o700,parents=True,exist_ok=True)
    return {"synthetic_facts":True,"instrumented_deterministic_trials":[trial(k,root) for k in ARMS],
            "actual_model_runs":0,"field_domains":0,"confirmed_field_findings":0,
            "interpretation":"Controlled software transformations only; no provider telemetry or hidden model reasoning."}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("storage")
    a=p.parse_args()
    print(json.dumps(run(a.storage),indent=2))
