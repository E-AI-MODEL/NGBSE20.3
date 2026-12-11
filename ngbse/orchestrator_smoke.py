"""Opt-in live orchestration using a public scholarly index and reviewed document."""
import json
import tempfile
from pathlib import Path

from .discovery_adapters import datacite
from .ledger import Ledger
from .orchestrator import DocumentBinding, Policy, execute
from .public_transport import Endpoint


def main():
    with tempfile.TemporaryDirectory() as temp:
        ledger = Ledger.create(Path(temp) / "orchestrator.sqlite")
        endpoint = Endpoint("earthquake.usgs.gov", "/earthquakes/feed/v1.0/geojson.php")
        binding = DocumentBinding("science", "USGS", endpoint.reference, "html",
                                  endpoint=endpoint, direct=True)
        result = execute(ledger, "earthquake magnitude metadata", scope="Public metadata and documentation",
                         providers={"datacite": datacite}, bindings=[binding],
                         policy=Policy(max_actions=2, max_rounds=1))
        output = {"actions": result["actions"], "reason": result["reason"],
                  "search_statuses": [x["status"] for x in result["searches"].values()],
                  "document_statuses": [x["status"] for x in result["attempts"].values()],
                  "candidate_count": len(result["source_candidates"]),
                  "passage_count": len(result["passages"]), "round_count": len(result["rounds"])}
        print(json.dumps(output, sort_keys=True))
        if (output["actions"] != 2 or not output["candidate_count"] or not output["passage_count"]
                or output["search_statuses"] not in [["observed"], ["partial"]]
                or output["document_statuses"] != ["partial"]):
            raise SystemExit(1)


if __name__ == "__main__":
    main()
