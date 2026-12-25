#!/usr/bin/env python3
"""Verify a finished SIL run directory without trusting the pipeline's own summary.

    python experiments/sil-reproduction/sil_verify.py <run-dir> [<run-dir> ...] [--json]

Checks, per run:
  1. the append-only journal replays (hash chain) and its head equals result.json;
  2. every captured body matches the SHA-256 in captures/manifest.json;
  3. every advisory revision finding is recomputed from the two captured file versions, and each
     field in the pipeline's change list must appear in that recomputed difference; a possible origin in a
     CVE record must follow from the two captured versions of that record;
  4. publications are built again from the captured commits of the CVE list, with the same records and order;
  5. report.md is exactly what sil_readable renders from result.json and the captures.
Exit status 0 only if every check passes. Nothing is written.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE))

from ngbse.ledger import Ledger  # noqa: E402
import sil_meaning as M  # noqa: E402
import sil_publications as B  # noqa: E402
import sil_readable  # noqa: E402
import sil_sources as S  # noqa: E402
import sil_readable_v1  # noqa: E402
import sil_readable_v2  # noqa: E402
from sil_sources import cve5_references  # noqa: E402

RENDERERS = {1: sil_readable_v1, 2: sil_readable_v2, 3: sil_readable}


def check_origins(f, name, caps, out):
    """The CVE record gained the reference between two captured versions."""
    for x in f.get("explanations") or []:
        docs = [caps.load_sha(sha)[1] or {} for sha in x["captures"]]
        before, after = (set(cve5_references(doc)) for doc in docs)
        if not x["added"] or not set(x["added"]) <= after - before or any((doc.get("cveMetadata") or {}).get("cveId") != x["record"] for doc in docs):
            out["problems"].append(f"{name}: possible origin in {x['record']} not found in the captured versions")


def check_publications(p, caps, out):
    """Every publication is built again from the captured commits. Its records, author, address and order must be the same."""
    rows = []
    for digest in p["captures"]:
        doc = caps.load_sha(digest)[1] or {}
        commit = {"sha": doc.get("sha"), "date": ((doc.get("commit") or {}).get("committer") or {}).get("date"), "new": B.new_in((doc.get("commit") or {}).get("message"))}
        rows += B.records_in(Answer(doc), commit)[0]
    again = sorted(B.publications(rows), key=lambda x: x["id"])
    if again != p["publications"] or p["followed"] != [x["id"] for x in B.order_to_follow(again)[:len(p["followed"])]] or len(rows) != p["read_records"]:
        out["problems"].append("publications differ from what the captured commits hold")
    return len(again)


def check_meaning(rows, caps, out):
    """What each record said about its versions, read again from the captured versions."""
    for row in rows:
        docs = [(sha, caps.load_sha(sha)[1] or {}) for sha in row["captures"]]
        again = M.history([{"at": S.iso((d.get("cveMetadata") or {}).get("dateUpdated")), "capture": sha, "state": f.get("state"), "affected": f.get("cna_affected"), "defaults": f.get("cna_default_status")}
                           for sha, d in docs for f in [S.cve5_fields(d)]])
        told = [{k: v for k, v in s.items() if k != "url"} for s in row["steps"]]
        if [{k: v for k, v in s.items() if k != "url"} for s in again] != told or M.periods(again) != row["without_version"] or any((d.get("cveMetadata") or {}).get("cveId") != row["record"] for _, d in docs):
            out["problems"].append(f"{row['record']}: the statement about versions differs from what the captured versions hold")
    return len(rows)


class Answer:
    """A captured answer that was read back, in the form the reader expects."""
    status = "observed"

    def __init__(self, doc):
        self.doc = doc

    def json(self):
        return self.doc


def verify_run(run_dir):
    d = Path(run_dir)
    out = {"run": d.name, "problems": []}
    result = json.loads((d / "result.json").read_text())
    try:
        head = Ledger(d / "journal.sqlite").read()["head"]
        out["journal_events"] = head["count"]
        out["head_matches_result"] = head == result["ledger"]["head_after_stop"]
    except Exception as exc:  # a broken chain is a finding of this check, not a crash
        out["head_matches_result"] = False
        out["problems"].append(f"journal does not replay: {exc}")
    if not out["head_matches_result"] and not out["problems"]:
        out["problems"].append("journal head differs from result.json")

    manifest = json.loads((d / "captures" / "manifest.json").read_text())
    bodies = [m for m in manifest if m["status"] == "observed" and not m.get("cached")]
    bad = []
    for m in bodies:
        blob = d / "captures" / f"{m['sha256']}.bin"
        if not blob.is_file() or hashlib.sha256(blob.read_bytes()).hexdigest() != m["sha256"]:
            bad.append(m["sha256"])
    out["captures"] = len(bodies)
    out["bad_captures"] = bad
    if bad:
        out["problems"].append(f"{len(bad)} capture(s) missing or altered")

    caps = sil_readable.Captures(d)
    findings = []
    for cat in ("new_current_findings", "candidate_findings", "historical_material", "previously_reported"):
        for f in result["categories"].get(cat, []):
            if f.get("type") != "source_revision_with_propagation_check":
                continue
            v = sil_readable.recompute(f, caps)
            findings.append({"id": f["id"], "category": cat, "status": v["status"],
                             "confirmed_fields": v.get("confirmed", []),
                             "not_found": v.get("unconfirmed", []) + v.get("unmapped", []),
                             "also_changed": v.get("also_changed", []), "problem": v.get("problem")})
            if v["status"] != "confirmed":
                out["problems"].append(f"{f['id']}: {v['status']}" + (f" ({v.get('problem')})" if v.get("problem") else ""))
            check_origins(f, f["id"], caps, out)
    out["revision_findings"] = findings

    for f in result.get("carried_explanations") or []:
        check_origins(f, f["identifier"], caps, out)

    if result.get("publications"):
        out["publications"] = check_publications(result["publications"], caps, out)
    if result.get("meaning"):
        out["meaning"] = check_meaning(result["meaning"], caps, out)

    report = d / "report.md"
    renderer = RENDERERS.get(result.get("report_renderer", 1))
    out["report_renderer"] = result.get("report_renderer", 1)
    out["report_reproduced"] = (renderer is not None and report.is_file()
                                and report.read_text(encoding="utf-8") == renderer.render(result, d))
    if not out["report_reproduced"]:
        out["problems"].append("report.md differs from a fresh rendering of result.json and the captures")
    out["ok"] = not out["problems"]
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("run_dirs", nargs="+")
    p.add_argument("--json", action="store_true", help="print the full verification record as JSON")
    a = p.parse_args(argv)
    results = [verify_run(r) for r in a.run_dirs]
    if a.json:
        print(json.dumps(results, indent=1))
    else:
        for r in results:
            n = len(r["revision_findings"])
            ok = sum(1 for f in r["revision_findings"] if f["status"] == "confirmed")
            print(f"{r['run']}: {'OK' if r['ok'] else 'FAILED'} — journal {r.get('journal_events')} events, head matches "
                  f"result: {r['head_matches_result']}; captures {r['captures']} ({len(r['bad_captures'])} bad); "
                  f"revision findings recomputed {ok}/{n}; report reproduced: {r['report_reproduced']}")
            for problem in r["problems"]:
                print("  - " + problem)
    return 0 if all(r["ok"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
