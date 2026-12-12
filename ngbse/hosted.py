"""Single-owner hosted Studio. WSGI only queues/reads; a separate CLI runs work.

No model calls, no public API access, no implicit retries, no WSGI background
threads. Initial account trial limits are deliberately distinct from engine limits.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager, closing
import fcntl
import hmac
import json
import os
from pathlib import Path
import re
import resource
import secrets
import signal
import sqlite3
import stat
import subprocess
import sys
import time
import uuid

from .ledger import Ledger
from .orchestrator import execute, report
from .public_transport import download_open_document
from .studio import ASSETS, Rejected, configuration, parse_json, RUN_ID

ORIGIN = "https://eaimodel.nl"
MOUNT = "/ngbse-api"
MAX_BODY = 16384
MAX_RUNS = 12
MAX_ACTIONS = 6
MAX_ROUNDS = 2
MAX_HITS = 2
MAX_PROVIDERS = 3
MAX_FILE = 32 * 1024 * 1024
MAX_STORAGE = 256 * 1024 * 1024
WORKER_SECONDS = 180
TOKEN = re.compile(r"[A-Za-z0-9_-]{43}")
RUN_ROUTE = re.compile(r"/api/runs/([0-9a-f]{32})")
CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; "
       "connect-src 'self'; img-src 'self' blob:; frame-ancestors 'none'; "
       "base-uri 'none'; form-action 'none'; object-src 'none'")


def default_root():
    return Path.home().resolve() / ".ngbse-hosted"


def trial_providers():
    from .discovery_adapters import datacite_metadata, datacite_sources, wikipedia
    # These are reviewed keyless search routes, not an end-source allowlist.
    # The two DataCite routes share one index and are not independent evidence.
    return {"datacite-metadata": datacite_metadata, "datacite": datacite_sources,
            "wikipedia": wikipedia}


def private_root(root, create=False):
    p = Path(root)
    if create:
        p.mkdir(mode=0o700, exist_ok=True)
    s = p.lstat()
    if not stat.S_ISDIR(s.st_mode) or s.st_mode & 0o077 or s.st_uid != os.getuid():
        raise ValueError("Private owner directory required")
    return p.resolve()


def private_open(path, flags, mode=0o600):
    fd = os.open(path, flags | os.O_NOFOLLOW, mode)
    s = os.fstat(fd)
    if not stat.S_ISREG(s.st_mode) or s.st_mode & 0o077 or s.st_uid != os.getuid():
        os.close(fd)
        raise ValueError("Private owner file required")
    return fd


def token_at(root):
    with os.fdopen(private_open(root / "owner-token.txt", os.O_RDONLY), "r", encoding="ascii") as f:
        token = f.read(128).strip()
    if not TOKEN.fullmatch(token):
        raise ValueError("Invalid owner token")
    return token


def init(root):
    root = private_root(root, create=True)
    try:
        fd = private_open(root / "owner-token.txt", os.O_WRONLY | os.O_CREAT | os.O_EXCL)
    except FileExistsError:
        token_at(root)  # never rotate a working key implicitly
    else:
        with os.fdopen(fd, "w", encoding="ascii") as f:
            f.write(secrets.token_urlsafe(32) + "\n")
    with queue_db(root) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS jobs (
            id TEXT PRIMARY KEY, created REAL NOT NULL, updated REAL NOT NULL,
            phase TEXT NOT NULL CHECK(phase IN ('queued','running','finished','interrupted')),
            body TEXT NOT NULL)""")
        db.commit()
    return root


@contextmanager
def queue_db(root):
    path = root / "queue.sqlite"
    fd = private_open(path, os.O_CREAT | os.O_RDWR)
    os.close(fd)
    with closing(sqlite3.connect(path, timeout=3)) as db:
        db.row_factory = sqlite3.Row
        yield db


def validate_body(body, providers):
    c = configuration(body, providers)
    if (body["model"] is not None or len(body["providers"]) > MAX_PROVIDERS
            or c["policy"].max_actions > MAX_ACTIONS
            or c["policy"].max_rounds > MAX_ROUNDS
            or c["policy"].hits_per_search > MAX_HITS):
        raise Rejected("Eigenaarstest: maximaal 6 acties, 2 rondes, 2 hits, 3 zoekroutes; BALLM uit.")
    return c


