import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ngbse import hosted
from test_studio import fixture, config


class HostedTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = hosted.init(Path(temp.name) / "hosted")
        self.token = hosted.token_at(self.root)
        self.fixture = fixture(Path(temp.name) / "fixture")
        self.app = hosted.make_application(self.root, self.fixture.providers)

    def call(self, path, body=None, auth=True, **overrides):
        data = b"" if body is None else json.dumps(body).encode()
        env = {"REQUEST_METHOD": "GET" if body is None else "POST",
               "SCRIPT_NAME": hosted.MOUNT, "PATH_INFO": path, "QUERY_STRING": "",
               "wsgi.url_scheme": "https", "HTTP_HOST": "eaimodel.nl",
               "wsgi.input": io.BytesIO(data), "CONTENT_LENGTH": str(len(data)),
               "CONTENT_TYPE": "application/json", "HTTP_ORIGIN": hosted.ORIGIN,
               "HTTP_X_NGBSE_TOKEN": self.token if auth else ""}
        env.update(overrides)
        status = []
        raw = b"".join(self.app(env, lambda s, h: status.append((s, dict(h)))))
        code = int(status[0][0].split()[0])
        headers = status[0][1]
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertNotIn("Access-Control-Allow-Origin", headers)
        self.assertIn("frame-ancestors 'none'", headers["Content-Security-Policy"])
        self.assertEqual(int(headers["Content-Length"]), len(raw))
        return code, json.loads(raw) if headers["Content-Type"].startswith("application/json") else raw

    def test_auth_and_mount(self):
        self.assertEqual(self.call("/api/runs", auth=False)[0], 403)
        self.assertEqual(self.call("/api/runs", HTTP_X_NGBSE_TOKEN="A"*43)[0], 403)
        self.assertEqual(self.call("/api/runs", **{"wsgi.url_scheme": "http"})[0], 403)
        self.assertEqual(self.call("/api/runs", HTTP_HOST="evil.test")[0], 403)
        self.assertEqual(self.call("/api/runs", SCRIPT_NAME="")[0], 404)
        self.assertEqual(self.call(hosted.MOUNT + "/api/runs", SCRIPT_NAME="")[0], 200)
        self.assertEqual(self.call("/api/runs", config(False), HTTP_ORIGIN="https://evil.test")[0], 403)
        self.assertEqual(self.call("/../owner-token.txt")[0], 404)
        self.assertEqual(self.call("/api/runs", QUERY_STRING="token=secret")[0], 400)
        self.assertEqual(self.call("/api/runs", REQUEST_METHOD="OPTIONS")[0], 405)
        self.assertEqual(self.call("/api/runs")[1]["runs"], [])

    def test_static_only_and_redirect(self):
        self.assertEqual(self.call("", auth=False)[0], 308)
        code, raw = self.call("/", auth=False)
        self.assertEqual(code, 200)
        self.assertIn(b'name="ngbse-hosted"', raw)
        self.assertNotIn(self.token.encode(), raw)
        self.assertEqual(self.call("/studio.js", auth=False)[0], 200)

    def test_limits_and_opt_in(self):
        for body in ({**config(False), "public": False}, config(),
                     {**config(False), "actions": 7}, {**config(False), "hits": 3},
                     {**config(False), "rounds": 3}, {**config(False), "providers": ["unknown"]}):
            self.assertEqual(self.call("/api/runs", body)[0], 400)
        self.assertEqual(self.call("/api/runs", config(False), CONTENT_LENGTH="999999")[0], 413)
        self.assertEqual(self.call("/api/runs")[1]["runs"], [])

    def test_queue_and_real_fixture_engine(self):
        code, data = self.call("/api/runs", config(False))
        self.assertEqual(code, 202)
        rid = data["id"]
        self.assertEqual(data["phase"], "queued")
        self.assertEqual(self.call("/api/runs/" + rid)[1]["phase"], "queued")
        self.assertFalse((self.root / (rid + ".sqlite")).exists())
        self.assertEqual(self.call("/api/runs", config(False))[0], 409)
        with hosted.worker_lock(self.root) as lock:
            self.assertIsNotNone(lock)
            self.assertEqual(hosted.run_once(self.root), {"phase": "busy"})
            self.assertEqual(hosted.claim(self.root), rid)
            self.assertEqual(self.call("/api/runs/" + rid)[1]["phase"], "running")
            hosted.execute_claimed(self.root, rid, self.fixture.providers, self.fixture.transport)
            hosted.finish(self.root, rid, "finished")
        other = hosted.make_application(self.root, self.fixture.providers)
        self.app = other
        data = self.call("/api/runs/" + rid)[1]
        self.assertEqual(data["phase"], "finished")
        self.assertEqual(data["report"]["status"], "finished")
        self.assertGreater(len(data["report"]["documents"]), 0)
        self.assertEqual(len(data["events"]), data["report"]["head"]["count"])
        self.assertIsNone(self.call("/api/runs")[1]["busy"])
        self.assertEqual(hosted.run_once(self.root), {"phase": "idle"})

    def test_abandoned_worker_never_retries(self):
        rid = self.call("/api/runs", config(False))[1]["id"]
        with hosted.worker_lock(self.root):
            self.assertEqual(hosted.claim(self.root), rid)
        self.assertEqual(hosted.run_once(self.root), {"phase": "idle"})
        self.assertEqual(self.call("/api/runs/" + rid)[1]["phase"], "interrupted")
        self.assertFalse((self.root / (rid + ".sqlite")).exists())

    def test_process_failure_and_storage_limit(self):
        rid = self.call("/api/runs", config(False))[1]["id"]
        with patch.object(hosted.subprocess, "Popen", side_effect=OSError):
            self.assertEqual(hosted.run_once(self.root), {"id": rid, "phase": "interrupted"})
        with patch.object(hosted, "MAX_RUNS", 1):
            self.assertEqual(self.call("/api/runs", config(False))[0], 409)

    def test_private_secret(self):
        self.assertEqual(os.stat(self.root / "owner-token.txt").st_mode & 0o777, 0o600)
        self.assertEqual(hosted.token_at(hosted.init(self.root)), self.token)
        os.chmod(self.root / "owner-token.txt", 0o644)
        self.assertEqual(self.call("/api/runs")[0], 503)
        self.assertEqual(self.call("/api/runs", config(False))[0], 503)
