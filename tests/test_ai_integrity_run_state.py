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
        self.counters=dict(new_domains=0,new_representations=0,confirmed_findings=0,new_candidates=0,new_targeted_domains=0,new_broad_representations=0,new_targeted_representations=0,overlap_domains=0)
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

    def test_representation_gate_even_without_new_domains(self):
        for k in ("new_representations","new_targeted_domains","new_broad_representations"):
            with self.assertRaises(ValueError):
                mod.finish(self.active,lease_id="test",ended_at="2026-01-01T10:01:00Z",counters={**self.counters,k:1},validation="blocked")
    def test_sample_membership_counts_and_union_budget(self):
        self.active["gate"]["broad_collection"]=True
        state,rc=mod.finish(self.active,lease_id="test",ended_at="2026-01-01T10:01:00Z",counters={**self.counters,"new_domains":300,"new_targeted_domains":250,"overlap_domains":50,"new_representations":3,"new_broad_representations":2,"new_targeted_representations":1},validation="pass")
        self.assertEqual(state["broad"]["new_unique_domains_processed"],self.state["broad"]["new_unique_domains_processed"]+300)
        self.assertEqual(state["targeted"]["new_domains_processed"],self.state["targeted"]["new_domains_processed"]+250)
        self.assertEqual(state["targeted"]["new_usable_representations"],self.state["targeted"]["new_usable_representations"]+1)
        for changes in ({"new_domains":300,"new_targeted_domains":201},{"new_domains":1,"overlap_domains":2},{"new_representations":1}):
            with self.assertRaises(ValueError):
                mod.finish(self.active,lease_id="test",ended_at="2026-01-01T10:01:00Z",counters={**self.counters,**changes},validation="pass")
    def test_retrospective_separate_counter_and_budget(self):
        r=dict(batch_number=1,units_assessed=500,matched_any=78,matched_both=78,native_observations=156,
               selection_sha256="b"*64,bundle_sha256="c"*64,source_revision="d"*40,verified_source_rows=156,proof_ref="verified readback receipt")
        self.active["gate"]["retrospective_metadata"]=True
        self.active.pop("retrospective_metadata",None)
        state,rc=mod.finish(self.active,lease_id="test",ended_at="2026-01-01T10:01:00Z",counters=self.counters,validation="pass",retrospective=r)
        self.assertEqual(state["retrospective_metadata"]["units_assessed"],500)
        self.assertEqual(state["broad"]["new_unique_domains_processed"],self.state["broad"]["new_unique_domains_processed"])
        for bad in (r|{"units_assessed":501},r|{"verified_source_rows":155},r|{"batch_number":2}):
            with self.assertRaises(ValueError):
                mod.finish(self.active,lease_id="test",ended_at="2026-01-01T10:01:00Z",counters=self.counters,validation="pass",retrospective=bad)
        self.active["gate"]["broad_collection"]=True
        with self.assertRaises(ValueError):
            mod.finish(self.active,lease_id="test",ended_at="2026-01-01T10:01:00Z",counters=self.counters|{"new_domains":1},validation="pass",retrospective=r)
        self.active["gate"]["retrospective_metadata"]=False
        with self.assertRaises(ValueError):
            mod.finish(self.active,lease_id="test",ended_at="2026-01-01T10:01:00Z",counters=self.counters,validation="pass",retrospective=r)

    def test_targeted_pilot_is_independent_but_requires_verified_receipt(self):
        self.active["gate"]["broad_collection"]=False
        self.active["gate"]["targeted_content_admitted_units"]=["pilot.example"]
        self.active.pop("targeted_content_receipts",None)
        receipt=dict(unit="pilot.example",representations=2,selection_sha256="a"*64,bundle_sha256="b"*64,publisher_revision="c"*40,proof_ref="verified",verified_projections=8)
        count=self.counters|{"new_targeted_domains":1,"new_targeted_representations":2,"new_representations":2}
        with self.assertRaises(ValueError):
            mod.finish(self.active,lease_id="test",ended_at="2026-01-01T10:01:00Z",counters=count,validation="pass")
        state,rc=mod.finish(self.active,lease_id="test",ended_at="2026-01-01T10:01:00Z",counters=count,validation="pass",targeted_content=receipt)
        self.assertEqual(state["broad"]["new_unique_domains_processed"],self.state["broad"]["new_unique_domains_processed"])
        self.assertEqual(rc["targeted_content"],receipt)
        for bad in (receipt|{"unit":"other.example"},receipt|{"representations":3},receipt|{"bundle_sha256":"x"}):
            with self.assertRaises(ValueError):
                mod.finish(self.active,lease_id="test",ended_at="2026-01-01T10:01:00Z",counters=count,validation="pass",targeted_content=bad)
        second=mod.acquire(state,lease_id="repeat",parent_commit="d"*40,started_at="2026-01-01T11:00:00Z")
        with self.assertRaises(ValueError):
            mod.finish(second,lease_id="repeat",ended_at="2026-01-01T11:01:00Z",counters=count,validation="pass",targeted_content=receipt)