def enqueue(root, body, providers):
    validate_body(body, providers)
    with queue_db(root) as db:
        db.execute("BEGIN IMMEDIATE")
        count = db.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
        if db.execute("SELECT 1 FROM jobs WHERE phase IN ('queued','running')").fetchone():
            raise Rejected("Er staat al een onderzoek in de wachtrij of in uitvoering.", 409)
        # Hard count + preflight aggregate quota; no unbounded task creation.
        used = sum(p.stat().st_size for p in root.iterdir()
                   if p.is_file() and not p.is_symlink())
        if count >= MAX_RUNS or used + MAX_FILE > MAX_STORAGE:
            raise Rejected("Opslaggrens eigenaarstest bereikt.", 409)
        rid = uuid.uuid4().hex
        now = time.time()
        db.execute("INSERT INTO jobs VALUES (?,?,?,?,?)",
                   (rid, now, now, "queued", json.dumps(body, ensure_ascii=True)))
        db.commit()
    return {"id": rid, "phase": "queued"}


def list_runs(root, providers):
    with queue_db(root) as db:
        rows = list(db.execute("SELECT id,updated,phase FROM jobs ORDER BY updated DESC,id DESC"))
    busy = next((r["id"] for r in rows if r["phase"] in ("queued", "running")), None)
    return {"runs": [{"id": r["id"], "modified": r["updated"]} for r in rows],
            "busy": busy, "providers": list(providers)}


def journal_path(root, rid):
    if not RUN_ID.fullmatch(rid):
        raise Rejected("Onderzoek niet gevonden.", 404)
    return root / (rid + ".sqlite")


def inspect(root, rid, sites=False):
    path = journal_path(root, rid)
    with queue_db(root) as db:
        row = db.execute("SELECT phase FROM jobs WHERE id=?", (rid,)).fetchone()
    if not row:
        raise Rejected("Onderzoek niet gevonden.", 404)
    phase = row["phase"]
    result = {"id": rid, "phase": phase, "report": None, "events": []}
    if phase == "queued":
        result["message"] = "Wacht op de afzonderlijke serverworker. Er is nog geen bronactie uitgevoerd."
    elif phase == "running":
        result["message"] = "De serverworker heeft dit onderzoek in uitvoering genomen."
    else:
        try:
            if path.is_symlink() or not path.is_file():
                raise ValueError("No journal")
            ledger = Ledger(path)
            r = report(ledger)
            snap = ledger.read(anchor=r["head"])
            if snap["head"] != r["head"]:
                raise ValueError("Concurrent journal change")
            if phase == "finished" and r["status"] != "finished":
                hs = r.get("model_handoff", {}).get("status")
                if not sites or hs not in ("awaiting_receipt", "awaiting_selection"):
                    raise ValueError("Not finished")
                result["phase"] = hs
            result["report"] = r
            result["events"] = [{k: e[k] for k in ("seq", "id", "kind", "recorded_at", "digest")}
                                for e in snap["events"]]
        except Exception:
            result["phase"] = "interrupted"
            result["message"] = "Journaal niet beschikbaar of niet verifieerbaar."
        if phase == "interrupted":
            result["message"] = "Onderzoek onderbroken. Geen bronacties automatisch herhaald."
    return result


@contextmanager
def worker_lock(root):
    with os.fdopen(private_open(root / "worker.lock", os.O_CREAT | os.O_RDWR), "r+") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            yield None
        else:
            yield lock


def claim(root):
    # Caller holds cross-process worker lock. A prior dead worker is not retried.
    with queue_db(root) as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("UPDATE jobs SET phase='interrupted',updated=? WHERE phase='running'", (time.time(),))
        row = db.execute("SELECT id FROM jobs WHERE phase='queued' ORDER BY created LIMIT 1").fetchone()
        if row:
            db.execute("UPDATE jobs SET phase='running',updated=? WHERE id=?", (time.time(), row["id"]))
        db.commit()
    return row["id"] if row else None


def finish(root, rid, phase):
    with queue_db(root) as db:
        db.execute("UPDATE jobs SET phase=?,updated=? WHERE id=? AND phase='running'",
                   (phase, time.time(), rid))
        db.commit()


def execute_claimed(root, rid, providers, transport=download_open_document):
    """Worker child. No HTTP handler calls this."""
    path = journal_path(root, rid)
    with queue_db(root) as db:
        row = db.execute("SELECT phase,body FROM jobs WHERE id=?", (rid,)).fetchone()
    if not row or row["phase"] != "running" or path.exists() or path.is_symlink():
        raise ValueError("Not a new claimed job")
    config = validate_body(parse_json(row["body"]), providers)
    ledger = Ledger.create(path)
    r = execute(ledger, **config, open_transport=transport)
    if r["status"] != "finished" or report(ledger) != r:
        raise ValueError("Incomplete or unverifiable journal")


