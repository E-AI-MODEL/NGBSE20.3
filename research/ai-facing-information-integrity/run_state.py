"""Pure checked state transitions for a branch-scoped run lease.

The caller must commit the returned state using a non-force, expected-head
Git ref update. A local state transformation alone does not acquire a lease.
Stale runs are not silently expired: reconcile the actual owner before release.
"""
from __future__ import annotations
from copy import deepcopy
from datetime import datetime
import re

SHA = re.compile(r"[a-f0-9]{40}\Z")

def _utc(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.utcoffset() is None or dt.utcoffset().total_seconds() != 0:
        raise ValueError("UTC timestamp required")
    return dt

def acquire(state, *, lease_id, parent_commit, started_at):
    if state.get("active_run") is not None:
        raise RuntimeError("Run lease already held; reconcile, do not overlap")
    if not SHA.fullmatch(parent_commit) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", lease_id):
        raise ValueError("Invalid run lease identity")
    _utc(started_at)
    out = deepcopy(state)
    out["active_run"] = {"lease_id":lease_id, "parent_commit":parent_commit,
        "started_at":started_at, "number":state["run_number"]+1}
    return out

def finish(state, *, lease_id, ended_at, counters, validation, retrospective=None, targeted_content=None):
    active=state.get("active_run")
    if not active or active["lease_id"] != lease_id:
        raise RuntimeError("Unknown or wrong run lease")
    if _utc(ended_at)<_utc(active["started_at"]):
        raise ValueError("End before start")
    required={"new_domains","new_representations","confirmed_findings","new_candidates",
              "new_targeted_domains","new_broad_representations","new_targeted_representations",
              "overlap_domains"}
    if set(counters)!=required or any(type(x) is not int or x<0 for x in counters.values()):
        raise ValueError("Non-negative exact integer counters required")
    new=counters["new_domains"]
    targeted=counters["new_targeted_domains"]
    overlap=counters["overlap_domains"]
    if overlap>min(new,targeted) or new+targeted-overlap>500:
        raise ValueError("Combined distinct domain budget exceeded")
    if (new or counters["new_broad_representations"] or overlap) and not state["gate"]["broad_collection"]:
        raise ValueError("Broad field acquisition gate closed")
    if (targeted or counters["new_targeted_representations"]) and not state["gate"]["broad_collection"] and targeted_content is None:
        raise ValueError("Targeted field acquisition requires a separately admitted content receipt")
    if counters["new_representations"] != counters["new_broad_representations"] + counters["new_targeted_representations"]:
        raise ValueError("Representation counts must have exclusive sample attribution")
    if new+state["broad"]["new_unique_domains_processed"]>state["broad"]["target_unique_domains"]:
        raise ValueError("Broad target exceeded")
    if counters["confirmed_findings"]:
        raise ValueError("Finding counters need a separate independent evidence review before promotion")
    if not isinstance(validation,str) or not validation:
        raise ValueError("Validation status required")
    out=deepcopy(state)
    if targeted_content is not None:
        expected={"unit","representations","selection_sha256","bundle_sha256","publisher_revision","proof_ref","verified_projections"}
        if set(targeted_content)!=expected or new or overlap or retrospective is not None:
            raise ValueError("Targeted publisher content pilot is an exclusive lane")
        admitted=state["gate"].get("targeted_content_admitted_units",[])
        unit=targeted_content["unit"]
        if unit not in admitted or targeted!=1 or type(targeted_content["representations"]) is not int or not 1<=targeted_content["representations"]<=2 or targeted_content["representations"]!=counters["new_targeted_representations"]:
            raise ValueError("Targeted unit or representation count not admitted")
        if type(targeted_content["verified_projections"]) is not int or targeted_content["verified_projections"]<targeted_content["representations"]:
            raise ValueError("Targeted proof projections missing")
        if any(not isinstance(targeted_content[k],str) or not re.fullmatch(r"[a-f0-9]{64}",targeted_content[k]) for k in ("selection_sha256","bundle_sha256")) or not isinstance(targeted_content["publisher_revision"],str) or not SHA.fullmatch(targeted_content["publisher_revision"]) or not isinstance(targeted_content["proof_ref"],str) or not targeted_content["proof_ref"]:
            raise ValueError("Targeted provenance missing")
        receipts=out.setdefault("targeted_content_receipts",[])
        if any(r["unit"]==unit or r["selection_sha256"]==targeted_content["selection_sha256"] for r in receipts):
            raise ValueError("Previously counted targeted unit; repeats are longitudinal only")
        receipts.append(deepcopy(targeted_content))
    if retrospective is not None:
        required_retro={"batch_number","units_assessed","matched_any","matched_both","native_observations",
                         "selection_sha256","bundle_sha256","source_revision","verified_source_rows","proof_ref"}
        if set(retrospective)!=required_retro:
            raise ValueError("Incomplete retrospective metadata receipt")
        if not state["gate"].get("retrospective_metadata",False):
            raise ValueError("Retrospective metadata gate closed")
        if new or targeted or counters["new_representations"]:
            raise ValueError("Use a separate run lane; combined distinct-domain budget")
        retro=out.setdefault("retrospective_metadata",{"units_assessed":0,"matched_any":0,"matched_both":0,"native_observations":0,"batches":[]})
        for k in ("batch_number","units_assessed","matched_any","matched_both","native_observations","verified_source_rows"):
            if type(retrospective[k]) is not int or retrospective[k]<0:
                raise ValueError("Invalid retrospective counts")
        n=retrospective["units_assessed"];any_=retrospective["matched_any"];both=retrospective["matched_both"]
        if not 1<=n<=500 or not 0<=both<=any_<=n or retrospective["native_observations"]!=any_+both or retrospective["verified_source_rows"]!=retrospective["native_observations"]:
            raise ValueError("Retrospective metadata bounds or readback mismatch")
        if retrospective["batch_number"]!=len(retro["batches"])+1 or retro["units_assessed"]+n>100000:
            raise ValueError("Retrospective batch overlap or target exceeded")
        for k in ("selection_sha256","bundle_sha256"):
            if not isinstance(retrospective[k],str) or not re.fullmatch(r"[a-f0-9]{64}",retrospective[k]):
                raise ValueError("Missing retrospective digest")
        if not SHA.fullmatch(retrospective["source_revision"]) or not isinstance(retrospective["proof_ref"],str) or not retrospective["proof_ref"]:
            raise ValueError("Missing retrospective source/proof")
        if any(x["selection_sha256"]==retrospective["selection_sha256"] for x in retro["batches"]):
            raise ValueError("Repeated retrospective batch")
        for k in ("units_assessed","matched_any","matched_both","native_observations"):
            retro[k]+=retrospective[k]
        retro["batches"].append(deepcopy(retrospective))
    out["run_number"]=active["number"]
    out["active_run"]=None
    out["broad"]["new_unique_domains_processed"]+=new
    out["broad"]["new_usable_representations"]=out["broad"].get("new_usable_representations",0)+counters["new_broad_representations"]
    out["targeted"]["new_domains_processed"]+=targeted
    out["targeted"]["new_usable_representations"]+=counters["new_targeted_representations"]
    out["research_candidates"]+=counters["new_candidates"]
    out["last_updated_at"]=ended_at
    record={**active,"ended_at":ended_at,**counters,"validation":validation}
    if retrospective is not None:
        record["retrospective_metadata"]=deepcopy(retrospective)
    if targeted_content is not None:
        record["targeted_content"]=deepcopy(targeted_content)
    return out,record
