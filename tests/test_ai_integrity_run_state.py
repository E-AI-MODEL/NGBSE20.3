import importlib.util
import json
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
P=ROOT/"research/ai-facing-information-integrity"
spec=importlib.util.spec_from_file_location("run_state",P/"run_state.py")
mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)

class RunStateTests(unittest.TestCase):
    def setUp(self):
        self.state=json.loads((P/"state.json").read_text())
        self.state["active_run"]=None
        self.counters=dict(new_domains=0,new_representations=0,confirmed_findings=0,new_candidates=0)
        self.active=mod.acquire(self.state,lease_id="test",parent_commit="a"*40,started_at="2026-01-01T10:00:00Z")
    def test_acquire_is_pure_and_blocks_second_writer(self):
        self.assertIsNone(self.state["active_run"])
        with self.assertRaises(RuntimeError):
            mod.acquire(self.active,lease_id="other",parent_commit="b"*40,started_at="2026-01-01T10:01:00Z")
    def test_finish_blocked_run_retains_zero_counts_and_increments(self):
        state,rc=mod.finish(self.active,lease_id="test",ended_at="2026-01-01T10:01:00Z",counters=self.counters,validation="blocked")
        self.assertEqual(state["run_number"],self.state["run_number"]+1)
        self.assertIsNone(state["active_run"])
        self.assertEqual(rc["validation"],"blocked")
    def test_wrong_lease_gate_and_promotion_rejected(self):
        for counters,key in [(self.counters,"wrong"),({**self.counters,"new_domains":1},"test"),({**self.counters,"confirmed_findings":1},"test")]:
            with self.assertRaises((RuntimeError,ValueError)):
                mod.finish(self.active,lease_id=key,ended_at="2026-01-01T10:01:00Z",counters=counters,validation="blocked")
    def test_run_budget_enforced(self):
        self.active["gate"]["broad_collection"]=True
        with self.assertRaises(ValueError):
            mod.finish(self.active,lease_id="test",ended_at="2026-01-01T10:01:00Z",counters={**self.counters,"new_domains":501},validation="pass")
