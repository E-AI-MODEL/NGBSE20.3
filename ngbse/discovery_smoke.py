"""Opt-in live keyless discovery: two topics, same public metadata adapter."""
import json
import tempfile
from pathlib import Path

from .discovery import configure, search
from .discovery_adapters import datacite
from .ledger import Ledger


def main():
    with tempfile.TemporaryDirectory() as temp:
        ledger = Ledger.create(Path(temp) / "discovery.sqlite")
        ledger.append("run", "run_started", {"question": "Find public dataset references",
                      "scope": "Two public metadata searches; no document retrieval", "max_calls": 1, "mode": "live"})
        configure(ledger, providers=["datacite"], max_searches=2)
        results = [search(ledger, datacite, provider="datacite", query=q, basis=["run"], limit=3)
                   for q in ("school attendance", "urban tree canopy")]
        state = ledger.read()["state"]
        print(json.dumps({"searches": [{"query": state["discovery_searches"][r["search_id"]]["query"],
                          "status": r["status"], "received": r["received"], "hits": len(r["hits"])}
                          for r in results], "candidate_count": len(state["source_candidates"]),
                          "registered_sources": len(state["sources"]), "evidence_count": len(state["observations"])},
                         sort_keys=True))
        if (any(r["status"] not in {"observed", "partial"} or not r["hits"] for r in results)
                or state["sources"] or state["observations"]):
            raise SystemExit(1)


if __name__ == "__main__":
    main()
