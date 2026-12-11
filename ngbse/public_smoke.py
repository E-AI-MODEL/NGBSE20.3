"""Opt-in live public-source smoke: one reviewed endpoint per domain.

No keys. A network failure is a failed smoke, not an asserted finding.
"""
import json
import tempfile
from pathlib import Path

from .ledger import Ledger
from .public_catalogs import PublicCatalogs
from .research import run
from .source_examples import KEV_ARCHIVE, USGS


def main():
    with tempfile.TemporaryDirectory() as temp:
        ledger = Ledger.create(Path(temp) / "smoke.sqlite")
        ledger.append("run", "run_started", {"question": "Can different public catalog schemas be read?",
                      "scope": "Two reviewed public endpoints, metadata only", "max_calls": 2, "mode": "live"})
        bindings = {"register": KEV_ARCHIVE, "science": USGS}
        for sid, spec in bindings.items():
            ledger.append(sid, "source_registered", spec.source())
            ledger.append("exp:" + sid, "expectation_registered",
                          {"type": "coverage", "source_ids": [sid], "record": "@catalog",
                           "field": "count", "min_versions": 1, "purpose": "Read public catalog metadata"})
        result = run(ledger, PublicCatalogs(bindings), allowed_sources=tuple(bindings), max_new_calls=2)
        state = ledger.read()["state"]
        report = {"attempts": [{"source": a["source_id"], "status": a["status"]} for a in result["attempts"]],
                  "observations": [{"source": o["source_id"], "value": o["value"],
                                    "version_at": o["version_at"], "locator": o["locator"]}
                                   for o in state["observations"].values()],
                  "checks": [c["status"] for c in result["checks"]]}
        print(json.dumps(report, sort_keys=True))
        if (len(report["attempts"]) != 2 or any(a["status"] != "observed" for a in report["attempts"])
                or report["checks"] != ["met_in_records", "met_in_records"]):
            raise SystemExit(1)


if __name__ == "__main__":
    main()
