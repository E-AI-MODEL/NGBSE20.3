"""Opt-in real document retrieval on two public domains; no keys."""
import json
import tempfile
from pathlib import Path

from .documents import retrieve_public, find_passages
from .ledger import Ledger
from .public_transport import Endpoint


def main():
    with tempfile.TemporaryDirectory() as temp:
        ledger = Ledger.create(Path(temp) / "documents.sqlite")
        ledger.append("run", "run_started", {"question": "Can public text and HTML be captured?",
                      "scope": "Two reviewed public documentation endpoints", "max_calls": 2, "mode": "live"})
        report = []
        for sid, endpoint, format, query in (
                ("standards", Endpoint("www.rfc-editor.org", "/rfc/rfc2606.txt"), "text", "reserved"),
                ("science", Endpoint("earthquake.usgs.gov", "/earthquakes/feed/v1.0/geojson.php"), "html", "magnitude metadata")):
            ledger.append(sid, "source_registered", {"publisher": sid, "reference": endpoint.reference,
                          "origin": None, "kind": "external"})
            result = retrieve_public(ledger, sid, endpoint, format=format, basis=["run"], allowed_sources=[sid])
            did = result["document_id"]
            found = find_passages(ledger, did, query, limit=3, persist=True) if did else {"hits": []}
            doc = ledger.read()["state"]["documents"].get(did, {})
            report.append({"source": sid, "status": result["status"], "reason": result["reason"], "passages": len(found["hits"]),
                           "extractor": doc.get("extractor"), "raw_sha256": doc.get("raw_sha256"),
                           "text_sha256": doc.get("text_sha256"), "version_at": doc.get("version_at")})
        print(json.dumps(report, sort_keys=True))
        if any(row["status"] not in {"observed", "partial"} or not row["passages"] for row in report):
            raise SystemExit(1)


if __name__ == "__main__":
    main()
