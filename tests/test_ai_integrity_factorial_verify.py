import json
from pathlib import Path
import sys,tempfile,unittest
P=Path(__file__).resolve().parents[1]/"research/ai-facing-information-integrity"
sys.path.insert(0,str(P))
try:import factorial_runner as r; import verify_factorial as v
finally:sys.path.remove(str(P))

class FactorialReadbackTests(unittest.TestCase):
    def test_exact_replay_and_refuse_fixture_as_actual(self):
        plan=r.load_plan(r.PLAN_SHA); t=r.trials(plan,"qwen2.5")[0]; ctx=r.make_context(plan,t)
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)/"trial"
            raw=json.dumps({"choices":[{"message":{"content":json.dumps({"facts":ctx["context"],"source_ids":[ctx["source_label"]]})},"finish_reason":"stop"}]}).encode()
            receipt=r.one_trial(plan,t,folder,"unused",transport=lambda _:raw)
            read=lambda name:(folder/name).read_bytes()
            self.assertEqual(v.verify_trial(plan,t,receipt,read,allow_fixture=True)["events"],receipt["events"])
            with self.assertRaisesRegex(ValueError,"fixture transport"):v.verify_trial(plan,t,receipt,read)
            receipt["score"]["origin_complete"]=not receipt["score"]["origin_complete"]
            with self.assertRaisesRegex(ValueError,"score"):v.verify_trial(plan,t,receipt,read,allow_fixture=True)
    def test_tampered_request(self):
        plan=r.load_plan(r.PLAN_SHA);t=r.trials(plan,"qwen2.5")[0]
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)/"trial"
            def fail(_):raise OSError("fixture failure")
            receipt=r.one_trial(plan,t,folder,"unused",transport=fail)
            read=lambda name:(folder/name).read_bytes()
            self.assertFalse(v.verify_trial(plan,t,receipt,read,allow_fixture=True)["actual_response"])
            (folder/"request.json").write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError,"request bytes"):v.verify_trial(plan,t,receipt,read,allow_fixture=True)
    def test_amendment_registers_new_families_only(self):
        old=r.load_plan(r.PLAN_SHA);new=r.load_plan(r.AMENDMENT_SHA)
        self.assertEqual(set(new["registered_models"]),{"granite","tinyllama","lfm2"})
        self.assertEqual(set(old["registered_models"]),{"qwen2.5","smollm2"})
        self.assertEqual({k:v for k,v in old.items() if k!="registered_models"},{k:v for k,v in new.items() if k!="registered_models"})
        for key in new["registered_models"]:
            all_trials=r.trials(new,key)
            self.assertEqual(len(all_trials),200)
            self.assertEqual(len({t["trial_id"] for t in all_trials}),200)
        with self.assertRaises(ValueError):r.trials(new,"qwen2.5")