def run_once(root, sites=False):
    with worker_lock(root) as lock:
        if lock is None:
            return {"phase": "busy"}
        rid = claim(root)
        if rid is None:
            return {"phase": "idle"}
        phase = "interrupted"
        proc = None
        try:
            # Child inherits lock so a dead parent cannot cause concurrent writers.
            proc = subprocess.Popen([sys.executable, "-m", "ngbse.hosted", "_sites_child" if sites else "_child", rid],
                                    cwd=Path(__file__).resolve().parents[1],
                                    env={"HOME": str(root.parent), "PATH": os.defpath},
                                    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL, start_new_session=True,
                                    pass_fds=(lock.fileno(),))
            if proc.wait(timeout=WORKER_SECONDS) == 0:
                phase = "finished"
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait()
        except OSError:
            pass
        finally:
            finish(root, rid, phase)
        return {"id": rid, "phase": phase}


def response(start, status, value, mime="application/json; charset=utf-8", extra=()):
    raw = value if isinstance(value, bytes) else json.dumps(
        value, ensure_ascii=True, allow_nan=False).encode("utf-8")
    reason = {200:"OK",202:"Accepted",308:"Permanent Redirect",400:"Bad Request",
              403:"Forbidden",404:"Not Found",405:"Method Not Allowed",409:"Conflict",
              413:"Payload Too Large",500:"Internal Server Error",503:"Service Unavailable"}[status]
    start(f"{status} {reason}", [("Content-Type", mime), ("Content-Length", str(len(raw))),
          ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"),
          ("Referrer-Policy", "no-referrer"), ("X-Frame-Options", "DENY"),
          ("Content-Security-Policy", CSP), *extra])
    return [raw]


def mounted_path(env):
    script, path = env.get("SCRIPT_NAME", ""), env.get("PATH_INFO", "")
    if script == MOUNT:
        return path
    if not script and (path == MOUNT or path.startswith(MOUNT + "/")):
        return path[len(MOUNT):]
    raise Rejected("Niet gevonden.", 404)


def body_at(env):
    length = env.get("CONTENT_LENGTH", "")
    if env.get("HTTP_TRANSFER_ENCODING") or env.get("CONTENT_TYPE") != "application/json":
        raise Rejected("JSON vereist.")
    if not re.fullmatch(r"[0-9]{1,6}", length):
        raise Rejected("Ongeldige aanvraaglengte.")
    size = int(length)
    if not 0 < size <= MAX_BODY:
        raise Rejected("Aanvraag te groot.", 413)
    raw = env["wsgi.input"].read(size)
    if len(raw) != size:
        raise Rejected("Onvolledige aanvraag.")
    try:
        return parse_json(raw.decode("utf-8"))
    except UnicodeError:
        raise Rejected("UTF-8 vereist.") from None


# The Sites queue is separate from the owner application's queue.
SITES_PATH = "/v1/sites"
SITES_PROTOCOL = "ngbse-sites-v1"
SITES_ID = re.compile("[0-9a-f]{64}")


def sites_root(root, create=False):
    base = private_root(root / "sites", create)
    path = base / ".ngbse-hosted"
    return init(path) if create else private_root(path)


