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

def finish(state, *, lease_id, ended_at, counters, validation, retrospective=None, targeted_content=None, passive_observation=None, targeted_content_batch=None):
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
    if (targeted or counters["new_targeted_representations"]) and not state["gate"]["broad_collection"] and targeted_content is None and targeted_content_batch is None:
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
    if targeted_content_batch is not None and targeted_content is not None:
        raise ValueError("Choose one targeted receipt format")
    batch=targeted_content_batch if targeted_content_batch is not None else ([targeted_content] if targeted_content is not None else None)
    if batch is not None:
        if not isinstance(batch,list) or not batch or len(batch)!=targeted or new or overlap or retrospective is not None or passive_observation is not None:
            raise ValueError("Targeted publisher content pilot is an exclusive lane")
        expected={"unit","representations","selection_sha256","bundle_sha256","publisher_revision","proof_ref","verified_projections"}
        admitted=state["gate"].get("targeted_content_admitted_units",[])
        receipts=out.setdefault("targeted_content_receipts",[])
        total=0
        for row in batch:
            capture_fields={"capture_manifest_sha256","rights_proof_sha256","representation_capture_ids"}
            if not isinstance(row,dict) or set(row) not in (expected,expected|capture_fields):
                raise ValueError("Incomplete targeted content receipt")
            capture_mode=set(row)==expected|capture_fields
            unit=row["unit"]
            if unit not in admitted or type(row["representations"]) is not int or not 1<=row["representations"]<=2:
                raise ValueError("Targeted unit or representation count not admitted")
            if type(row["verified_projections"]) is not int or row["verified_projections"]<row["representations"]:
                raise ValueError("Targeted proof projections missing")
            if any(not isinstance(row[k],str) or not re.fullmatch(r"[a-f0-9]{64}",row[k]) for k in ("selection_sha256","bundle_sha256")) or not isinstance(row["proof_ref"],str) or not row["proof_ref"]:
                raise ValueError("Targeted provenance missing")
            if capture_mode:
                # A verified current capture is not a Git publisher/deployment revision.
                # Explicit independently qualified receipt binds rights and exact bytes.
                approved=state["gate"].get("targeted_capture_admissions",{}).get(unit)
                bound={k:row[k] for k in capture_fields}
                ids=row["representation_capture_ids"]
                if row["publisher_revision"] is not None or not isinstance(approved,dict) or approved!=bound:
                    raise ValueError("Current capture provenance not separately admitted")
                if any(not isinstance(row[k],str) or not re.fullmatch(r"[a-f0-9]{64}",row[k]) for k in ("capture_manifest_sha256","rights_proof_sha256")) or not isinstance(ids,list) or len(ids)!=row["representations"] or any(not isinstance(v,str) or not re.fullmatch(r"capture:[a-f0-9]{64}",v) for v in ids) or len(set(ids))!=len(ids):
                    raise ValueError("Invalid exact current capture identity")
            elif not isinstance(row["publisher_revision"],str) or not SHA.fullmatch(row["publisher_revision"]):
                raise ValueError("Targeted publisher Git provenance missing")
            if any(r["unit"]==unit or r["selection_sha256"]==row["selection_sha256"] for r in receipts):
                raise ValueError("Previously counted targeted unit; repeats are longitudinal only")
            receipts.append(deepcopy(row));total+=row["representations"]
        if total!=counters["new_targeted_representations"]:
            raise ValueError("Representation counts must match each verified publisher receipt")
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
    # Passive source observations have their own receipt. They are neither a
    # formal finding nor a current broad-sample success. Authoritative evidence
    # source, access and storage verification are performed before this transition.
    if passive_observation is not None:
        required_passive={"lane","scope_units","verified_bodies","text_projections","source_sha256","protocol_sha256","bundle_sha256","proof_ref"}
        if set(passive_observation)!=required_passive or new or targeted or counters["new_representations"] or retrospective is not None or targeted_content is not None:
            raise ValueError("Passive archival observation has exclusive sample accounting")
        policy=state["gate"].get("lanes",{}).get("passive_archive_content",{})
        if policy.get("eligible") is not True or passive_observation["lane"]!="owner_provided_archive":
            raise ValueError("Passive archive lane not admitted")
        if passive_observation["source_sha256"]!="cbd483da49edcc989518aabcfbb2f33828e82ff01eb64792a9a8db206da39d3b":
            raise ValueError("Unapproved original archive")
        for key in ("scope_units","verified_bodies","text_projections"):
            if type(passive_observation[key]) is not int or passive_observation[key]<0:
                raise ValueError("Invalid passive measurement count")
        n=passive_observation["scope_units"]; b=passive_observation["verified_bodies"]; t=passive_observation["text_projections"]
        if not 1<=n<=500 or not 0<t<=b<=2*n:
            raise ValueError("Passive observation scope or cardinality")
        for k in ("source_sha256","protocol_sha256","bundle_sha256"):
            if not isinstance(passive_observation[k],str) or not re.fullmatch(r"[a-f0-9]{64}",passive_observation[k]):
                raise ValueError("Missing passive evidence digest")
        if not isinstance(passive_observation["proof_ref"],str) or not passive_observation["proof_ref"]:
            raise ValueError("Missing passive evidence proof")
        entries=out.setdefault("passive_observation_receipts",[])
        if any((e["source_sha256"],e["protocol_sha256"])==(passive_observation["source_sha256"],passive_observation["protocol_sha256"]) for e in entries):
            raise ValueError("Repeated passive protocol is a replay, not new measurement")
        entries.append(deepcopy(passive_observation))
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
    if targeted_content_batch is not None:
        record["targeted_content_batch"]=deepcopy(targeted_content_batch)
    if passive_observation is not None:
        record["passive_observation"]=deepcopy(passive_observation)
    return out,record
