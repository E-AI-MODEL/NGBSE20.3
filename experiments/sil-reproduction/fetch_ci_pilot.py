"""Fetch a CI `sil-pilot` job log, rebuild the run tarball and verify it.

    python experiments/sil-reproduction/fetch_ci_pilot.py <job-id> --out /tmp/pilot

Needs the `gh` CLI with read access to the repository's Actions logs. The job prints
the tarball as base64 between SIL-PILOT-TGZ-BEGIN/END, preceded by its SHA-256.
GitHub log lines carry a timestamp prefix of varying width and can contain a UTF-8
BOM at chunk boundaries; both are stripped before decoding. Verification:
tarball hash equals the printed hash; every journal replays and its head equals
result.json; every captured body matches its SHA-256 in captures/manifest.json.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import re
import subprocess
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

STAMP = re.compile(r"^\ufeff?(?:\d{4}-\d{2}-\d{2}T[0-9:.]+Z )?")


def clean(lines):
    return [STAMP.sub("", line.rstrip("\r\n")).lstrip("\ufeff") for line in lines]


def extract(log_text):
    lines = clean(log_text.splitlines())
    printed = next((l.split()[0] for l in lines if re.fullmatch(r"[0-9a-f]{64}  sil-pilot\.tgz", l)), None)
    try:
        start = lines.index("SIL-PILOT-TGZ-BEGIN") + 1
        end = lines.index("SIL-PILOT-TGZ-END", start)
    except ValueError:
        raise ValueError("No tarball block in this log (job failed early or is not a sil-pilot job)")
    data = base64.b64decode("".join(lines[start:end]), validate=True)
    actual = hashlib.sha256(data).hexdigest()
    if printed is None or printed != actual:
        raise ValueError(f"Tarball hash mismatch: printed {printed}, rebuilt {actual}")
    return data, actual


def verify(run_root):
    from ngbse.ledger import Ledger
    report = []
    for d in sorted(p for p in Path(run_root).iterdir() if p.is_dir()):
        if not (d / "journal.sqlite").is_file():
            continue
        result = json.loads((d / "result.json").read_text())
        snap = Ledger(d / "journal.sqlite").read()
        manifest = json.loads((d / "captures" / "manifest.json").read_text())
        bodies = [m for m in manifest if m["status"] == "observed" and not m["cached"]]
        bad = [m["sha256"] for m in bodies
               if hashlib.sha256((d / "captures" / (m["sha256"] + ".bin")).read_bytes()).hexdigest() != m["sha256"]]
        entry = {"run": d.name, "events": snap["head"]["count"],
                 "head_matches_result": snap["head"] == result["ledger"]["head_after_stop"],
                 "captures": len(bodies), "bad_captures": bad, "stop": result["stop_reason"],
                 "counts": result["counts"]}
        if "previously_reported" in result["categories"]:  # runs with the readable, recomputable report
            import sil_verify
            full = sil_verify.verify_run(d)
            entry.update(findings_recomputed=full["revision_findings"], report_reproduced=full["report_reproduced"],
                         problems=full["problems"])
        report.append(entry)
    return report


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("job_id")
    p.add_argument("--repo", default="E-AI-MODEL/NGBSE20.3")
    p.add_argument("--out", required=True)
    p.add_argument("--log", help="use a saved log file instead of calling gh")
    a = p.parse_args(argv)
    if a.log:
        text = Path(a.log).read_text(encoding="utf-8", errors="replace")
    else:
        text = subprocess.run(["gh", "api", f"repos/{a.repo}/actions/jobs/{a.job_id}/logs"],
                              check=True, capture_output=True).stdout.decode("utf-8", errors="replace")
    data, digest = extract(text)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
        for member in tar.getmembers():  # untrusted archive: no absolute paths, traversal or links
            if (member.name.startswith(("/", "\\")) or ".." in Path(member.name).parts
                    or not (member.isfile() or member.isdir())):
                raise ValueError(f"Unsafe archive member: {member.name}")
        tar.extractall(out)
    report = verify(out / "sil-pilot")
    print(json.dumps({"tarball_sha256": digest, "runs": report}, indent=1))
    ok = all(r["head_matches_result"] and not r["bad_captures"] and not r.get("problems") for r in report) and report
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
