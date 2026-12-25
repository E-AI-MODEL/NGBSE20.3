#!/usr/bin/env python3
"""When did SIL first read a publication, and when did another publisher write about it? Offline and after the fact.

    python experiments/sil-reproduction/sil_early.py NCSC_JSON RUN_DIR [RUN_DIR ...]

NCSC_JSON holds the advisories to compare with: {"advisories": [{"id", "at", "cves"}]}, with the moment of the first version.
The moment of reading comes from the capture manifest of a run that sil_verify.py accepts, never from a date inside a
record. A run that does not verify counts for nothing. A moment before the other publisher is an order in time; it says
nothing about quality, and nothing about what the other knew. No comparison is a rate before 30 advisories have passed.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sil_verify  # noqa: E402

ENOUGH = 30


def when(value):
    at = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if at.tzinfo is None:
        raise ValueError("a time without a zone cannot be compared")
    return at


def first_reads(run_dirs, verify=sil_verify.verify_run):
    """(identifier -> first moment of reading with its run and capture, runs used, refused runs)."""
    seen, used, refused = {}, [], []
    for d in map(Path, run_dirs):
        if not verify(d)["ok"]:
            refused.append(d.name)
            continue
        result = json.loads((d / "result.json").read_text())
        found = result.get("publications")
        if not found:
            continue
        read = {m["sha256"]: m["retrieved_at"] for m in json.loads((d / "captures" / "manifest.json").read_text()) if m.get("sha256") in set(found["captures"])}
        commits = {}
        for digest in found["captures"]:
            commits[json.loads((d / "captures" / f"{digest}.bin").read_bytes())["sha"]] = digest
        used.append({"run": d.name, "from": min(read.values(), default=None)})
        followed = set(found["followed"])
        for p in found["publications"]:
            at, digest = min((read[commits[c]], commits[c]) for c in p["commits"])
            for cve in p["records"]:
                row = {"at": at, "run": d.name, "capture": digest, "publication": p["address"] or p["lead"], "followed": p["id"] in followed}
                if cve not in seen or when(at) < when(seen[cve]["at"]):
                    seen[cve] = row
    return seen, used, refused


def compare(advisories, seen, start):
    """One row per advisory first published after the first run. An earlier one was never a prospective case."""
    rows = []
    for a in advisories:
        if start is None or when(a["at"]) <= when(start):
            continue
        hits = [{"cve": c, **seen[c]} for c in a.get("cves") or [] if c in seen]
        first = min(hits, key=lambda h: when(h["at"]), default=None)
        hours = round((when(a["at"]) - when(first["at"])).total_seconds() / 3600, 1) if first else None
        rows.append({"id": a["id"], "at": a["at"], "numbers": len(a.get("cves") or []), "first_read": first, "hours_before": hours,
                     "outcome": "no_number_given" if not a.get("cves") else "not_read" if first is None else "read_before" if hours > 0 else "read_after"})
    return rows


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("advisories")
    p.add_argument("run_dirs", nargs="+")
    a = p.parse_args(argv)
    seen, used, refused = first_reads(a.run_dirs)
    start = min((u["from"] for u in used if u["from"]), key=when, default=None)
    rows = compare(json.loads(Path(a.advisories).read_text())["advisories"], seen, start)
    count = {k: sum(r["outcome"] == k for r in rows) for k in ("read_before", "read_after", "not_read", "no_number_given")}
    print(json.dumps({"start": start, "runs": used, "refused_runs": refused, "advisories": rows, "count": count, "enough_for_a_rate": len(rows) >= ENOUGH}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
