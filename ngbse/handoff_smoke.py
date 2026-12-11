"""Opt-in live handoff demonstration using public data and an external model.

The prepare step never calls a model; it emits a bounded exact request.
A researcher explicitly supplies a matching receipt and selects a proposal.
"""
import argparse
import json
from pathlib import Path

from .discovery_adapters import datacite_metadata
from .ledger import Ledger
from .model_exchange import submit
from .orchestrator import execute, resume, report, Policy

PROVIDERS = {"datacite-metadata": datacite_metadata}


def prepare(directory):
    directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    journal = Ledger.create(directory / "run.sqlite")
    q = "water AND relatedIdentifiers.relationType:IsNewVersionOf AND types.resourceTypeGeneral:Dataset"
    r = execute(journal, q, scope="Public dataset metadata; no personal questions",
                providers=PROVIDERS, policy=Policy(max_actions=7, max_rounds=2, hits_per_search=2),
                open_discovery=True, structured_research=True, productive_research=True,
                model_handoff={"runtime": "external", "model": "chatgpt-external",
                               "max_jobs": 1, "max_output_tokens": 1024})
    if r.get("model_handoff", {}).get("status") != "awaiting_receipt":
        raise SystemExit("No recorded model checkpoint")
    request = r["model_handoff"]["request"]
    (directory / "request.json").write_text(json.dumps(request, ensure_ascii=False), encoding="utf-8")
    (directory / "anchor.json").write_text(json.dumps(r["head"]), encoding="utf-8")
    print("CHECKPOINT " + json.dumps({"head": r["head"], "actions": r["actions"],
          "comparisons": [{"changes": c["changes_count"], "scope": c["scope"]}
                          for c in r["structured"]["comparisons"]],
          "request": request}, ensure_ascii=False))


def finish(directory, receipt_path, anchor_path):
    journal = Ledger(directory / "run.sqlite")
    expected = json.loads(anchor_path.read_text(encoding="utf-8"))
    before = journal.read(anchor=expected)
    if before["head"] != expected:
        raise ValueError("Unexpected checkpoint head")
    r0 = report(journal)
    if r0["model_handoff"]["status"] != "awaiting_receipt":
        raise ValueError("No matching pending request")
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    result = submit(journal, receipt)
    if result["status"] != "completed" or len(result["accepted_ids"]) != 1:
        raise ValueError("Expected one explicitly reviewed proposal for this proof")
    cid = result["accepted_ids"][0]
    r = resume(journal, providers=PROVIDERS, selected_candidate=cid)
    state = journal.read()["state"]
    row = list(r["rounds"].values())[-1]
    new_sources = {a["source_id"] for a in r["admitted_sources"].values() if a["round_id"] == row["id"]}
    hashes_before = {doc["raw_sha256"] for doc in before["state"]["documents"].values()}
    captures = [{"reference": state["sources"][doc["source_id"]]["reference"], "sha256": doc["raw_sha256"],
                 "size": doc["raw_size"], "new_bytes": doc["raw_sha256"] not in hashes_before}
                for doc in state["documents"].values() if doc["source_id"] in new_sources]
    searches = [{"status": x["status"], "hits": len(x["hits"]), "provider": x["provider"]}
                for x in r["searches"].values() if x["basis"] == [cid]]
    summary = {"request_sha256": receipt["request_sha256"], "model": receipt["model"],
               "runtime": receipt["runtime"], "receipt_status": result["status"],
               "candidate_id": cid, "proposal": r["seed_candidates"][cid],
               "approval": row["approval"], "query": row["query"], "actions": r["actions"],
               "actions_before": r0["actions"], "searches": searches, "captures": captures,
               "model_jobs": len(r["model_jobs"]), "stop": r["reason"], "head": r["head"]}
    print("HANDOFF " + json.dumps(summary, ensure_ascii=False, sort_keys=True))
    Path("ballm-proof-receipt.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    if (r["status"] != "finished" or row["candidate_id"] != cid
            or row["approval"] != "caller_approved" or not searches
            or not any(c["new_bytes"] for c in captures) or report(journal) != r):
        raise SystemExit(1)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("phase", choices=["prepare", "resume"])
    p.add_argument("directory", type=Path)
    p.add_argument("--receipt", type=Path)
    p.add_argument("--anchor", type=Path)
    args = p.parse_args()
    if args.phase == "prepare":
        prepare(args.directory)
    else:
        if not args.receipt or not args.anchor:
            p.error("Resume requires an explicit receipt and expected anchor")
        finish(args.directory, args.receipt, args.anchor)
