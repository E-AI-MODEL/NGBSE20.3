import json
from pathlib import Path
import sys
import tempfile
import unittest
P=Path(__file__).resolve().parents[1]/"research/ai-facing-information-integrity"
sys.path.insert(0,str(P))
try:import factorial_runner as r
finally:sys.path.remove(str(P))

class RunnerTests(unittest.TestCase):
    def test_fixture_transport_never_counts_as_model_response(self):
        plan=r.load_plan(r.PLAN_SHA);t=r.trials(plan,"qwen2.5")[0];ctx=r.make_context(plan,t)
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)/"trial"
            def fake(raw):
                self.assertEqual(r.verify_request(raw,ctx),ctx["context"])
                return json.dumps({"choices":[{"message":{"content":json.dumps({"facts":ctx["context"],"source_ids":[ctx["source_label"]]})},"finish_reason":"stop"}]}).encode()
            out=r.one_trial(plan,t,folder,"unused",transport=fake)
            self.assertTrue(out["fixture_transport"]);self.assertFalse(out["model_response_observed"])
            self.assertTrue(out["score"]["delivered_grounded"])
            with self.assertRaises(FileExistsError):r.one_trial(plan,t,folder,"unused",transport=fake)
    def test_failure_retained(self):
        plan=r.load_plan(r.PLAN_SHA);t=r.trials(plan,"qwen2.5")[0]
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)/"failed"
            def fake(raw):raise OSError("fixture failure")
            out=r.one_trial(plan,t,folder,"unused",transport=fake)
            self.assertFalse(out["model_response_observed"]);self.assertTrue((folder/"receipt.json").exists())
            self.assertIn("output",out["unreported_stages"])
