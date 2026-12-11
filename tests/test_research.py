import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ngbse.collectors import CollectionResult, FieldObservation, LocalSnapshots
from ngbse.ledger import ConflictError, Ledger
from ngbse.research import abandon_interrupted, run
from ngbse.seeds import plan
from ngbse.ballm import context, intake


class ResearchLoopTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.ledger = Ledger.create(self.root / "run.sqlite")
        self.add("run", "run_started", question="What changed?", scope="Local snapshots only",
                 max_calls=5, mode="fixture")

    def add(self, eid, event_kind, **payload):
        return self.ledger.append(eid, event_kind, payload)

    def source(self, sid, value="A", at="2026-12-10T00:00:00Z", origin="series", kind="fixture", records=None):
        self.add(sid, "source_registered", publisher="P", reference="fixture:" + sid, origin=origin, kind=kind)
        path = self.root / (sid + ".json")
        path.write_text(json.dumps({"source_reference": "fixture:" + sid, "version_at": at,
                                    "records": {"r": {"f": value}} if records is None else records}), encoding="utf-8")
        return path

    def expectation(self, eid="exp", sources=None, field="f", versions=1):
        self.add(eid, "expectation_registered", type="temporal" if versions > 1 else "evidence",
                 source_ids=sources or ["s"], record="r", field=field,
                 min_versions=versions, purpose="Check recorded field")

    def execute(self, bindings, calls=5, **kwargs):
        return run(self.ledger, LocalSnapshots(bindings), allowed_sources=tuple(bindings),
                   max_new_calls=calls, **kwargs)

    def test_real_files_two_rounds_new_gap(self):
        a = self.source("a", "Unknown")
        b = self.source("b", "Known", at="2026-12-11T00:00:00Z")
        self.expectation(sources=["a", "b"], versions=2)
        result = self.execute({"a": a, "b": b})
        self.assertEqual(len(result["attempts"]), 2)
        self.assertEqual([x["status"] for x in result["checks"]], ["unmet", "met_in_records"])
        self.assertEqual(result["reason"], "no_eligible_candidates")
        self.assertIn("temporal_change", [g["type"] for g in result["current_gaps"]])
        self.assertNotIn("expected_temporal", [g["type"] for g in result["current_gaps"]])
        state = Ledger(self.ledger.path).read(result["head"])["state"]
        self.assertEqual(len(state["observations"]), 2)
        self.assertTrue(any(g["type"] == "temporal_change" for g in state["gaps"].values()))
        self.assertEqual(state["claims"], {})
        self.assertTrue(any(hashlib.sha256(a.read_bytes()).hexdigest() in o["locator"]
                            for o in state["observations"].values()))

    def test_no_result_falls_through_to_alternative(self):
        a = self.source("a", records={})
        b = self.source("b")
        self.expectation(sources=["a", "b"])
        result = self.execute({"a": a, "b": b})
        self.assertEqual([a["status"] for a in result["attempts"]], ["no_result", "observed"])
        self.assertEqual([c["status"] for c in result["checks"]], ["unmet", "met_in_records"])

    def test_missing_and_invalid_file_do_not_block_other_source(self):
        a = self.source("a")
        b = self.source("b")
        c = self.source("c")
        a.unlink()
        b.write_text("invalid json", encoding="utf-8")
        self.expectation(sources=["a", "b", "c"])
        result = self.execute({"a": a, "b": b, "c": c})
        self.assertEqual([x["status"] for x in result["attempts"]], ["unreachable", "error", "observed"])

    def test_explicit_scope_zero_calls(self):
        p = self.source("s")
        self.expectation()
        result = self.execute({"s": p}, calls=0)
        self.assertEqual(result["attempts"], [])
        self.assertEqual(result["reason"], "invocation_budget")
        self.assertEqual(len(result["current_gaps"]), 1)

    def test_unapproved_source_not_read(self):
        self.source("s")
        self.expectation()
        def fail(*args):
            self.fail("Should not call collector")
        result = run(self.ledger, fail, allowed_sources=[], max_new_calls=2)
        self.assertEqual(result["attempts"], [])
        self.assertEqual(result["reason"], "no_eligible_candidates")

    def test_invocation_budget_and_later_explicit_continuation(self):
        a = self.source("a")
        b = self.source("b", at="2026-12-11T00:00:00Z")
        self.expectation(sources=["a", "b"], versions=2)
        first = self.execute({"a": a, "b": b}, calls=1)
        self.assertEqual(first["reason"], "invocation_budget")
        second = self.execute({"a": a, "b": b}, calls=1)
        self.assertEqual([x["source_id"] for x in second["attempts"]], ["b"])
        self.assertEqual(second["checks"][0]["status"], "met_in_records")

    def test_global_budget_includes_legacy_attempts(self):
        p = self.source("s", records={"r": {"f": "X", "other": "Y"}})
        self.expectation()
        self.expectation("other", field="other")
        for i in range(4):
            self.add(f"a{i}", "attempt_started", source_id="s", query=f"legacy:{i}", seed_id=None)
            self.add(f"end{i}", "attempt_finished", attempt_id=f"a{i}", status="no_result")
        result = self.execute({"s": p})
        self.assertEqual(len(result["attempts"]), 1)
        self.assertEqual(result["remaining_run_calls"], 0)
        self.assertEqual(result["reason"], "run_budget")

    def test_no_automatic_repeat_after_empty_search(self):
        p = self.source("s", records={})
        self.expectation()
        first = self.execute({"s": p})
        second = self.execute({"s": p})
        self.assertEqual(len(first["attempts"]), 1)
        self.assertEqual(second["attempts"], [])
        self.assertEqual(second["reason"], "no_eligible_candidates")

    def test_source_reference_mismatch_rejected(self):
        p = self.source("s")
        self.expectation()
        doc = json.loads(p.read_text())
        doc["source_reference"] = "other"
        p.write_text(json.dumps(doc))
        result = self.execute({"s": p})
        self.assertEqual(result["attempts"][0]["status"], "rejected_scope")
        self.assertEqual(result["checks"][0]["status"], "unmet")
        self.assertEqual(self.ledger.read()["state"]["observations"], {})

    def test_malformed_duplicate_json_is_error(self):
        p = self.source("s")
        self.expectation()
        p.write_text('{"source_reference":"fixture:s","version_at":"2026-12-10T00:00:00Z","records":{"r":{"f":"A","f":"B"}}}')
        result = self.execute({"s": p})
        self.assertEqual(result["attempts"][0]["status"], "error")

    def test_unbound_source_is_not_configured(self):
        self.source("s")
        self.expectation()
        result = run(self.ledger, LocalSnapshots({}), allowed_sources=["s"], max_new_calls=1)
        self.assertEqual(result["attempts"][0]["status"], "not_configured")

    def test_wrong_callback_field_cannot_enter_ledger(self):
        self.source("s")
        self.expectation()
        def wrong(sid, src, record, field):
            return CollectionResult("observed", FieldObservation(sid, record, "other", "X",
                                                                 "2026-12-10T00:00:00Z", "fixture"))
        result = run(self.ledger, wrong, allowed_sources=["s"], max_new_calls=1)
        self.assertEqual(result["attempts"][0]["status"], "rejected_scope")
        self.assertEqual(self.ledger.read()["state"]["observations"], {})

    def test_error_redaction_and_next_source(self):
        a = self.source("a")
        b = self.source("b")
        self.expectation(sources=["a", "b"])
        local = LocalSnapshots({"a": a, "b": b})
        def collect(sid, *args):
            if sid == "a":
                raise RuntimeError("sensitive exception")
            return local(sid, *args)
        result = run(self.ledger, collect, allowed_sources=["a", "b"], max_new_calls=3)
        self.assertEqual([x["status"] for x in result["attempts"]], ["error", "observed"])
        self.assertNotIn("sensitive exception", str(self.ledger.read()))

    def test_pending_reserved_before_collection_and_explicit_recovery(self):
        p = self.source("s")
        self.expectation()
        def interrupt(*args):
            state = Ledger(self.ledger.path).read()["state"]
            attempt, = state["attempts"].values()
            self.assertEqual(attempt["status"], "pending")
            self.assertIn(attempt["candidate_id"], state["seed_candidates"])
            raise KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt):
            run(self.ledger, interrupt, allowed_sources=["s"], max_new_calls=1)
        state = self.ledger.read()["state"]
        loop_id, = state["research_loops"]
        with self.assertRaises(ValueError):
            self.execute({"s": p})
        with self.assertRaises(ValueError):
            abandon_interrupted(self.ledger, loop_id)
        abandoned = abandon_interrupted(self.ledger, loop_id, worker_stopped=True)
        self.assertEqual(abandoned["reason"], "interrupted")
        self.assertEqual(abandoned["attempts"][0]["status"], "error")
        self.assertEqual(self.execute({"s": p})["attempts"], [])

    def test_ballm_proposal_never_executes(self):
        p = self.source("s")
        item = {"gap_id": None, "basis": ["s"], "question": "What else?",
                "expected": "A record", "counter_observation": "Another record",
                "rationale": "Uncertainty", "source_id": "s"}
        intake(self.ledger, [item], producer="fixture-proposer", expected_head=context(self.ledger)["head"])
        self.assertEqual(self.execute({"s": p})["attempts"], [])

    def test_stale_reservation_rejected_before_collector(self):
        self.source("s")
        self.expectation()
        original = self.ledger.append
        def race(eid, kind, payload, expected_head=None):
            if kind == "planned_attempt_started":
                original("concurrent", "claim_recorded", {"statement": "new context", "type": "hypothesis"})
            return original(eid, kind, payload, expected_head)
        def fail(*args):
            self.fail("Collector must not execute a stale reservation")
        with patch.object(self.ledger, "append", side_effect=race):
            with self.assertRaises(ConflictError):
                run(self.ledger, fail, allowed_sources=["s"], max_new_calls=1)
        self.assertEqual(self.ledger.read()["state"]["attempts"], {})

    def test_forged_assessment_is_rejected(self):
        self.source("s")
        self.expectation()
        advisory = plan(self.ledger, allowed_sources=["s"], max_new_calls=1)
        cid, = [d["candidate_id"] for d in advisory["decisions"] if d["status"] == "selected"]
        self.add("loop", "research_loop_started", allowed_sources=["s"], call_limit=1)
        self.add("a", "planned_attempt_started", loop_id="loop", plan_id=advisory["plan_id"], candidate_id=cid)
        self.add("end", "attempt_finished", attempt_id="a", status="no_result")
        with self.assertRaises(ValueError):
            self.add("forged", "expectation_checked", attempt_id="a", expectation_id="exp",
                     observation_ids=[], status="met_in_records")

    def test_old_plan_cannot_bypass_loop_scope(self):
        self.source("s")
        self.expectation()
        advisory = plan(self.ledger, allowed_sources=["s"], max_new_calls=1)
        cid, = [d["candidate_id"] for d in advisory["decisions"] if d["status"] == "selected"]
        self.add("loop", "research_loop_started", allowed_sources=[], call_limit=1)
        with self.assertRaises(ValueError):
            self.add("a", "planned_attempt_started", loop_id="loop", plan_id=advisory["plan_id"], candidate_id=cid)

    def test_equal_utc_versions_do_not_meet_two_version_expectation(self):
        a = self.source("a")
        b = self.source("b", at="2026-12-10T01:00:00+01:00")
        self.expectation(sources=["a", "b"], versions=2)
        result = self.execute({"a": a, "b": b})
        self.assertEqual([x["status"] for x in result["checks"]], ["unmet", "unmet"])
        self.assertIn("expected_temporal", [g["type"] for g in result["current_gaps"]])
