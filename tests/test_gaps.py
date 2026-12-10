import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ngbse.gaps import detect, harvest
from ngbse.ledger import Ledger, ConflictError


class GapTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.ledger = Ledger.create(Path(self.temp.name) / "case.sqlite")
        self.add("run", "run_started", question="What can the record support?",
                 scope="Synthetic data", max_calls=20, mode="fixture")

    def add(self, eid, event_kind, **payload):
        return self.ledger.append(eid, event_kind, payload)

    def source(self, sid, origin="one", kind="fixture"):
        self.add(sid, "source_registered", publisher="P", reference="fixture:" + sid,
                 origin=origin, kind=kind)

    def attempt(self, n, sid, status="observed", value="A", record="r",
                field="status", at="2026-12-10T00:00:00Z", query="r"):
        aid, oid = f"a{n}", f"o{n}"
        self.add(aid, "attempt_started", source_id=sid, query=query, seed_id=None)
        if status in {"observed", "partial"}:
            self.add(oid, "observation_recorded", attempt_id=aid, record=record, field=field,
                     value=value, version_at=at, locator=record + "/" + field)
        if status != "pending":
            self.add(f"end{n}", "attempt_finished", attempt_id=aid, status=status)
        return oid

    def claim(self, cid="claim", kind="inference"):
        self.add(cid, "claim_recorded", statement="A proposition to investigate", type=kind)

    def link(self, n, oid, relation="supports", cid="claim"):
        self.add(f"link{n}", "claim_linked", claim_id=cid, observation_id=oid, relation=relation)

    def expectation(self, kind="evidence", min_versions=1, sources=None):
        self.add("exp", "expectation_registered", type=kind, source_ids=sources or ["s"],
                 record="r", field="status", min_versions=min_versions, purpose="Check the required field")

    def scan(self):
        return detect(self.ledger.read())

    def types(self):
        return [g.type for g in self.scan()]

    def test_clean_run_and_no_result_do_not_invent_gaps(self):
        self.source("s")
        self.attempt(1, "s", "no_result")
        self.assertEqual(self.scan(), [])
        self.attempt(2, "s")
        self.assertEqual(self.scan(), [])

    def test_operational_failure_distinct_from_absence(self):
        self.source("s")
        self.attempt(1, "s", "not_configured")
        g, = self.scan()
        self.assertEqual(g.type, "source_access")
        self.assertIn("not_configured", g.rationale)
        self.assertIn("does not establish absence", g.rationale)
        self.assertEqual(set(g.basis), {"s", "a1"})

    def test_later_success_does_not_erase_prior_failure(self):
        self.source("s")
        self.attempt(1, "s", "unreachable")
        first = harvest(self.ledger, persist=True)
        self.attempt(2, "s")
        second = harvest(self.ledger, persist=True)
        self.assertEqual(second["candidates"], [])
        self.assertEqual(second["prior_only_ids"], first["added_ids"])
        state = self.ledger.read()["state"]
        self.assertEqual(state["attempts"]["a1"]["status"], "unreachable")
        self.assertEqual(state["gaps"][first["added_ids"][0]]["status"], "open")

    def test_unrelated_query_does_not_hide_failure(self):
        self.source("s")
        self.attempt(1, "s", "blocked", query="one")
        self.attempt(2, "s", query="two")
        self.assertEqual(self.types(), ["source_access"])

    def test_pending_and_partial(self):
        self.source("s")
        self.attempt(1, "s", "pending", query="one")
        self.attempt(2, "s", "partial", query="two")
        self.assertEqual(self.types(), ["source_access", "source_access"])

    def test_expected_observability_missing_not_negative_fact(self):
        self.source("s")
        self.expectation("observability")
        self.attempt(1, "s", "no_result")
        g, = self.scan()
        self.assertEqual(g.type, "expected_observability")
        self.assertIn("exp", g.basis)
        self.assertIn("Only 0", g.rationale)
        self.attempt(2, "s", field="unrelated")
        self.assertEqual(self.types(), ["expected_observability"])
        self.attempt(3, "s")
        self.assertEqual(self.scan(), [])

    def test_method_expectation_is_explicit(self):
        self.source("s")
        self.expectation("method")
        self.assertEqual(self.types(), ["expected_method"])

    def test_expectation_version_count_deduplicates_utc_aliases(self):
        self.source("s")
        self.expectation("temporal", 2)
        self.attempt(1, "s")
        self.attempt(2, "s", at="2026-12-10T01:00:00+01:00")
        self.assertEqual(self.types(), ["expected_temporal"])
        self.attempt(3, "s", at="2026-12-11T00:00:00Z")
        self.assertEqual(self.scan(), [])

    def test_expectation_mixed_origins_rejected(self):
        self.source("s")
        self.source("other", "different")
        with self.assertRaises(ValueError):
            self.expectation("temporal", 2, ["s", "other"])

    def test_temporal_change_not_exact_event_time(self):
        self.source("archive")
        self.source("current")
        self.attempt(1, "archive", value="Unknown", at="2026-12-10T06:11:47Z")
        self.attempt(2, "current", value="Known", at="2026-12-10T19:06:23Z")
        g, = self.scan()
        self.assertEqual(g.type, "temporal_change")
        self.assertIn("not the exact real-world event time", g.rationale)
        self.assertEqual(set(g.basis), {"o1", "o2"})

    def test_equal_snapshots_do_not_prove_no_interim_change(self):
        self.source("s")
        self.attempt(1, "s")
        self.attempt(2, "s", at="2026-12-11T00:00:00Z")
        self.assertEqual(self.scan(), [])

    def test_unrelated_origins_not_compared(self):
        self.source("s")
        self.source("other", "different")
        self.attempt(1, "s")
        self.attempt(2, "other", value="B", at="2026-12-11T00:00:00Z")
        self.assertEqual(self.scan(), [])

    def test_unknown_origins_not_compared(self):
        self.source("s", None)
        self.attempt(1, "s")
        self.attempt(2, "s", value="B", at="2026-12-11T00:00:00Z")
        self.assertEqual(self.scan(), [])

    def test_same_time_conflict_not_temporal_change(self):
        self.source("s")
        self.attempt(1, "s")
        self.attempt(2, "s", value="B", at="2026-12-10T01:00:00+01:00")
        self.attempt(3, "s", value="C", at="2026-12-11T00:00:00Z")
        self.assertEqual(self.types(), ["version_conflict"])

    def test_deduplicated_observation_stable_id(self):
        self.source("s")
        self.attempt(1, "s")
        self.attempt(2, "s", value="B", at="2026-12-11T00:00:00Z")
        first = self.scan()[0]
        self.attempt(3, "s", value="B", at="2026-12-11T00:00:00Z")
        self.assertEqual(self.scan(), [first])

    def test_generated_cannot_supply_expected_field_or_change(self):
        self.source("s")
        self.source("model", kind="generated")
        self.expectation(sources=["s", "model"])
        self.attempt(1, "model", value="B")
        self.assertEqual(self.types(), ["expected_evidence"])
        self.attempt(2, "s", value="A", at="2026-12-11T00:00:00Z")
        self.assertEqual(self.scan(), [])

    def test_context_is_not_claim_support(self):
        self.source("s")
        self.attempt(1, "s")
        self.claim()
        self.link(1, "o1", "context")
        self.assertEqual(self.types(), ["claim_evidence"])

    def test_counterevidence_preserved_in_claim_conflict(self):
        self.source("s")
        self.source("t", "other")
        self.attempt(1, "s")
        self.attempt(2, "t")
        self.claim()
        self.link(1, "o1")
        self.link(2, "o2", "contradicts")
        g, = self.scan()
        self.assertEqual(g.type, "claim_conflict")
        self.assertEqual(set(g.basis), {"claim", "o1", "o2"})

    def test_shared_origin_not_independent_count(self):
        self.source("s")
        self.source("mirror")
        self.attempt(1, "s")
        self.attempt(2, "mirror")
        self.claim()
        self.link(1, "o1")
        self.link(2, "o2")
        self.assertEqual(self.types(), ["shared_origin"])

    def test_one_source_multiple_links_not_shared_origin_gap(self):
        self.source("s")
        self.attempt(1, "s")
        self.attempt(2, "s")
        self.claim()
        self.link(1, "o1")
        self.link(2, "o2")
        self.assertEqual(self.scan(), [])

    def test_unknown_provenance(self):
        self.source("s", None)
        self.attempt(1, "s")
        self.claim()
        self.link(1, "o1")
        self.assertEqual(self.types(), ["provenance_unknown"])

    def test_persist_idempotent_and_no_implicit_authority(self):
        self.source("s")
        self.expectation()
        first = harvest(self.ledger, persist=True)
        second = harvest(self.ledger, persist=True)
        self.assertEqual(first["candidates"], second["candidates"])
        self.assertEqual(len(first["added_ids"]), 1)
        self.assertEqual(second["added_ids"], [])
        state = self.ledger.read()["state"]
        self.assertEqual(len(state["gaps"]), 1)
        self.assertEqual(state["seeds"], {})
        self.assertEqual(state["attempts"], {})

    def test_candidate_cannot_be_closed_with_legacy_status(self):
        self.source("s")
        self.expectation()
        gid = harvest(self.ledger, persist=True)["added_ids"][0]
        self.attempt(1, "s")
        with self.assertRaises(ValueError):
            self.add("assessment", "gap_assessed", gap_id=gid, status="resolved_for_observed_versions",
                     reason="premature", observation_ids=["o1"])

    def test_stale_snapshot_rejected(self):
        self.source("s")
        self.expectation()
        real_append = self.ledger.append_many
        def race(entries, expected_head=None):
            real_append([("other", "claim_recorded", {"statement": "new", "type": "hypothesis"})])
            return real_append(entries, expected_head)
        with patch.object(self.ledger, "append_many", side_effect=race):
            with self.assertRaises(ConflictError):
                harvest(self.ledger, persist=True)
        self.assertEqual(self.ledger.read()["state"]["gaps"], {})

    def test_stopped_run_inspection_is_read_only(self):
        self.source("s")
        self.expectation()
        self.add("stop", "run_stopped", reason="done")
        head = self.ledger.read()["head"]
        self.assertEqual(len(harvest(self.ledger)["candidates"]), 1)
        self.assertEqual(self.ledger.read()["head"], head)
        with self.assertRaises(ValueError):
            harvest(self.ledger, persist=True)
