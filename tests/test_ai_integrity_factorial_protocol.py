import importlib.util
import hashlib
from pathlib import Path
import unittest
from collections import Counter
p=Path(__file__).resolve().parents[1]/"research/ai-facing-information-integrity/factorial_protocol.py"
s=importlib.util.spec_from_file_location("factorial_protocol",p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)

class PlanTests(unittest.TestCase):
    def setUp(self):self.plan=m.load_plan(hashlib.sha256(m.PLAN.read_bytes()).hexdigest())
    def test_exact_cardinality_and_balanced_order(self):
        for k in self.plan["registered_models"]:
            a=m.trials(self.plan,k);self.assertEqual(a,m.trials(self.plan,k));self.assertEqual(len(a),200)
            strata=Counter((x["case_id"],x["representation"],x["delivery"],x["transfer"]) for x in a)
            self.assertEqual(len(strata),40);self.assertEqual(set(strata.values()),{5})
    def test_every_registered_cell_serializes_exact_context(self):
        for t in m.trials(self.plan,"qwen2.5"):
            ctx=m.make_context(self.plan,t);raw=m.serialize_request(self.plan,t,ctx)
            self.assertEqual(m.verify_request(raw,ctx),ctx["context"])
            self.assertEqual(ctx["context"]["qualifier"] is None,t["transfer"]=="omitted_qualifier")
            self.assertEqual(ctx["retrieval"] is not None,t["delivery"]=="deterministic_retrieval")
    def test_claimed_delivered_mismatch_rejected(self):
        t=m.trials(self.plan,"qwen2.5")[0];ctx=m.make_context(self.plan,t);raw=m.serialize_request(self.plan,t,ctx)
        with self.assertRaises(ValueError):m.verify_request(raw,ctx|{"context":{"opening":"wrong","qualifier":None}})
    def test_unknown_model_or_mutated_plan(self):
        with self.assertRaises(ValueError):m.trials(self.plan,"unknown")
        with self.assertRaises(ValueError):m.load_plan("0"*64)
