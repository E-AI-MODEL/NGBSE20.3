"""Regression: reviewed text support is not missing evidence or verified truth."""
import tempfile
import unittest
from pathlib import Path

from ngbse import semantic
from ngbse.documents import retrieve_local, find_passages
from ngbse.gaps import detect, harvest
from ngbse.ledger import Ledger
from ngbse.seeds import plan


class ClaimDocumentGapTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.ledger = Ledger.create(self.root / "run.sqlite")
        self.add("run", "run_started", question="Compare recorded support", scope="Synthetic only",
                 max_calls=20, mode="fixture")
        self.add("claim", "claim_recorded", statement="A measured difference exists", type="hypothesis")

    def add(self, eid, event_kind, **payload):
        self.ledger.append(eid, event_kind, payload)

    def source(self, sid, origin, kind="fixture"):
        self.add(sid, "source_registered", publisher="Synthetic publisher", reference="fixture:" + sid,
                 origin=origin, kind=kind)

    def document(self, sid="doc", relation="supports", origin="origin-a", status="accepted", kind="fixture"):
        self.source(sid, origin, kind)
        path = self.root / (sid + ".txt")
        path.write_text("Synthetic measured difference. No real-world evidence.", encoding="utf-8")
        result = retrieve_local(self.ledger, sid, path, format="text", basis=["run"], allowed_sources=[sid])
        pids = [h["id"] for h in find_passages(self.ledger, result["document_id"],
                                               "measured difference", persist=True)["hits"]]
        self.assertTrue(pids)
        aid = self.assessment(pids, relation, status)
        return aid, pids

    def assessment(self, pids, relation, status):
        ctx = semantic.context(self.ledger, "claim", pids)
        aid = semantic.propose(self.ledger, claim_id="claim", passage_ids=pids, relation=relation,
                               rationale="Synthetic relationship", limitations="Fixture only", producer="test",
                               expected_head=ctx["head"])
        if status is not None:
            semantic.review(self.ledger, aid, status=status, reason="Synthetic review")
        return aid

    def field(self, relation="supports", origin="origin-b"):
        self.source("field", origin)
        self.add("attempt", "attempt_started", source_id="field", query="value", seed_id=None)
        self.add("observation", "observation_recorded", attempt_id="attempt", record="r", field="value",
                 value="A", version_at="2026-12-10T00:00:00Z", locator="r/value")
        self.add("finish", "attempt_finished", attempt_id="attempt", status="observed")
        self.add("link", "claim_linked", claim_id="claim", observation_id="observation", relation=relation)

    def scan(self):
        return {g.type: g for g in detect(self.ledger.read())}

    def test_accepted_support_is_recorded_but_not_promoted(self):
        aid, pids = self.document(kind="unverified")
        gaps = self.scan()
        self.assertNotIn("claim_evidence", gaps)
        gap = gaps["document_support_unverified"]
        self.assertEqual(set(gap.basis), {"claim", aid, *pids})
        self.assertEqual(gap.candidate_sources, ("doc",))
        state = self.ledger.read()["state"]
        self.assertEqual(state["observations"], {})
        self.assertEqual(state["links"], [])
        result = plan(self.ledger, allowed_sources=["doc"], max_new_calls=1)
        self.assertNotIn("selected", [d["status"] for d in result["decisions"]])

    def test_latest_review_changes_current_signal_not_history(self):
        first = harvest(self.ledger, persist=True)["added_ids"][0]
        aid, _ = self.document(status=None)
        self.assertEqual(self.scan()["claim_evidence"].id, first)
        for status in ("rejected", "deferred"):
            semantic.review(self.ledger, aid, status=status, reason="Not accepted")
            self.assertEqual(self.scan()["claim_evidence"].id, first)
        semantic.review(self.ledger, aid, status="accepted", reason="Retain judgment")
        after = harvest(self.ledger, persist=True)
        self.assertIn(first, after["prior_only_ids"])
        self.assertEqual(self.ledger.read()["state"]["gaps"][first]["status"], "open")
        semantic.review(self.ledger, aid, status="rejected", reason="Reconsidered")
        self.assertEqual(self.scan()["claim_evidence"].id, first)
        self.assertNotIn("document_support_unverified", self.scan())

    def test_context_and_insufficiency_do_not_count_as_support(self):
        _, pids = self.document(relation="context")
        self.assessment(pids, "insufficient", "accepted")
        gaps = self.scan()
        self.assertIn("claim_evidence", gaps)
        self.assertIn("document_review_insufficient", gaps)
        self.assertNotIn("document_support_unverified", gaps)

    def test_document_counter_alone_does_not_count_as_support(self):
        aid, pids = self.document(relation="contradicts")
        gap = self.scan()["claim_evidence"]
        self.assertEqual(set(gap.basis), {"claim", aid, *pids})
        self.assertNotIn("document_support_unverified", self.scan())

    def test_document_conflict_and_insufficiency_remain_visible(self):
        _, pids = self.document()
        self.assessment(pids, "contradicts", "accepted")
        self.assessment(pids, "insufficient", "accepted")
        self.assertEqual(set(self.scan()), {"document_support_unverified", "document_review_conflict",
                                            "document_review_insufficient"})

    def test_field_support_and_document_counter_conflict(self):
        self.field()
        aid, pids = self.document(relation="contradicts")
        gaps = self.scan()
        self.assertEqual(set(gaps), {"claim_conflict"})
        self.assertEqual(set(gaps["claim_conflict"].basis), {"claim", "observation", aid, *pids})
        self.assertEqual(set(gaps["claim_conflict"].candidate_sources), {"field", "doc"})

    def test_field_counter_and_document_support_conflict(self):
        self.field(relation="contradicts")
        aid, pids = self.document()
        gaps = self.scan()
        self.assertEqual(set(gaps), {"claim_conflict", "document_support_unverified"})
        self.assertEqual(set(gaps["claim_conflict"].basis), {"claim", "observation", aid, *pids})

    def test_same_lineage_across_tracks_not_independent(self):
        self.field(origin="origin-a")
        aid, pids = self.document()
        gaps = self.scan()
        self.assertEqual(set(gaps), {"shared_origin"})
        self.assertEqual(set(gaps["shared_origin"].basis), {"claim", "observation", aid, *pids})

    def test_unknown_document_provenance_remains_visible(self):
        aid, pids = self.document(origin=None)
        gaps = self.scan()
        self.assertEqual(set(gaps), {"document_support_unverified", "provenance_unknown"})
        self.assertEqual(set(gaps["provenance_unknown"].basis), {"claim", aid, *pids})

    def test_repeated_harvest_replays_and_does_not_duplicate(self):
        self.document()
        first = harvest(self.ledger, persist=True)
        second = harvest(self.ledger, persist=True)
        self.assertEqual(first["candidates"], second["candidates"])
        self.assertEqual(second["added_ids"], [])
        self.assertEqual(self.ledger.read(), Ledger(self.ledger.path).read())


if __name__ == "__main__":
    unittest.main()
