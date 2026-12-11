"""Opt-in live model-free mixed research: USGS catalog plus documentation."""
import json
import tempfile
from pathlib import Path

from .ledger import Ledger
from .orchestrator import DocumentBinding, FieldBinding, FieldExpectation, Policy, execute
from .public_catalogs import PublicCatalogs
from .public_transport import Endpoint
from .source_examples import USGS


def main():
    with tempfile.TemporaryDirectory() as temp:
        ledger = Ledger.create(Path(temp) / "mixed.sqlite")
        spec = USGS
        endpoint = Endpoint("earthquake.usgs.gov", "/earthquakes/feed/v1.0/geojson.php")
        result = execute(ledger, "What count does the all-day earthquake feed report and how is its metadata described?",
                         scope="Two reviewed USGS public endpoints, no model",
                         policy=Policy(max_actions=2, max_rounds=1),
                         bindings=[DocumentBinding("documentation", "USGS", endpoint.reference, "html",
                                                   endpoint=endpoint, direct=True)],
                         field_bindings=[FieldBinding("feed", **spec.source())],
                         field_expectations=[FieldExpectation("feed-count", ("feed",), "@catalog", "count",
                                                             "Read the generated feed count")],
                         field_collector=PublicCatalogs({"feed": spec}))
        output = {"actions": result["actions"], "reason": result["reason"],
                  "attempts": [{"source": a["source_id"], "status": a["status"]} for a in result["attempts"].values()],
                  "observations": [{"source": o["source_id"], "value": o["value"],
                                    "version_at": o["version_at"], "locator": o["locator"]}
                                   for o in result["observations"].values()],
                  "checks": [c["status"] for c in result["expectation_checks"].values()],
                  "passage_count": len(result["passages"]), "model_jobs": len(result["model_jobs"])}
        print(json.dumps(output, sort_keys=True))
        if (output["actions"] != 2 or output["checks"] != ["met_in_records"]
                or not output["observations"] or not output["passage_count"] or output["model_jobs"]):
            raise SystemExit(1)


if __name__ == "__main__":
    main()
