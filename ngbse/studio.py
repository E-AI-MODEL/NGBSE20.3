"""Single-owner, loopback-only Research Studio. No new research engine.

The browser is not a trusted worker. It selects explicit public actions; the
existing engine and ledger validate them. Never expose this server to a LAN
or public reverse proxy. It is not a multi-user hosting solution.
"""
from __future__ import annotations

import argparse
import hmac
import json
import os
import re
import secrets
import stat
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .collectors import unique_object
from .discovery_contract import text_ok
from .explore import PROVIDERS
from .handoff import validate as validate_handoff
from .ledger import Ledger
from .model_exchange import submit
from .orchestrator import Policy, execute, lexical_query, report, resume
from .public_transport import download_open_document

ASSETS = Path(__file__).with_name("studio_assets")
STATIC = {"/": ("index.html", "text/html; charset=utf-8"),
          "/studio.css": ("studio.css", "text/css; charset=utf-8"),
          "/studio.js": ("studio.js", "text/javascript; charset=utf-8")}
RUN_ID = re.compile(r"[0-9a-f]{32}")
ROUTE = re.compile(r"/api/runs/([0-9a-f]{32})(?:/(receipt|resume))?")
MAX_BODY = 1_000_000


class Rejected(ValueError):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def exact(value, keys):
    if not isinstance(value, dict) or set(value) != set(keys.split()):
        raise Rejected("Ongeldige aanvraag.")


def parse_json(raw):
    try:
        return json.loads(raw, object_pairs_hook=unique_object,
                          parse_constant=lambda value: (_ for _ in ()).throw(ValueError("Non-finite JSON")))
    except (ValueError, TypeError, RecursionError, UnicodeError):
        raise Rejected("Ongeldige JSON.") from None


def configuration(body, providers):
    exact(body, "question scope providers mode actions rounds hits public model")
    if (body["public"] is not True or not text_ok(body["question"], 2000)
            or not lexical_query(body["question"]) or not text_ok(body["scope"], 2000)
            or not isinstance(body["providers"], list) or not body["providers"]
            or any(not isinstance(p, str) or p not in providers for p in body["providers"])
            or len(set(body["providers"])) != len(body["providers"])
            or body["mode"] not in ("explore", "structured", "productive")):
        raise Rejected("Vul een openbare vraag, afbakening en minstens een zoekindex in.")
    productive = body["mode"] == "productive"
    if (type(body["rounds"]) is not int or
            (productive and body["rounds"] < 2) or (not productive and body["rounds"] != 1)):
        raise Rejected("Kies bij vervolgonderzoek minstens twee rondes.")
    try:
        policy = Policy(max_actions=body["actions"], max_rounds=body["rounds"], hits_per_search=body["hits"])
    except (TypeError, ValueError):
        raise Rejected("Ongeldig actie-, ronde- of zoekbudget.") from None
    model = body["model"]
    if model is not None:
        exact(model, "runtime model max_jobs max_output_tokens")
        if not productive:
            raise Rejected("BALLM hoort bij vervolgonderzoek.")
        try:
            validate_handoff({**model, "hits_per_search": policy.hits_per_search,
                              "passages_per_document": policy.passages_per_document,
                              "provider_order": body["providers"]}, body["providers"])
        except (ValueError, TypeError):
            raise Rejected("Ongeldige modelinstellingen.") from None
    return {"question": body["question"], "scope": body["scope"],
            "providers": {name: providers[name] for name in body["providers"]},
            "policy": policy, "open_discovery": True,
            "structured_research": body["mode"] != "explore",
            "productive_research": productive, "model_handoff": model}


