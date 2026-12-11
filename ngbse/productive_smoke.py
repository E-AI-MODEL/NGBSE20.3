"""Live gap -> new search -> new capture probe; public metadata only."""
import json
import tempfile
from pathlib import Path
from .discovery_adapters import datacite_metadata
from .ledger import Ledger
from .orchestrator import execute, Policy, report


def main():
    with tempfile.TemporaryDirectory() as temp:
        journal = Ledger.create(Path(temp) / "productive.sqlite")
        q = "water AND relatedIdentifiers.relationType:IsNewVersionOf AND types.resourceTypeGeneral:Dataset"
        r = execute(journal, q, scope="Public dataset metadata with version relationships",
                    providers={"datacite-metadata": datacite_metadata},
                    policy=Policy(max_actions=6, max_rounds=2, hits_per_search=2),
                    open_discovery=True, structured_research=True, productive_research=True)
        s = journal.read()["state"]
        summary = {
            "question": q, "actions": r["actions"], "reason": r["reason"],
            "rounds": [{"id": rid, "query": row["query"], "actions": row.get("action_count"),
                        "approval": row["approval"]} for rid, row in r["rounds"].items()],
            "comparisons": [{"before": s["sources"][s["documents"][c["before_document"]]["source_id"]]["reference"],
                             "after": s["sources"][s["documents"][c["after_document"]]["source_id"]]["reference"],
                             "changes": c["changes_count"], "scope": c["scope"]}
                            for c in r["structured"]["comparisons"]],
            "followups": r["productive_followups"],
            "model_jobs": len(r["model_jobs"]), "head": r["head"]}
        print(json.dumps(summary, sort_keys=True))
        Path("productive-receipt.json").write_text(json.dumps(summary, indent=2, sort_keys=True), encoding="utf-8")
        if (not summary["comparisons"] or not any(c["changes"] for c in summary["comparisons"])
                or not any(f["gap_type"] == "structured_difference" and f["new_capture_count"] > 0
                           and f["searches"] for f in summary["followups"])
                or summary["model_jobs"] or report(Ledger(journal.path)) != r):
            raise SystemExit(1)


if __name__ == "__main__":
    main()
