import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ngbse.ballm import context, intake
from ngbse.gaps import detect
from ngbse.ledger import ConflictError, Ledger
from ngbse.seeds import plan


class SeedTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.ledger = Ledger.create(Path(temp.name) / "run.sqlite")
        self.add("run", "run_started", question="What information is missing?", scope="local fixtures",
                 max_calls=5, mode="fixture")

    def add(self, eid, event_kind, **payload):
        return self.ledger.append(eid, event_kind, payload)

    def source(self, sid, kind="fixture"):
        self.add(sid, "source_registered", publisher="P", reference="fixture:" + sid, origin="one", kind=kind)

    def expectation(self, eid, field="value", kind="evidence", sources=None):
        self.add(eid, "expectation_registered", type=kind, source_ids=sources or ["s"],
                 record="r", field=field, min_versions=1, purpose="Required for the question")

    def proposal(self, **overrides):
        return {"gap_id": None, "basis": ["s"], "question": "Could the two records use a different definition?",
                "expected": "The original definition", "counter_observation": "The definitions are identical",
                "rationale": "The interpretation may depend on the definition", "source_id": "s", **overrides}

    def intake(self, items, producer="fixture-proposer"):
        return intake(self.ledger, items, producer=producer, expected_head=context(self.ledger)["head"])

    def planned(self, **kwargs):
        return plan(self.ledger, **kwargs)

    def selected(self, result):
        return [result["candidates"][row["candidate_id"]] for row in result["decisions"]
                if row["status"] == "selected"]

    def statuses(self, result):
        return [row["status"] for row in result["decisions"]]

    def attempt(self, sid, status="no_result", query='["r","value"]', n=1):
        aid = f"a{n}"
        self.add(aid, "attempt_started", source_id=sid, query=query, seed_id=None)
        if status != "pending":
            self.add(f"end{n}", "attempt_finished", attempt_id=aid, status=status)

    def test_explicit_scope_and_budget_required(self):
        self.source("s")
        self.expectation("exp")
        self.assertEqual(self.statuses(self.planned()), ["source_not_allowed"])
        self.assertEqual(self.statuses(self.planned(allowed_sources=["s"])), ["budget_deferred"])
        result = self.planned(allowed_sources=["s"], max_new_calls=1)
        seed, = self.selected(result)
        self.assertEqual((seed["record"], seed["field"], seed["query"]), ("r", "value", '["r","value"]'))
        self.assertEqual(self.ledger.read()["state"]["attempts"], {})
        self.assertEqual(self.ledger.read()["state"]["seeds"], {})

    def test_no_ten_question_cutoff(self):
        self.source("s")
        for i in range(13):
            self.expectation(f"exp{i}", field=f"field{i}")
        result = self.planned(allowed_sources=["s"], max_new_calls=2)
        self.assertEqual(len(result["candidates"]), 13)
        self.assertEqual(self.statuses(result).count("selected"), 2)
        self.assertEqual(self.statuses(result).count("budget_deferred"), 11)
        self.assertEqual(len(self.ledger.read()["state"]["seed_candidates"]), 13)

    def test_priority_preference_over_rule_heuristic(self):
        self.source("s")
        self.expectation("evidence", field="evidence")
        self.expectation("coverage", field="coverage", kind="coverage")
        default = self.planned(allowed_sources=["s"], max_new_calls=1)
        self.assertEqual(self.selected(default)[0]["field"], "evidence")
        target = next(g.id for g in detect(self.ledger.read()) if g.type == "expected_coverage")
        result = self.planned(allowed_sources=["s"], max_new_calls=1, preferred_gaps=[target])
        self.assertEqual(self.selected(result)[0]["field"], "coverage")

    def test_one_source_per_topic_and_other_candidate_retained(self):
        self.source("s")
        self.source("t")
        self.expectation("exp", sources=["s", "t"])
        result = self.planned(allowed_sources=["s", "t"], max_new_calls=2)
        self.assertEqual(self.statuses(result), ["selected", "same_topic_deferred"])
        self.assertEqual(len(result["candidates"]), 2)

    def test_attempts_consume_budget_and_exact_retry_not_selected(self):
        self.source("s")
        self.source("t")
        self.expectation("exp", sources=["s", "t"])
        self.attempt("s")
        result = self.planned(allowed_sources=["s", "t"], max_new_calls=10)
        self.assertEqual(result["call_limit"], 4)
        self.assertIn("already_attempted", self.statuses(result))
        self.assertEqual(self.selected(result)[0]["source_id"], "t")

    def test_pending_attempt_blocks_source(self):
        self.source("s")
        self.expectation("exp")
        self.attempt("s", status="pending", query="different")
        result = self.planned(allowed_sources=["s"], max_new_calls=1)
        self.assertIn("pending_source", self.statuses(result))
        self.assertEqual(self.selected(result), [])

    def test_unanchored_claim_question_retained_without_source(self):
        self.add("c", "claim_recorded", statement="A hypothesis", type="hypothesis")
        result = self.planned(max_new_calls=1)
        self.assertEqual(self.statuses(result), ["no_source"])
        self.assertEqual(self.selected(result), [])

    def test_access_problem_is_review_question_not_retry(self):
        self.source("s")
        self.attempt("s", status="blocked")
        result = self.planned(allowed_sources=["s"], max_new_calls=1)
        self.assertEqual(self.statuses(result), ["needs_review"])
        self.assertEqual(self.selected(result), [])

    def test_generated_source_ineligible(self):
        self.source("s", kind="generated")
        self.expectation("exp")
        result = self.planned(allowed_sources=["s"], max_new_calls=1)
        self.assertEqual(self.statuses(result), ["source_kind_ineligible"])

    def test_identical_plan_is_idempotent(self):
        self.source("s")
        self.expectation("exp")
        first = self.planned(allowed_sources=["s"], max_new_calls=1)
        head = self.ledger.read()["head"]
        second = self.planned(allowed_sources=["s"], max_new_calls=1)
        self.assertEqual(first["plan_id"], second["plan_id"])
        self.assertEqual(self.ledger.read()["head"], head)

    def test_dismissed_gap_does_not_select(self):
        self.source("s")
        self.expectation("exp")
        self.planned(allowed_sources=["s"])
        gid = next(iter(self.ledger.read()["state"]["gaps"]))
        self.add("assessment", "gap_assessed", gap_id=gid, status="dismissed", reason="Out of scope", observation_ids=[])
        result = self.planned(allowed_sources=["s"], max_new_calls=1)
        self.assertEqual(self.statuses(result), ["gap_inactive"])

    def test_old_candidate_remains_after_expectation_met(self):
        self.source("s")
        self.expectation("exp")
        first = self.planned(allowed_sources=["s"], max_new_calls=1)
        self.add("a", "attempt_started", source_id="s", query="lookup", seed_id=None)
        self.add("o", "observation_recorded", attempt_id="a", record="r", field="value", value="X",
                 version_at="2026-12-10T00:00:00Z", locator="r/value")
        self.add("end", "attempt_finished", attempt_id="a", status="observed")
        second = self.planned(allowed_sources=["s"], max_new_calls=1)
        self.assertEqual(self.statuses(second), ["historical"])
        self.assertEqual(set(first["candidates"]), set(second["candidates"]))

    def test_ballm_novel_question_no_gap_required(self):
        self.source("s")
        result = self.intake([self.proposal()])
        self.assertEqual(result["received"], 1)
        self.assertEqual(len(result["accepted_ids"]), 1)
        p = self.planned(allowed_sources=["s"], max_new_calls=5)
        self.assertEqual(self.statuses(p), ["needs_review"])
        seed = next(iter(p["candidates"].values()))
        self.assertEqual(seed["origin"], "ballm")
        self.assertIsNone(seed["query"])
        self.assertEqual(self.ledger.read()["state"]["claims"], {})

    def test_ballm_retains_more_than_ten_valid_proposals(self):
        self.source("s")
        items = [self.proposal(question=f"Alternative question {i}?") for i in range(14)]
        result = self.intake(items)
        self.assertEqual(len(result["accepted_ids"]), 14)
        self.assertEqual(len(self.ledger.read()["state"]["seed_candidates"]), 14)

    def test_ballm_bad_items_accounted_without_raw_text(self):
        self.source("s")
        good = self.proposal()
        result = self.intake([good, good, {"secret": "do-not-export"},
                              self.proposal(basis=["nonexistent"]),
                              self.proposal(source_id="unknown"),
                              self.proposal(gap_id="unknown"),
                              self.proposal(expected="")])
        self.assertEqual(len(result["accepted_ids"]), 1)
        self.assertEqual([x["reason"] for x in result["rejected"]],
                         ["duplicate", "invalid_shape", "invalid_basis", "unknown_source", "unknown_gap", "invalid_text"])
        self.assertNotIn("do-not-export", str(self.ledger.read()))

    def test_ballm_can_have_unassigned_source(self):
        self.source("s")
        result = self.intake([self.proposal(source_id=None)])
        self.assertEqual(len(result["accepted_ids"]), 1)
        self.assertEqual(self.statuses(self.planned()), ["needs_review"])

    def test_stale_ballm_context_rejected(self):
        self.source("s")
        head = context(self.ledger)["head"]
        self.expectation("exp")
        with self.assertRaises(ConflictError):
            intake(self.ledger, [self.proposal()], producer="fixture", expected_head=head)
        self.assertEqual(self.ledger.read()["state"]["seed_candidates"], {})

    def test_ballm_cannot_be_forged_into_selected_plan(self):
        self.source("s")
        cid, = self.intake([self.proposal()])["accepted_ids"]
        with self.assertRaises(ValueError):
            self.add("forged", "seed_plan_recorded", allowed_sources=["s"], preferred_gaps=[], call_limit=1,
                     decisions=[{"candidate_id": cid, "status": "selected"}])

    def test_direct_plan_requires_all_candidates(self):
        self.source("s")
        self.expectation("exp")
        self.planned()
        with self.assertRaises(ValueError):
            self.add("forged", "seed_plan_recorded", allowed_sources=["s"], preferred_gaps=[], call_limit=1, decisions=[])

    def test_stale_plan_persistence_rejected(self):
        self.source("s")
        self.expectation("exp")
        original = self.ledger.append_many
        def race(entries, expected_head=None):
            original([("other", "claim_recorded", {"statement": "new", "type": "hypothesis"})])
            return original(entries, expected_head=expected_head)
        with patch.object(self.ledger, "append_many", side_effect=race):
            with self.assertRaises(ConflictError):
                self.planned(allowed_sources=["s"], max_new_calls=1)
        self.assertEqual(self.ledger.read()["state"]["seed_candidates"], {})

    def test_stopped_run_cannot_plan_or_intake(self):
        self.source("s")
        self.add("stop", "run_stopped", reason="done")
        with self.assertRaises(ValueError):
            self.planned()
        with self.assertRaises(ValueError):
            context(self.ledger)