class Studio:
    """One local worker at a time; journals are the durable state."""

    def __init__(self, root, *, providers=None, transport=download_open_document):
        path = Path(root).expanduser()
        path.mkdir(mode=0o700, parents=True, exist_ok=True)
        if path.is_symlink() or not path.is_dir() or stat.S_IMODE(path.stat().st_mode) & 0o077:
            raise ValueError("Choose a private, non-symlink journal directory (mode 0700)")
        if hasattr(os, "getuid") and path.stat().st_uid != os.getuid():
            raise ValueError("Journal directory must belong to the current user")
        self.root = path.resolve()
        self.providers = dict(PROVIDERS if providers is None else providers)
        self.transport = transport
        self.lock = threading.RLock()
        self.busy = None
        self.worker = None
        self.errors = {}

    def journal(self, rid):
        if not isinstance(rid, str) or not RUN_ID.fullmatch(rid):
            raise Rejected("Onderzoek niet gevonden.", 404)
        path = self.root / (rid + ".sqlite")
        if path.is_symlink() or not path.is_file():
            raise Rejected("Onderzoek niet gevonden.", 404)
        return Ledger(path)

    def require_idle(self):
        if self.busy is not None:
            raise Rejected("Er loopt al een onderzoeksactie.", 409)

    def launch(self, rid, task):
        self.require_idle()
        self.busy = rid
        self.errors.pop(rid, None)

        def work():
            failed = False
            try:
                task()
            except Exception:
                # The ledger retains any completed/pending events. Never
                # leak file paths, provider exceptions or restart implicitly.
                failed = True
            finally:
                with self.lock:
                    if failed:
                        self.errors[rid] = "Onderzoek onderbroken. Bekijk het journaal; er is niets automatisch herhaald."
                    self.busy = None

        self.worker = threading.Thread(target=work, name="ngbse-local-research", daemon=False)
        try:
            self.worker.start()
        except RuntimeError:
            self.busy = None
            self.errors[rid] = "Onderzoek kon niet starten."
            raise Rejected("Onderzoek kon niet starten.", 500) from None

    def start(self, body):
        config = configuration(body, self.providers)
        with self.lock:
            self.require_idle()
            rid = uuid.uuid4().hex
            ledger = Ledger.create(self.root / (rid + ".sqlite"))
            self.launch(rid, lambda: execute(ledger, **config, open_transport=self.transport))
            return {"id": rid, "phase": "running"}

    def list(self):
        with self.lock:
            rows = [{"id": p.stem, "modified": p.stat().st_mtime}
                    for p in self.root.glob("*.sqlite")
                    if RUN_ID.fullmatch(p.stem) and p.is_file() and not p.is_symlink()]
            rows.sort(key=lambda r: (r["modified"], r["id"]), reverse=True)
            return {"runs": rows, "busy": self.busy, "providers": list(self.providers)}

    def inspect(self, rid):
        with self.lock:
            ledger = self.journal(rid)
            if self.busy == rid:
                return {"id": rid, "phase": "running", "report": None, "events": []}
            try:
                result = report(ledger)
                snap = ledger.read(anchor=result["head"])
                if snap["head"] != result["head"]:
                    raise ValueError("Concurrent journal change")
            except Exception:
                return {"id": rid, "phase": "interrupted", "report": None, "events": [],
                        "message": self.errors.get(rid, "Journaal niet leesbaar of niet geïnitialiseerd.")}
            handoff = result.get("model_handoff", {}).get("status")
            phase = ("finished" if result["status"] == "finished" else
                     handoff if handoff in {"awaiting_receipt", "awaiting_selection"} else "interrupted")
            events = [{k: e[k] for k in ("seq", "id", "kind", "recorded_at", "digest")} for e in snap["events"]]
            return {"id": rid, "phase": phase, "report": result, "events": events,
                    "message": self.errors.get(rid)}

    def at_head(self, rid, head):
        self.require_idle()
        ledger = self.journal(rid)
        snap = ledger.read()
        if head != snap["head"]:
            raise Rejected("Het journaal is gewijzigd. Open de actuele stand.", 409)
        return ledger, snap["state"]

    def receipt(self, rid, body):
        exact(body, "head receipt")
        if not isinstance(body["receipt"], str) or len(body["receipt"].encode("utf-8")) > 600_000:
            raise Rejected("Kies een geldig receipt-bestand (maximaal 600 kB).")
        receipt = parse_json(body["receipt"])
        with self.lock:
            ledger, state = self.at_head(rid, body["head"])
            from .handoff import status
            if (state["orchestration"] or {}).get("model_handoff") is None or status(state)["status"] != "awaiting_receipt":
                raise Rejected("Er staat geen modelrequest open.", 409)
            try:
                result = submit(ledger, receipt)
            except (ValueError, KeyError, TypeError):
                raise Rejected("Receipt komt niet overeen met het openstaande request.") from None
            return {"status": result["status"], "accepted_ids": result["accepted_ids"]}

    def continue_run(self, rid, body):
        exact(body, "head selected skip_model")
        if type(body["skip_model"]) is not bool or (body["selected"] is not None and
                (not isinstance(body["selected"], str) or body["skip_model"])):
            raise Rejected("Kies één vervolgactie.")
        with self.lock:
            ledger, state = self.at_head(rid, body["head"])
            from .handoff import status, selected_valid
            config = (state["orchestration"] or {}).get("model_handoff")
            if config is None or any(p not in self.providers for p in config["provider_order"]):
                raise Rejected("Geen ondersteund modelpauzepunt.", 409)
            hs = status(state)
            if (hs["status"] not in {"awaiting_receipt", "awaiting_selection"}
                    or (hs["status"] == "awaiting_receipt" and not body["skip_model"])):
                raise Rejected("Lever een receipt aan of sla het model over.", 409)
            checkpoint = state["orchestration_rounds"][hs["round_id"]]["checkpoint"]
            if not selected_valid(state, checkpoint, body["selected"]):
                raise Rejected("Dit modelvoorstel is niet beschikbaar.")
            self.launch(rid, lambda: resume(ledger, providers={p: self.providers[p] for p in config["provider_order"]},
                                            selected_candidate=body["selected"], skip_model=body["skip_model"],
                                            open_transport=self.transport))
            return {"id": rid, "phase": "running"}

    def join(self):
        with self.lock:
            worker = self.worker
        if worker is not None:
            worker.join()


class LocalServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, studio, port=0):
        self.studio = studio
        self.token = secrets.token_urlsafe(32)
        super().__init__(("127.0.0.1", port), Handler)
        self.host = "127.0.0.1:" + str(self.server_address[1])
        self.origin = "http://" + self.host

    @property
    def launch_url(self):
        return self.origin + "/#token=" + self.token


class Handler(BaseHTTPRequestHandler):
    server_version = "NGBSE-local"
    sys_version = ""

    def setup(self):
        super().setup()
        self.connection.settimeout(15)

    def log_message(self, *_):
        pass  # no local token, source data or question logging

    def send(self, code, body, mime="application/json; charset=utf-8"):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=True, allow_nan=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' blob:; "
                         "frame-ancestors 'none'; base-uri 'none'; form-action 'none'; object-src 'none'")
        self.end_headers()
        self.wfile.write(body)

    def authorize(self, post=False, api=True):
        if self.headers.get_all("Host") != [self.server.host]:
            raise Rejected("Ongeldige lokale host.", 403)
        if api:
            values = self.headers.get_all("X-NGBSE-Token") or []
            if len(values) != 1 or not hmac.compare_digest(values[0].encode("utf-8"), self.server.token.encode("ascii")):
                raise Rejected("Open de lokale Studio-link opnieuw.", 403)
        if post and self.headers.get_all("Origin") != [self.server.origin]:
            raise Rejected("Ongeldige oorsprong.", 403)

    def body(self):
        if self.headers.get_all("Transfer-Encoding") or self.headers.get_all("Content-Type") != ["application/json"]:
            raise Rejected("JSON vereist.")
        lengths = self.headers.get_all("Content-Length") or []
        if len(lengths) != 1 or not re.fullmatch(r"[0-9]{1,8}", lengths[0]):
            raise Rejected("Ongeldige aanvraaglengte.")
        length = int(lengths[0])
        if not 0 < length <= MAX_BODY:
            raise Rejected("Aanvraag te groot.", 413)
        raw = self.rfile.read(length)
        if len(raw) != length:
            raise Rejected("Onvolledige aanvraag.")
        try:
            return parse_json(raw.decode("utf-8"))
        except UnicodeError:
            raise Rejected("UTF-8 vereist.") from None

    def do_GET(self):
        try:
            if self.path in STATIC:
                self.authorize(api=False)
                name, mime = STATIC[self.path]
                self.send(200, (ASSETS / name).read_bytes(), mime)
                return
            self.authorize()
            if self.path == "/api/runs":
                self.send(200, self.server.studio.list())
                return
            route = ROUTE.fullmatch(self.path)
            if route and route[2] is None:
                self.send(200, self.server.studio.inspect(route[1]))
                return
            raise Rejected("Niet gevonden.", 404)
        except Rejected as exc:
            self.send(exc.status, {"error": str(exc)})
        except Exception:
            self.send(500, {"error": "Lokale Studio-fout."})

    def do_POST(self):
        try:
            self.authorize(post=True)
            body = self.body()
            if self.path == "/api/runs":
                self.send(202, self.server.studio.start(body))
                return
            route = ROUTE.fullmatch(self.path)
            if route and route[2] == "receipt":
                self.send(200, self.server.studio.receipt(route[1], body))
                return
            if route and route[2] == "resume":
                self.send(202, self.server.studio.continue_run(route[1], body))
                return
            raise Rejected("Niet gevonden.", 404)
        except Rejected as exc:
            self.send(exc.status, {"error": str(exc)})
        except Exception:
            self.send(500, {"error": "Lokale Studio-fout. Controleer het journaal."})


def main():
    parser = argparse.ArgumentParser(description="Start the private local Research Studio (macOS/Linux).")
    parser.add_argument("--root", type=Path, default=Path.home() / ".ngbse" / "studio")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    # Advisory process lock prevents two Studio instances using one root.
    # This is a trusted local-owner tool, not isolation from other same-user
    # processes or concurrent CLI mutations of the same journal.
    import fcntl
    studio = Studio(args.root)
    fd = os.open(studio.root / ".studio.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "r+") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            parser.error("A Studio is already using this journal directory")
        with LocalServer(studio, args.port) as server:
            print("Research Studio (local only): " + server.launch_url, flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
            finally:
                studio.join()


if __name__ == "__main__":
    main()
