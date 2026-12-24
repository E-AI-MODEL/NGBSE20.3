import importlib.util
from pathlib import Path
import unittest
p=Path(__file__).resolve().parents[1]/"research/ai-facing-information-integrity/representation_quality.py"
s=importlib.util.spec_from_file_location("representation_quality",p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)

class QualityTests(unittest.TestCase):
    def run_observe(self,data,**kw):
        return m.observe(data,**(dict(mime="text/plain",status=200,representation="llms_txt",archive_boundary="unknown_origin_completeness")|kw))
    def test_html_soft404_not_text(self):
        r=self.run_observe(b"<!DOCTYPE html><html><title>not found</title></html>")
        self.assertEqual(r["observation"],"html_in_text_slot")
        self.assertFalse(r["usable_confirmed"])
    def test_empty_and_http_status(self):
        self.assertEqual(self.run_observe(b" ")["observation"],"empty")
        self.assertEqual(self.run_observe(b"# title",status=404)["observation"],"response_not_200")
    def test_structure_is_not_truth_or_complete(self):
        r=self.run_observe(b"# Example\n\n## Docs\n- [Guide](/guide)\n")
        self.assertEqual(r["structure"],dict(h1_count=1,h2_count=1,list_link_count=1))
        self.assertFalse(r["usable_confirmed"])
        self.assertFalse(r["loss_claimed"])
        self.assertNotIn("text",r)
    def test_unflagged_text_can_be_ambiguous(self):
        r=self.run_observe(b"Some generic prose.")
        self.assertEqual(r["structure"]["h1_count"],0)
        self.assertEqual(r["observation"],"text_structure_observed_archive_completeness_unresolved")
    def test_non_utf8_preserved_as_status_not_loss(self):
        self.assertEqual(self.run_observe(b"\xff")["observation"],"unsupported_encoding")
