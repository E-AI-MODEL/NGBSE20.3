"""Bounded public DataCite URN regression, with retained replayable evidence."""
import hashlib
import json
from pathlib import Path
import subprocess
from ngbse.discovery_adapters import datacite_metadata
from ngbse.ledger import Ledger
from ngbse.orchestrator import execute, Policy, report

QUESTIONS = {
    "original": 'titles.title:(emissions OR "greenhouse gas") AND types.resourceTypeGeneral:Dataset AND relatedIdentifiers.relationType:IsNewVersionOf',
    "targeted": '(doi:"10.18739/a22v2cc71" OR doi:"10.18739/a26m3361s")',
}
KNOWN = {"urn:uuid:528b9696-e5c3-4074-8623-ef475d8f46c7",
         "urn:uuid:5fc95412-b17e-49f3-bf78-10f65ff1ccab"}
out = Path("artifacts/urn-live")
out.mkdir(parents=True, exist_ok=True)
source = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
summaries = {}
for label, question in QUESTIONS.items():
    path = out / (label + ".sqlite")
    ledger = Ledger.create(path)
    r = execute(ledger, question, scope="Public DataCite metadata only; bounded URN regression probe",
                providers={"datacite-metadata": datacite_metadata},
                policy=Policy(max_actions=6, max_rounds=2, hits_per_search=2),
                open_discovery=True, structured_research=True, productive_research=True)
    s = ledger.read()["state"]
    replay_ok = report(Ledger(path)) == r
    refs = {did:s["sources"][d["source_id"]]["reference"] for did,d in s["documents"].items()}
    ids = [row for scan in r["structured"]["link_scans"].values() for row in scan.get("identifiers", [])]
    followups = []
    for f in r["productive_followups"]:
        seed = r["seed_candidates"][f["candidate_id"]]
        followups.append({
            "producer":seed["producer"], "query":f["query"], "gap_type":f["gap_type"],
            "approval":f["approval"], "searches":f["searches"], "outcome":f["outcome"],
            "new_capture_count":f["new_capture_count"], "gap_status":f["gap_status"],
            "new_references":[c["reference"] for c in f["captures"] if c["new_bytes"]],
        })
    summary = {
        "source_commit":source, "case":label, "question":question,
        "policy":{"max_actions":6,"max_rounds":2,"hits_per_search":2},
        "status":r["status"],"reason":r["reason"],"actions":r["actions"],
        "rounds":len(r["rounds"]),
        "documents":[{"reference":refs[did],"sha256":d["raw_sha256"],"size":d["raw_size"]} for did,d in s["documents"].items()],
        "urn_targets":sorted({x["target"] for x in ids}),
        "unresolved_urns":[{"target":x["target"],"reason":x["reason"]} for x in r["structured"]["unresolved_links"] if x.get("resolver")=="datacite-urn"],
        "comparisons":[{"before":refs[c["before_document"]],"after":refs[c["after_document"]],"scope":c["scope"],"status":c["status"],"changes":c["changes_count"]} for c in r["structured"]["comparisons"]],
        "followups":followups,"gap_types":[g["type"] for g in r["current_gaps"]],
        "model_jobs":len(r["model_jobs"]),"head":r["head"],"replay_ok":replay_ok,
        "journal_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
    }
    summary["observed_urn_followup"] = any(f["producer"] == "productive-datacite-urn-v1" and f["searches"] and any(q["status"] in ("observed","no_result","partial") for q in f["searches"]) for f in followups)
    summary["original_urns_present"] = sorted(KNOWN & set(summary["urn_targets"]))
    summaries[label] = summary
    (out / (label + "-report.json")).write_text(json.dumps(r, ensure_ascii=False, indent=2))
    (out / (label + "-receipt.json")).write_text(json.dumps(summary, ensure_ascii=False, indent=2))
    print("URN_LIVE_RECEIPT " + json.dumps(summary, ensure_ascii=True), flush=True)
    assert replay_ok and r["status"] == "finished" and not r["model_jobs"]
    assert r["actions"] <= 6 and len(r["rounds"]) <= 2
if not summaries["targeted"]["original_urns_present"] or not summaries["targeted"]["observed_urn_followup"]:
    raise SystemExit("Live regression inconclusive: no qualifying observed URN follow-up on targeted records")
print("LIVE_URN_FOLLOWUP_REPLAY_CONFIRMED")
