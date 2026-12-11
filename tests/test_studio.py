import json
import tempfile
import threading
import time
import unittest
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from ngbse.discovery import SearchResult
from ngbse.public_transport import Download
from ngbse.studio import Studio, LocalServer

NEW = "https://data.example.org/latest.json"
OLD = "https://archive.example.net/old.json"
METHOD = "https://method.example.com/guide"
QUESTION = "river measurement"
FOLLOW = "Which sampling method could account for the difference?"


def fixture(root):
    def search(query, limit):
        return SearchResult("observed", [{"url": NEW if query == QUESTION else METHOD,
                                          "title": "Public measurement sources"}])
    docs = {
        NEW: Download("observed", b'{"previousVersion":"https://archive.example.net/old.json","records":[{"code":"A","reading":9},{"code":"B","reading":3}]}', "application/json"),
        OLD: Download("observed", b'{"nextVersion":"https://data.example.org/latest.json","records":[{"code":"A","reading":3},{"code":"B","reading":3}]}', "application/json"),
        METHOD: Download("observed", b"Sampling method and record alignment documentation. <script>alert(1)</script>", "text/plain")}
    return Studio(root, providers={"index": search}, transport=lambda ep: docs[ep.reference])


def config(model=True):
    return {"question": QUESTION, "scope": "Public fixture", "providers": ["index"],
            "mode": "productive", "actions": 5, "rounds": 2, "hits": 1, "public": True,
            "model": {"runtime": "external", "model": "fixture-model", "max_jobs": 1,
                      "max_output_tokens": 1024} if model else None}


def make_receipt(report):
    envelope = report["model_handoff"]["request"]
    request = envelope["request"]
    gid = request["gap_ids"][0]
    proposal = {"gap_id": gid, "basis": [gid], "source_id": None, "question": FOLLOW,
                "expected": "Method documentation", "counter_observation": "Same methods",
                "rationale": "Assumption: the measurement method could differ"}
    return {"id": request["id"], "request_sha256": envelope["request_sha256"],
            "runtime": request["runtime"], "model": request["model"], "status": "completed",
            "output": json.dumps({"proposals": [proposal]}), "usage": None}


class StudioTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.studio = fixture(Path(temp.name) / "journals")
        self.server = LocalServer(self.studio)
        thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.studio.join)
        self.addCleanup(self.server.shutdown)

    def call(self, path, body=None, *, auth=True, origin=None, host=None):
        headers = {}
        if auth:
            headers["X-NGBSE-Token"] = self.server.token
        if body is not None:
            headers["Content-Type"] = "application/json"
            headers["Origin"] = self.server.origin if origin is None else origin
        if host is not None:
            headers["Host"] = host
        req = Request(self.server.origin + path, data=json.dumps(body).encode() if body is not None else None,
                      headers=headers)
        try:
            with urlopen(req, timeout=5) as response:
                return response.status, json.loads(response.read())
        except HTTPError as exc:
            with exc:
                return exc.code, json.loads(exc.read())

    def wait(self, rid):
        self.studio.join()
        code, result = self.call("/api/runs/" + rid)
        self.assertEqual(code, 200)
        return result

    def test_auth_origin_host_and_no_public_file_route(self):
        self.assertEqual(self.call("/api/runs", auth=False)[0], 403)
        self.assertEqual(self.call("/api/runs", host="other.test")[0], 403)
        self.assertEqual(self.call("/api/runs", config(), origin="https://other.test")[0], 403)
        self.assertEqual(self.call("/api/runs", config(), auth=False)[0], 403)
        self.assertEqual(self.call("/../.studio.lock")[0], 404)
        self.assertEqual(self.call("/api/runs/" + "a"*32)[0], 404)
        self.assertEqual(self.call("/api/runs")[1]["runs"], [])

    def test_explicit_public_opt_in_and_policy(self):
        for body in ({**config(), "public": False}, {**config(), "providers": ["arbitrary"]},
                     {**config(), "actions": 51}, {**config(), "model": {}}, {**config(), "extra": 1}):
            self.assertEqual(self.call("/api/runs", body)[0], 400)
        self.assertEqual(self.call("/api/runs")[1]["runs"], [])

    def test_complete_real_engine_model_handoff_and_reopen(self):
        code, start = self.call("/api/runs", config())
        self.assertEqual(code, 202)
        rid = start["id"]
        checkpoint = self.wait(rid)
        self.assertEqual(checkpoint["phase"], "awaiting_receipt")
        self.assertEqual(checkpoint["report"]["actions"], 3)
        head = checkpoint["report"]["head"]
        self.assertEqual(self.call("/api/runs/" + rid + "/resume",
                                   {"head": head, "selected": None, "skip_model": False})[0], 409)
        receipt = make_receipt(checkpoint["report"])
        self.assertEqual(self.call("/api/runs/" + rid + "/receipt",
                                   {"head": {"count": 0}, "receipt": json.dumps(receipt)})[0], 409)
        code, result = self.call("/api/runs/" + rid + "/receipt", {"head": head, "receipt": json.dumps(receipt)})
        self.assertEqual(code, 200)
        cid, = result["accepted_ids"]
        current = self.wait(rid)
        self.assertEqual(current["phase"], "awaiting_selection")
        code, _ = self.call("/api/runs/" + rid + "/resume",
                            {"head": current["report"]["head"], "selected": cid, "skip_model": False})
        self.assertEqual(code, 202)
        final = self.wait(rid)
        self.assertEqual(final["phase"], "finished")
        self.assertEqual(final["report"]["actions"], 5)
        self.assertEqual(list(final["report"]["rounds"].values())[-1]["query"], FOLLOW)
        self.assertEqual(len(final["events"]), final["report"]["head"]["count"])
        self.assertNotIn("payload", final["events"][0])
        self.assertEqual(self.call("/api/runs/" + rid + "/resume",
                                  {"head": final["report"]["head"], "selected": cid, "skip_model": False})[0], 409)
        self.assertEqual(fixture(self.studio.root).inspect(rid), final)

    def test_model_free_and_skip_model(self):
        _, started = self.call("/api/runs", config(False))
        r = self.wait(started["id"])
        self.assertEqual(r["phase"], "finished")
        self.assertFalse(r["report"]["model_jobs"])
        self.assertEqual(r["report"]["productive_followups"][0]["outcome"], "new_capture")
        _, started = self.call("/api/runs", config())
        rid = started["id"]
        r = self.wait(rid)
        self.assertEqual(self.call("/api/runs/" + rid + "/resume",
                                  {"head": r["report"]["head"], "selected": None, "skip_model": True})[0], 202)
        done = self.wait(rid)
        self.assertEqual(done["phase"], "finished")
        self.assertEqual(list(done["report"]["model_jobs"].values())[0]["status"], "cancelled")

    def test_busy_rejects_second_start_and_status_is_truthful(self):
        original = self.studio.transport
        entered, release = threading.Event(), threading.Event()

        def transport(endpoint):
            entered.set()
            if not release.wait(5):
                raise RuntimeError("Test timeout")
            return original(endpoint)

        self.studio.transport = transport
        try:
            _, started = self.call("/api/runs", config(False))
            self.assertTrue(entered.wait(5))
            self.assertEqual(self.call("/api/runs", config(False))[0], 409)
            self.assertEqual(self.call("/api/runs/" + started["id"])[1]["phase"], "running")
        finally:
            release.set()
        self.assertEqual(self.wait(started["id"])["phase"], "finished")
