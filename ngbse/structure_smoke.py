"""Live version discovery from real public scholarly metadata, not dataset contents."""
import json
import tempfile
from pathlib import Path

from .discovery_adapters import datacite_metadata
from .ledger import Ledger
from .orchestrator import execute, Policy, report


def main():
    with tempfile.TemporaryDirectory() as temp:
        journal = Ledger.create(Path(temp) / "versions.sqlite")
        # The query describes a class of data with version relations. No DOI,
        # exact target URL, changed field or expected difference is supplied.
        q = "water AND relatedIdentifiers.relationType:IsNewVersionOf AND types.resourceTypeGeneral:Dataset"
        r = execute(journal, q, scope="Public research dataset metadata with version relations",
                    providers={"datacite-metadata": datacite_metadata},
                    policy=Policy(max_actions=5, max_rounds=1, hits_per_search=2),
                    open_discovery=True, structured_research=True)
        state = journal.read()["state"]
        results = r["structured"]
        summary = {"question": q, "actions": r["actions"], "searches": [
            {"status": s["status"], "hits": len(s["hits"])} for s in r["searches"].values()],
            "retrievals": [{"url": state["sources"][a["source_id"]]["reference"], "status": a["status"]}
                           for a in r["attempts"].values()],
            "profiles": [{"url": state["sources"][state["documents"][did]["source_id"]]["reference"],
                          "status": p["status"], "raw_sha256": p["raw_sha256"],
                          "raw_size": p["raw_size"], "tables": len(p.get("tables", []))}
                         for did, p in results["profiles"].items()],
            "version_links": len(state.get("version_links", {})),
            "linked_attempts": sum("link_id" in a for a in r["admitted_sources"].values()),
            "comparisons": [{"scope": c["scope"], "changes": c["changes_count"],
                             "before": state["sources"][state["documents"][c["before_document"]]["source_id"]]["reference"],
                             "after": state["sources"][state["documents"][c["after_document"]]["source_id"]]["reference"]}
                            for c in results["comparisons"]],
            "unresolved_links": len(results["unresolved_links"]),
            "model_jobs": len(r["model_jobs"]), "head": r["head"]}
        print(json.dumps(summary, sort_keys=True))
        if (not summary["linked_attempts"] or not summary["comparisons"]
                or not any(c["changes"] for c in summary["comparisons"])
                or summary["model_jobs"] or report(Ledger(journal.path)) != r):
            raise SystemExit(1)


if __name__ == "__main__":
    main()