def sites_api(owner, env, providers):
    import hashlib
    from .studio import exact
    from . import handoff, model_exchange

    try:
        root = sites_root(owner)
        key = token_at(root).encode("ascii")
    except (OSError, ValueError):
        raise Rejected("Sites disabled", 503) from None
    data = body_at(env)
    exact(data, "payload signature")
    raw, sig = data["payload"], data["signature"]
    if (not isinstance(raw, str) or not isinstance(sig, str) or not SITES_ID.fullmatch(sig)
            or not hmac.compare_digest(sig, hmac.digest(key, raw.encode(), "sha256").hex())):
        raise Rejected("Invalid signature", 403)
    req = parse_json(raw)
    exact(req, "protocol time user op args")
    uid, op, args = req["user"], req["op"], req["args"]
    if (req["protocol"] != SITES_PROTOCOL or type(req["time"]) is not int
            or abs(time.time() - req["time"]) > 60 or not isinstance(uid, str)
            or not SITES_ID.fullmatch(uid)):
        raise Rejected("Invalid context", 403)
    if op == "status":
        return {"protocol": SITES_PROTOCOL, "providers": list(providers),
                "module_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "ballm": "manual", "budget": MAX_ACTIONS}
    with queue_db(root) as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""CREATE TABLE IF NOT EXISTS scopes(
            id TEXT PRIMARY KEY,owner TEXT NOT NULL,request TEXT NOT NULL,
            digest TEXT NOT NULL,UNIQUE(owner,request))""")
        if op == "list":
            return {"runs": [dict(row) for row in db.execute(
                "SELECT jobs.id,updated,phase FROM jobs JOIN scopes USING(id) WHERE owner=? ORDER BY updated DESC",
                (uid,))]}
        if op == "create":
            exact(args, "request config")
            request, config = args["request"], args["config"]
            if not isinstance(request, str) or not RUN_ID.fullmatch(request):
                raise Rejected("Invalid request id")
            sites_config(config, providers)
            digest = hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()
            prior = db.execute("SELECT id,digest FROM scopes WHERE owner=? AND request=?", (uid, request)).fetchone()
            if prior:
                if prior["digest"] != digest:
                    raise Rejected("Conflicting request", 409)
                return {"id": prior["id"], "duplicate": True}
            if (db.execute("SELECT COUNT(*) FROM jobs").fetchone()[0] >= MAX_RUNS
                    or sum(f.stat().st_size for f in root.iterdir() if f.is_file() and not f.is_symlink())
                    + MAX_FILE > MAX_STORAGE):
                raise Rejected("Storage limit", 409)
            rid = uuid.uuid4().hex
            task = {"start": config}
        else:
            if op not in ("get", "receipt", "resume") or not isinstance(args, dict):
                raise Rejected("Unknown operation", 404)
            rid = args.get("id")
            if not isinstance(rid, str) or not RUN_ID.fullmatch(rid) or not db.execute(
                    "SELECT 1 FROM scopes WHERE id=? AND owner=?", (rid, uid)).fetchone():
                raise Rejected("Unknown run", 404)
            if op == "get":
                db.commit()
                return inspect(root, rid, sites=True)
            row = db.execute("SELECT phase FROM jobs WHERE id=?", (rid,)).fetchone()
            if not row or row["phase"] != "finished":
                raise Rejected("No checkpoint", 409)
            ledger = Ledger(journal_path(root, rid))
            snap = ledger.read()
            if snap["head"] != args.get("head"):
                raise Rejected("Changed journal", 409)
            state = snap["state"]
            hs = handoff.status(state)
            if op == "receipt":
                exact(args, "id head receipt")
                if hs["status"] != "awaiting_receipt":
                    raise Rejected("No open request", 409)
                try:
                    result = model_exchange.submit(ledger, args["receipt"])
                except (ValueError, KeyError, TypeError):
                    raise Rejected("Invalid receipt") from None
                return {"status": result["status"], "accepted_ids": result["accepted_ids"]}
            exact(args, "id head selected skip")
            skip, selected = args["skip"], args["selected"]
            if (type(skip) is not bool or hs["status"] not in ("awaiting_receipt", "awaiting_selection")
                    or (hs["status"] == "awaiting_receipt" and not skip)
                    or (selected is not None and (skip or not isinstance(selected, str)
                                                  or selected not in hs["model_candidates"]))):
                raise Rejected("Invalid selection")
            task = {"resume": args}
        if db.execute("SELECT 1 FROM jobs WHERE phase IN ('queued','running')").fetchone():
            raise Rejected("Worker busy", 409)
        now = time.time()
        if op == "create":
            db.execute("INSERT INTO scopes VALUES (?,?,?,?)", (rid, uid, request, digest))
            db.execute("INSERT INTO jobs VALUES (?,?,?,?,?)", (rid, now, now, "queued", json.dumps(task)))
        else:
            db.execute("UPDATE jobs SET body=?,phase='queued',updated=? WHERE id=?", (json.dumps(task), now, rid))
        db.commit()
        return {"id": rid, "phase": "queued"}


def sites_config(body, providers):
    c = configuration(body, providers)
    if (len(body["providers"]) > MAX_PROVIDERS or body["actions"] > MAX_ACTIONS
            or body["rounds"] > MAX_ROUNDS or body["hits"] > MAX_HITS
            or (body["model"] and (body["model"]["runtime"] != "external"
                                   or body["model"]["max_jobs"] != 1))):
        raise Rejected("Sites limit exceeded")
    return c


def sites_execute(root, rid, providers, transport=download_open_document):
    from .orchestrator import resume
    with queue_db(root) as db:
        row = db.execute("SELECT body FROM jobs WHERE id=? AND phase='running'", (rid,)).fetchone()
    if not row:
        raise ValueError("Missing claim")
    task = parse_json(row["body"])
    path = journal_path(root, rid)
    if "start" in task:
        if path.exists() or path.is_symlink():
            raise ValueError("Existing journal")
        config = sites_config(task["start"], providers)
        ledger = Ledger.create(path)
        result = execute(ledger, **config, open_transport=transport)
    else:
        args = task["resume"]
        ledger = Ledger(path)
        snap = ledger.read()
        if args["head"] != snap["head"]:
            raise ValueError("Stale resume")
        order = snap["state"]["orchestration"]["model_handoff"]["provider_order"]
        result = resume(ledger, providers={p: providers[p] for p in order},
                        selected_candidate=args["selected"], skip_model=args["skip"], open_transport=transport)
    if report(ledger) != result or (result["status"] != "finished" and
                                    result.get("model_handoff", {}).get("status") != "awaiting_receipt"):
        raise ValueError("Incomplete checkpoint")


def make_application(root=None, providers=None):
    """No initialization on import or unauthenticated request."""
    providers = trial_providers() if providers is None else dict(providers)

    def app(env, start):
        try:
            if env.get("wsgi.url_scheme") != "https" or env.get("HTTP_HOST") not in ("eaimodel.nl", "eaimodel.nl:443"):
                raise Rejected("HTTPS en de vaste host zijn vereist.", 403)
            path = mounted_path(env)
            method = env.get("REQUEST_METHOD")
            if env.get("QUERY_STRING"):
                raise Rejected("Geen queryparameters toegestaan.")
            if method == "GET" and path == "":
                return response(start, 308, {"location": MOUNT + "/"}, extra=(("Location", MOUNT + "/"),))
            if method == "GET" and path in ("/", "/studio.js", "/studio.css"):
                name, mime = {"/": ("index.html", "text/html; charset=utf-8"),
                              "/studio.js": ("studio.js", "text/javascript; charset=utf-8"),
                              "/studio.css": ("studio.css", "text/css; charset=utf-8")}[path]
                raw = (ASSETS / name).read_bytes()
                if path == "/":
                    raw = raw.replace(b"<head>", b'<head><meta name="ngbse-hosted" content="1">', 1)
                return response(start, 200, raw, mime)
            if method not in ("GET", "POST"):
                raise Rejected("Methode niet toegestaan.", 405)
            try:
                private = private_root(default_root() if root is None else root)
                expected = token_at(private)
            except (OSError, ValueError):
                raise Rejected("Eigenaarstest nog niet geconfigureerd.", 503) from None
            if path == SITES_PATH and method == "POST":
                return response(start, 200, sites_api(private, env, providers))
            supplied = env.get("HTTP_X_NGBSE_TOKEN", "")
            if not TOKEN.fullmatch(supplied) or not hmac.compare_digest(supplied, expected):
                raise Rejected("Ongeldige toegangssleutel.", 403)
            if method == "POST" and env.get("HTTP_ORIGIN") != ORIGIN:
                raise Rejected("Ongeldige oorsprong.", 403)
            if path == "/api/runs":
                if method == "GET":
                    return response(start, 200, list_runs(private, providers))
                return response(start, 202, enqueue(private, body_at(env), providers))
            match = RUN_ROUTE.fullmatch(path)
            if method == "GET" and match:
                return response(start, 200, inspect(private, match[1]))
            raise Rejected("Niet gevonden.", 404)
        except Rejected as exc:
            return response(start, exc.status, {"error": str(exc)})
        except Exception:
            return response(start, 500, {"error": "Serverfout. Geen automatische herhaling."})
    return app


def main():
    parser = argparse.ArgumentParser(description="Private hosted NGBSE owner trial")
    parser.add_argument("command", choices=["init", "run-once", "_child", "sites-init", "sites-once", "_sites_child"])
    parser.add_argument("id", nargs="?")
    args = parser.parse_args()
    root = default_root()
    os.umask(0o077)
    if args.command == "sites-init":
        sites_root(private_root(root), True)
        print("Private Sites queue initialized. No key printed.")
    elif args.command == "sites-once":
        print(json.dumps(run_once(sites_root(private_root(root)), sites=True)))
    elif args.command == "_sites_child":
        resource.setrlimit(resource.RLIMIT_FSIZE, (MAX_FILE, MAX_FILE))
        sites_execute(private_root(root), args.id, trial_providers())
    elif args.command == "init":
        init(root)
        print("Private owner configuration ready. Do not share owner-token.txt.")
    elif args.command == "run-once":
        print(json.dumps(run_once(private_root(root))))
    else:
        resource.setrlimit(resource.RLIMIT_FSIZE, (MAX_FILE, MAX_FILE))
        execute_claimed(private_root(root), args.id, trial_providers())


if __name__ == "__main__":
    main()
