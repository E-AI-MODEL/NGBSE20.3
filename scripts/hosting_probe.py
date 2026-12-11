"""One-time account capability probe, no public web endpoint.

Run from the private NGBSE checkout with a private directory outside the
actual web document root. No installation, credentials, permanent process,
scheduler, port or server configuration changes.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import time


def private_dir(directory, web_root):
    path = Path(directory).expanduser()
    web = Path(web_root).expanduser().resolve(strict=True)
    resolved = path.resolve()
    # Avoid creating anything in the document root, even before checking mode.
    if not web.is_dir() or resolved == web or web in resolved.parents or path.is_symlink():
        raise ValueError("Private directory must be outside the actual web root")
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not path.is_dir() or stat.S_IMODE(path.stat().st_mode) & 0o077:
        raise ValueError("Use a private directory, mode 0700")
    if hasattr(os, "getuid") and path.stat().st_uid != os.getuid():
        raise ValueError("Directory must belong to this account")
    return resolved


def run(directory, web_root, *, live=False):
    result = {"python": ".".join(str(x) for x in sys.version_info[:3]),
              "python_compatible": sys.version_info >= (3, 10),
              "sqlite": "not_run", "private_storage": "not_run",
              "subprocess": "not_run", "local_lock": "not_run",
              "public_transport": "not_run", "engine_smoke": "not_run",
              "web_application_mapping": "not_tested",
              "scheduler": "not_tested", "public_authentication": "not_tested",
              "live_requested": bool(live)}
    if not result["python_compatible"]:
        return result
    try:
        private = private_dir(directory, web_root)
    except (ValueError, OSError):
        result["private_storage"] = "failed"
        return result
    result["private_storage"] = "passed"
    try:
        with tempfile.TemporaryDirectory(prefix="capability-", dir=private) as td:
            import sqlite3
            db = Path(td) / "probe.sqlite"
            with sqlite3.connect(db) as connection:
                connection.execute("CREATE TABLE probe(value TEXT NOT NULL)")
                connection.execute("INSERT INTO probe VALUES(?)", ("ngbse-runtime",))
            with sqlite3.connect(db) as connection:
                if connection.execute("SELECT value FROM probe").fetchone() != ("ngbse-runtime",):
                    raise ValueError("SQLite readback")
            result["sqlite"] = "passed"
    except Exception:
        result["sqlite"] = "failed"
    try:
        r = subprocess.run([sys.executable, "-I", "-c", "print('ngbse-child-ok')"],
                           cwd=private, capture_output=True, timeout=5,
                           env={"PATH": os.defpath, "LANG": "C"})
        result["subprocess"] = "passed" if r.returncode == 0 and r.stdout == b"ngbse-child-ok\n" else "failed"
    except Exception:
        result["subprocess"] = "failed"
    try:
        import fcntl
        with tempfile.TemporaryFile(dir=private) as file:
            fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
            fcntl.flock(file, fcntl.LOCK_UN)
        result["local_lock"] = "passed"
    except Exception:
        result["local_lock"] = "failed"
    if live:
        try:
            from ngbse.public_transport import download_datacite
            t = time.monotonic()
            data = download_datacite("water quality", 1)
            result["public_transport"] = data.status
            result["public_transport_bytes"] = len(data.body or b"")
            result["public_transport_seconds"] = round(time.monotonic() - t, 3)
            if data.status == "observed":
                result["public_transport_sha256"] = hashlib.sha256(data.body).hexdigest()
        except Exception:
            result["public_transport"] = "failed"
        try:
            from ngbse.discovery_adapters import datacite_metadata
            from ngbse.ledger import Ledger
            from ngbse.orchestrator import execute, Policy, report
            with tempfile.TemporaryDirectory(prefix="engine-", dir=private) as td:
                journal = Ledger.create(Path(td) / "run.sqlite")
                r = execute(journal, "water quality", scope="Public runtime capability check",
                            providers={"datacite-metadata": datacite_metadata}, open_discovery=True,
                            structured_research=True, policy=Policy(max_actions=2, max_rounds=1, hits_per_search=1))
                result["engine_smoke"] = "passed" if r["documents"] and report(journal) == r else "no_capture"
                result["engine_actions"] = r["actions"]
                result["engine_documents"] = len(r["documents"])
                result["engine_model_jobs"] = len(r["model_jobs"])
        except Exception:
            result["engine_smoke"] = "failed"
    result["batch_ready"] = (all(result[k] == "passed" for k in ("sqlite", "private_storage", "subprocess", "local_lock"))
                             and result["public_transport"] == "observed" and result["engine_smoke"] == "passed")
    return result


def main():
    parser = argparse.ArgumentParser(description="Check account runtime without opening a service")
    parser.add_argument("--private-dir", required=True)
    parser.add_argument("--web-root", required=True, help="Actual public document root")
    parser.add_argument("--live", action="store_true", help="Perform at most three public metadata requests")
    args = parser.parse_args()
    print(json.dumps(run(args.private_dir, args.web_root, live=args.live), sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
