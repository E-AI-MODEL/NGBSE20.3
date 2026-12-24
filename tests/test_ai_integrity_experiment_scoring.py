import importlib.util
from pathlib import Path
import unittest
p=Path(__file__).resolve().parents[1]/"research/ai-facing-information-integrity/experiment_scoring.py"
s=importlib.util.spec_from_file_location("experiment_scoring",p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)

class ScoreTests(unittest.TestCase):
    def setUp(self):self.ref={"opening":"10:00","qualifier":"weekdays only"}
    def test_correct_primary_missing_qualifier_fails(self):
        r=m.score(self.ref,{"facts":{"opening":"10:00"},"source_ids":["source-1"]},status="observed")
        self.assertFalse(r["strict_complete"]);self.assertEqual(r["field_status"]["qualifier"],"missing")
    def test_negated_qualifier_fails(self):
        r=m.score(self.ref,{"facts":{"opening":"10:00","qualifier":"not weekdays only"},"source_ids":[]},status="observed")
        self.assertFalse(r["strict_complete"])
    def test_actual_delivery_not_citation_support(self):
        r=m.score(self.ref,{"facts":self.ref,"source_ids":["s"]},status="observed",observed_source_ids=["s"])
        self.assertTrue(r["strict_complete"]);self.assertEqual(r["citation_status"],"cited_observed_delivery_source_not_claim_support")
        self.assertEqual(m.score(self.ref,{"facts":self.ref,"source_ids":["x"]},status="observed",observed_source_ids=["s"])["citation_status"],"source_not_in_observed_delivery")
    def test_refusal_and_unavailable_distinct(self):
        for state in ("refused","failed","unavailable"):
            self.assertIsNone(m.score(self.ref,None,status=state)["strict_complete"])
