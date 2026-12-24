import importlib.util
import os
from pathlib import Path
import unittest

P=Path(__file__).resolve().parents[1]/"research/ai-facing-information-integrity"
spec=importlib.util.spec_from_file_location("archive_example",P/"archive_example.py")
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
class ArchiveControlTests(unittest.TestCase):
    def test_bad_record_rejected(self):
        for x in (b"",b"0"*a.LENGTH):
            with self.assertRaises(ValueError): a.verify(x)
    def test_required_headers_duplicate_rejected(self):
        with self.assertRaises(ValueError):
            a.headers(b"HTTP/1.1 200 \r\nContent-Length: 1\r\nContent-Length: 2",{"content-length"})
    @unittest.skipUnless(os.environ.get("AI_INTEGRITY_CC_CONTROL"),"retrieve publisher-documented byte range separately")
    def test_replay_actual_archive(self):
        data=Path(os.environ["AI_INTEGRITY_CC_CONTROL"]).read_bytes()
        v=a.verify(data)
        self.assertTrue(v["warc_payload_sha1_verified"])
        self.assertEqual(v["payload_bytes"],65342)
        self.assertEqual(v["field_domains"],0)
        with self.assertRaises(ValueError):a.verify(data[:-1]+bytes([data[-1]^1]))
