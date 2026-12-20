"""Offline evidence-register replay. Does not authenticate original sources."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EVIDENCE = ROOT / "Security-Information-Loss-evidence-v3.0 2.json"
EXPECTED = "e906c14f1413302ff0f7156931885a401ce64d8ad90b60b09129d0d5285c9bbb"

def replay(raw):
    digest = hashlib.sha256(raw).hexdigest()
    if digest != EXPECTED:
        raise ValueError("Evidence register hash mismatch")
    data = json.loads(raw)
    cases = {c["id"]: c for c in data["cases"]}
    if len(cases) != len(data["cases"]):
        raise ValueError("Duplicate case IDs")
    nodes = data["chain_model"]["nodes"]
    if len({n["id"] for n in nodes}) != len(nodes):
        raise ValueError("Duplicate node IDs")
    coverage = []
    for n in nodes:
        if not set(n["case_ids"]) <= cases.keys():
            raise ValueError("Unknown case reference")
        coverage.append({"node": n["id"], "name": n["name"],
                         "cases": n["case_ids"], "status": n["coverage"]})
    epss = cases["SIL-010"]["metrics"]
    before, after = epss["epss_from"], epss["epss_to"]
    return {
        "evidence_sha256": digest,
        "scope": "offline register consistency and arithmetic only",
        "cases": [{"id": c["id"], "title": c["title"],
                   "status": c["status"], "limitations": c["limitations"]}
                  for c in cases.values()],
        "coverage": coverage,
        "epss_threshold_replay": {"before": before, "after": after,
                                  "threshold": 0.4,
                                  "crossed": before < 0.4 <= after,
                                  "production_outcome": None},
        "iis_document_comparison": cases["SIL-002"]["document_comparison"],
        "iis_original_documents_rechecked": False,
        "independent_replication": False,
    }

if __name__ == "__main__":
    print(json.dumps(replay(EVIDENCE.read_bytes()), indent=2, ensure_ascii=False))
