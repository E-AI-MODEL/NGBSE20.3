import hmac
import io
import json
from pathlib import Path
import tempfile
import time
import unittest

from ngbse import hosted
from test_studio import fixture, config, make_receipt


class Bridge(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.owner = hosted.init(Path(temp.name) / "hosted")
        self.root = hosted.sites_root(self.owner, True)
        self.fx = fixture(Path(temp.name) / "fx")
        self.app = hosted.make_application(self.owner, self.fx.providers)

    def call(self, op, args=None, user="a", code=200, age=0, bad=False):
        msg = json.dumps(dict(protocol=hosted.SITES_PROTOCOL, time=int(time.time()) - age,
                              user=user*64, op=op, args=args or {}))
        key = hosted.token_at(self.owner if bad else self.root)
        sig = hmac.digest(key.encode(), msg.encode(), "sha256").hex()
        data = json.dumps(dict(payload=msg, signature=sig)).encode()
        env = dict(REQUEST_METHOD="POST", SCRIPT_NAME=hosted.MOUNT, PATH_INFO=hosted.SITES_PATH,
                   HTTP_HOST="eaimodel.nl", CONTENT_LENGTH=str(len(data)), CONTENT_TYPE="application/json")
        env.update({"wsgi.url_scheme": "https", "wsgi.input": io.BytesIO(data)})
        status = []
        obj = json.loads(b"".join(self.app(env, lambda s, h: status.append(s))))
        self.assertEqual(int(status[0].split()[0]), code, obj)
        return obj

    def work(self, rid):
        self.assertEqual(hosted.claim(self.root), rid)
        hosted.sites_execute(self.root, rid, self.fx.providers, self.fx.transport)
        hosted.finish(self.root, rid, "finished")
        return self.call("get", {"id": rid})

    def test_scopes(self):
        self.call("status", bad=True, code=403)
        self.call("status", age=120, code=403)
        self.assertEqual(self.call("status")["protocol"], hosted.SITES_PROTOCOL)
        args = dict(request="c"*32, config=config(False))
        rid = self.call("create", args)["id"]
        self.assertEqual(self.call("create", args)["id"], rid)
        self.call("create", dict(args, config=config()), code=409)
        self.call("get", {"id": rid}, user="b", code=404)
        self.assertEqual(self.call("list", user="b")["runs"], [])
        self.assertFalse(hosted.list_runs(self.owner, self.fx.providers)["runs"])
        self.assertEqual(self.work(rid)["phase"], "finished")

    def test_checkpoint(self):
        rid = self.call("create", dict(request="c"*32, config=config()))["id"]
        checkpoint = self.work(rid)
        self.assertEqual(checkpoint["phase"], "awaiting_receipt")
        report = checkpoint["report"]
        args = dict(id=rid, head=report["head"], receipt=make_receipt(report))
        self.call("receipt", args, user="b", code=404)
        self.call("receipt", dict(args, receipt={}), code=400)
        cid, = self.call("receipt", args)["accepted_ids"]
        self.call("receipt", args, code=409)
        latest = self.call("get", {"id": rid})
        self.assertEqual(latest["phase"], "awaiting_selection")
        choice = dict(id=rid, head=latest["report"]["head"], selected=cid, skip=False)
        self.call("resume", choice, user="b", code=404)
        self.call("resume", choice)
        final = self.work(rid)
        self.assertEqual(final["phase"], "finished")
        self.assertEqual(final["report"]["actions"], 5)
        self.assertEqual(len(final["events"]), final["report"]["head"]["count"])
