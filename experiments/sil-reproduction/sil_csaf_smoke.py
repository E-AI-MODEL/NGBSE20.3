"""Opt-in bounded public CSAF tracking metadata experiment, not vulnerability hunting."""
import argparse
import json
from datetime import datetime
from pathlib import Path

import sil_pipeline as P
import sil_sources as S
from ngbse.ledger import Ledger

# Both are predeclared historical published documents, not discoveries.
CASES = (
    {"route": "ncsc-csaf", "target": "NCSC-2025-0061@CVE-2024-6119"},
    {"route": "redhat-vex", "target": "CVE-2023-20593"},
)


def compare(directory):
    cfg = P.load_config(Path(__file__).with_name("sil-config.json"))
    cfg["public_csaf_cases"] = list(CASES)
    cfg["public_release_cases"] = [{"route": r, "target": "requests@2.32.5"} for r in ("pypi-release", "deps-release")]
    cfg["budgets"].update(max_actions=8, max_requests=16, max_runtime_seconds=180, max_model_calls=0)
    cfg["question"] = "Compare declared publication and revision dates of two previously published advisory records."
    cfg["scope"] = "Two exact public CSAF IDs and one exact package version; compare only publication metadata, no new vulnerability search."
    pipe = P.Pipeline(cfg, directory)
    completed = []
    for case in CASES:
        _, _, _, cve = S.csaf_target(case["route"], case["target"])
        for route, target in (("nvd", cve), (case["route"], case["target"])):
            result = pipe.lookup(route, target, reason="predeclared publication metadata comparison")
            status, records = result if result else ("not_attempted", [])
            completed.append({"route": route, "reference": target, "status": status,
                              "records": [{"identifier": r.identifier, "url": r.url,
                                           "published_at": r.published_at, "version_at": r.version_at,
                                           "document_version": r.fields.get("csaf_document_version"),
                                           "capture_sha256": r.capture_sha256} for r in records]})
    for case in cfg["public_release_cases"]:
        result = pipe.lookup(case["route"], case["target"], reason="predeclared publication metadata comparison")
        status, records = result if result else ("not_attempted", [])
        completed.append({"route": case["route"], "reference": case["target"], "status": status,
                          "records": [{"identifier": r.identifier, "url": r.url,
                                       "published_at": r.published_at, "version_at": r.version_at, "capture_sha256": r.capture_sha256}
                                      for r in records]})
    cfg["public_archive_cases"] = ["advisories"]
    archive = pipe.archive_metadata("declared archive pointer and checksum; the archive is not requested")
    pipe.stop_reason = "explicit_cases_complete"
    final = pipe.finalize()
    replay = Ledger(pipe.ledger.path)
    state = replay.read()
    replay_rows, replay_failures = P.replay_release_metadata(replay, pipe.fetcher.dir, cfg["public_release_cases"])
    archive_rows, archive_failures = P.replay_archive_metadata(replay, pipe.fetcher.dir)
    observations = state["state"]["observations"]
    comparisons = []
    for i, j in ((0, 1), (2, 3), (4, 5)):
        left, right = completed[i], completed[j]
        l, r = left["records"], right["records"]
        if l and r and l[0]["published_at"] and r[0]["published_at"]:
            delta = (datetime.fromisoformat(r[0]["published_at"]) -
                     datetime.fromisoformat(l[0]["published_at"])).total_seconds()
            comparisons.append({"left": left["route"], "right": right["route"], "record": l[0]["identifier"],
                                "publication_timestamp_difference_seconds": delta,
                                "meaning": "Distinct publisher-declared publication fields; no propagation inferred."})
        else:
            comparisons.append({"left": left["route"], "right": right["route"], "status": "not_comparable"})
    # Report only publication tracking, exact source locators, and capture hashes.
    # No vulnerability descriptions, affected products, exploit details or raw bodies.
    return {"runs": completed, "comparisons": comparisons, "requests": pipe.fetcher.requests,
            "ledger_head": state["head"],
            "ledger_head_equal": state["head"] == final["ledger"]["head_after_stop"],
            "release_projection_equal": not replay_failures and replay_rows == final["release_metadata_evidence"],
            "archive_steps": [{k: t[k] for k in ("route", "target", "status", "retrieval", "http_status", "detail", "capture")}
                              for t in pipe.trace if t["task"] == "archive"],
            "archive_metadata_evidence": final["archive_metadata_evidence"],
            "archive_projection_equal": not archive_failures and archive == archive_rows == final["archive_metadata_evidence"],
            "reported_new_metadata_observations": len(final["source_metadata_observations"]),
            "reported_release_fields": len(final["release_metadata_evidence"]),
            "coverage": [
                {"field": o["field"], "value": o["value"], "locator": o["locator"]}
                for o in observations.values() if o["field"].startswith(("csaf_", "release_"))],
            "release_metadata_evidence": final["release_metadata_evidence"],
            "scope": "Two declared advisory records and one exact published package version; publication dates are not delivery or propagation proof."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(json.dumps(compare(parser.parse_args().directory), indent=2))
