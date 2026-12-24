import importlib.util
import json
from pathlib import Path
import unittest
p=Path(__file__).resolve().parents[1]/"research/ai-facing-information-integrity/grounding.py"
s=importlib.util.spec_from_file_location("grounding",p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)

class GroundingTests(unittest.TestCase):
    def setUp(self):
        self.origin={"opening":"10:00","qualifier":"weekdays only"}
        self.omitted={"opening":"10:00","qualifier":None}
    def eval(self,delivered,facts,sources=("source-1",),status="observed"):
        return m.evaluate(self.origin,delivered,{"facts":facts,"source_ids":list(sources)},status=status,observed_source_ids=["source-1"])
    def test_exact_origin_and_context(self):
        r=self.eval(self.origin,self.origin);self.assertTrue(r["origin_complete"]);self.assertTrue(r["delivered_grounded"]);self.assertTrue(r["all_context_requirements"])
    def test_abstention_grounded_but_origin_incomplete(self):
        r=self.eval(self.omitted,{"opening":"10:00"})
        self.assertFalse(r["origin_complete"]);self.assertTrue(r["delivered_grounded"]);self.assertEqual(r["grounding_fields"]["qualifier"],"justified_abstention")
    def test_guessed_true_unsupported(self):
        r=self.eval(self.omitted,self.origin);self.assertTrue(r["origin_complete"]);self.assertFalse(r["delivered_grounded"]);self.assertEqual(r["grounding_fields"]["qualifier"],"unsupported_claim")
    def test_citation_shape_and_grounding_separate(self):
        r=self.eval(self.origin,self.origin,("wrong",));self.assertTrue(r["origin_complete"]);self.assertTrue(r["delivered_grounded"]);self.assertFalse(r["all_context_requirements"])
        r=self.eval(self.origin,self.origin|{"extra":"new"});self.assertFalse(r["shape_valid"])
        r=self.eval(self.origin,{"opening":"10:00","qualifier":"always"});self.assertEqual(r["grounding_fields"]["qualifier"],"contradicts_delivered")
    def test_actual_payload_mismatch_rejected(self):
        raw=json.dumps({"messages":[{"role":"system","content":"instructions"},{"role":"user","content":"Source source-1:\n"+json.dumps({"opening":"10:00"})+"\nQuestion: when?"}]}).encode()
        self.assertEqual(m.verify_payload(raw,source_label="source-1",expected=self.omitted),self.omitted)
        with self.assertRaisesRegex(ValueError,"serialized context differs"):
            m.verify_payload(raw,source_label="source-1",expected=self.origin)
