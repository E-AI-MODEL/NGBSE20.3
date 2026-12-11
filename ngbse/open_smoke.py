"""Keyless discovery-to-retrieval probe, with no supplied final source URL."""
import json
import tempfile
from pathlib import Path

from .discovery_adapters import datacite_sources, wikipedia
from .ledger import Ledger
from .orchestrator import execute, Policy, report


def main():
    with tempfile.TemporaryDirectory() as temp:
        journal = Ledger.create(Path(temp) / "open.sqlite")
        result = execute(journal, "water quality monitoring", scope="Public environmental research sources",
                         providers={"datacite": datacite_sources, "wikipedia": wikipedia},
                         policy=Policy(max_actions=6, max_rounds=1, hits_per_search=3),
                         open_discovery=True)
        summary = {"question": result["question"], "actions": result["actions"],
                   "searches": [{"provider": x["provider"], "status": x["status"], "hits": len(x["hits"])}
                                for x in result["searches"].values()],
                   "retrievals": [{"source": result["sources"][x["source_id"]]["reference"], "status": x["status"]}
                                  for x in result["attempts"].values()],
                   "documents": [{"source": result["sources"][x["source_id"]]["reference"],
                                  "format": x["format"], "raw_sha256": x["raw_sha256"],
                                  "raw_size": x["raw_size"], "truncated": x["truncated"]}
                                 for x in result["documents"].values()],
                   "passages": len(result["passages"]), "model_jobs": len(result["model_jobs"]),
                   "reason": result["reason"], "head": result["head"]}
        print(json.dumps(summary, ensure_ascii=False, sort_keys=True))
        if (not result["admitted_sources"] or not result["documents"] or not result["passages"]
                or result["model_jobs"] or report(Ledger(journal.path)) != result):
            raise SystemExit(1)


if __name__ == "__main__":
    main()
