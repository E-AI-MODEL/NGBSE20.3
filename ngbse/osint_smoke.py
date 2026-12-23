"""Opt-in live A/B: public scholarly metadata only. No credentials or catalogue."""
import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path

from .explore import PROVIDERS
from .ledger import Ledger
from .orchestrator import Policy, execute, report

CASES = (
    ("urban_heat", "urban tree canopy heat mortality", "pubmed"),
    ("advisory_communication", "software vulnerability advisory disclosure communication", "crossref"),
)


def run(directory):
    directory.mkdir(parents=True, exist_ok=False)
    results = []
    for case, question, new_provider in CASES:
        # Same question, same ordering of shared provider, same action budget.
        # Compare alternative second indices, not simply more requests.
        for arm, providers in (("baseline", ("datacite-metadata", "wikipedia")),
                               ("expanded", ("datacite-metadata", new_provider))):
            start = time.monotonic()
            begun_at = datetime.now(timezone.utc).isoformat()
            ledger = Ledger.create(directory / (case + "-" + arm + ".sqlite"))
            r = execute(ledger, question, scope="Public published research metadata",
                        providers={p: PROVIDERS[p] for p in providers},
                        policy=Policy(max_actions=4, hits_per_search=1),
                        open_discovery=True)
            result = {
                "case": case, "question": question, "arm": arm, "providers": providers,
                "started_at": begun_at, "seconds": round(time.monotonic() - start, 3),
                "actions": r["actions"], "status": r["status"], "reason": r["reason"],
                "searches": [{"provider": v["provider"], "status": v["status"],
                              "received": v["received"]} for v in r["searches"].values()],
                "retrieved_records": [{"url": r["sources"][d["source_id"]]["reference"],
                                       "captured_at": d["captured_at"], "sha256": d["raw_sha256"]}
                                      for d in r["documents"].values()],
                "candidates": len(r["source_candidates"]),
                "candidate_references": [c["url"] for c in r["source_candidates"].values()],
                "retrieval_attempts": [{"url": r["sources"][a["source_id"]]["reference"],
                                        "status": a["status"], "reason": a.get("reason")}
                                       for a in r["attempts"].values()],
                "head": r["head"], "gap_count": len(r["current_gaps"]),
                "discovery_coverage": r["discovery_coverage"],
                "replay_equal": report(Ledger(ledger.path)) == r,
            }
            results.append(result)
    return {"policy": {"max_actions": 4, "hits_per_search": 1, "rounds": 1},
            "results": results, "scope": "Index coverage and retrieved records only, not independent confirmation or SIL detection."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="New directory for local SQLite evidence journals")
    args = parser.parse_args()
    print(json.dumps(run(args.directory), indent=2))
