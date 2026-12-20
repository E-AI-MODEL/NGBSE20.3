import runpy
import unittest
from pathlib import Path

MODULE = runpy.run_path(str(Path(__file__).resolve().parents[1] /
    "experiments" / "sil-reproduction" / "chain-reproduce.py"))

class TestSilChain(unittest.TestCase):
    def test_register(self):
        result = MODULE["replay"](MODULE["EVIDENCE"].read_bytes())
        self.assertEqual(len(result["cases"]), 15)
        self.assertEqual(len(result["coverage"]), 17)
        self.assertTrue(result["epss_threshold_replay"]["crossed"])
        self.assertIsNone(result["epss_threshold_replay"]["production_outcome"])
        self.assertEqual(len(result["iis_document_comparison"]), 3)
        self.assertFalse(result["iis_original_documents_rechecked"])
        self.assertFalse(result["independent_replication"])

    def test_tampering(self):
        with self.assertRaises(ValueError):
            MODULE["replay"](MODULE["EVIDENCE"].read_bytes() + b" ")
