import runpy
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "experiments" / "sil-reproduction"
MODULE = runpy.run_path(str(DIR / "sil_pipeline.py"))

class SILPipelineTests(unittest.TestCase):
    def test_freshness(self):
        now = datetime(2026,12,20,tzinfo=timezone.utc)
        fresh = MODULE["fresh"]
        self.assertTrue(fresh("2026-11-20T00:00:00Z",now))
        self.assertFalse(fresh("2026-11-19T23:59:59Z",now))
        self.assertFalse(fresh("2026-12-21T00:00:00Z",now))
        with self.assertRaises(ValueError):
            fresh("2026-12-19",now)

    def test_native_loop(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = MODULE["run"](DIR / "ngbse-research.json", Path(tmp)/"run.sqlite",
                                   now=datetime(2026,12,21,tzinfo=timezone.utc))
            self.assertEqual(len(result["manifest"]),2)
            self.assertEqual(result["rejected"],[])
            self.assertTrue(result["research"]["current_gaps"])
            self.assertEqual(result["intake"]["received"],0)

    def test_stale_snapshots(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = MODULE["run"](DIR / "ngbse-research.json", Path(tmp)/"run.sqlite",
                                   now=datetime(2027,2,1,tzinfo=timezone.utc))
            self.assertTrue(result["rejected"])
            self.assertTrue(result["research"]["current_gaps"])
