import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

P=Path(__file__).resolve().parents[1]/"research/ai-facing-information-integrity"
sys.path.insert(0,str(P))
try:
    import pipeline
    import verify_storage
finally:
    sys.path.remove(str(P))

class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.storage=Path(self.temp.name)/"store"
        pipeline.batch_run(P/"fixtures/capture-manifest.json",P/"fixtures",self.storage,limit=2)
        pipeline.batch_run(P/"fixtures/capture-manifest.json",P/"fixtures",self.storage,limit=2)
    def test_roundtrip(self):
        report=verify_storage.verify(self.storage)
        self.assertEqual(report["verified_batches"],2)
        self.assertEqual(report["verified_hostnames"],3)
        self.assertEqual(report["pending_uncommitted_batches"],[])
        self.assertFalse(report["field_validation"])
    def test_raw_tamper(self):
        raw=next((self.storage/"raw").iterdir())
        raw.write_bytes(b"fixture alteration")
        with self.assertRaisesRegex(ValueError,"raw digest"):
            verify_storage.verify(self.storage)
    def test_export_tamper(self):
        path=self.storage/"batches/000001/observations.jsonl"
        rows=[json.loads(line) for line in path.read_text().splitlines()]
        rows[0]["status"]="error"
        path.write_text("\n".join(map(json.dumps,rows))+"\n")
        with self.assertRaisesRegex(ValueError,"JSONL differs"):
            verify_storage.verify(self.storage)
    def test_incomplete_checkpoint_reported(self):
        (self.storage/"batches/000003").mkdir()
        self.assertEqual(verify_storage.verify(self.storage)["pending_uncommitted_batches"],["000003"])
