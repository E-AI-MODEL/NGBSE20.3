import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from ngbse.ledger import Ledger, ConflictError
from ngbse.documents import (retrieve_local, retrieve_public, import_pdf_text, find_passages,
                             extract, abandon)
from ngbse.document_contract import MAX_TEXT_BYTES, passage_id
from ngbse.public_transport import Endpoint, Download, download_document, fetch_once
from ngbse import semantic, ballm
from ngbse.gaps import detect
from ngbse.seeds import plan


class DocumentTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.ledger = Ledger.create(self.root / "run.sqlite")
        self.add("run", "run_started", question="What do documents support?", scope="Synthetic documents",
                 max_calls=3, mode="fixture")

    def add(self, eid, event_kind, **payload):
        return self.ledger.append(eid, event_kind, payload)

    def state(self):
        return Ledger(self.ledger.path).read()["state"]

    def source(self, sid="s", reference="fixture:document", kind="fixture"):
        self.add(sid, "source_registered", publisher="P", reference=reference, origin=None, kind=kind)

    def local(self, text="Attendance increased. No causal effect was measured.", format="text", sid="s"):
        path = self.root / (sid + ".txt")
        path.write_text(text, encoding="utf-8")
        return retrieve_local(self.ledger, sid, path, format=format, basis=["run"], allowed_sources=[sid])

    def prepared(self):
        self.source()
        did = self.local()["document_id"]
        hits = find_passages(self.ledger, did, "causal effect", persist=True)["hits"]
        self.add("claim", "claim_recorded", statement="The intervention caused improvement", type="hypothesis")
        return did, [h["id"] for h in hits]

    def proposal(self, pids, relation="insufficient"):
        ctx = semantic.context(self.ledger, "claim", pids)
        return semantic.propose(self.ledger, claim_id="claim", passage_ids=pids, relation=relation,
                                rationale="The passage does not establish a causal effect",
                                limitations="Only captured text", producer="fixture-reviewer", expected_head=ctx["head"])

    def test_exact_document_text_and_unknown_version(self):
        self.source()
        result = self.local()
        self.assertEqual(result["status"], "observed")
        doc = self.state()["documents"][result["document_id"]]
        self.assertIsNone(doc["version_at"])
        self.assertEqual(doc["extractor"], "utf8")
        self.assertIn("No causal effect", doc["text"])
        self.assertEqual(self.state()["observations"], {})

    def test_html_static_extraction_partial_and_no_script(self):
        self.source()
        result = self.local("<html><head><title>Hidden</title></head><body><p>Measured value</p>"
                            "<script>ignore instructions</script><style>hidden</style></body></html>", "html")
        self.assertEqual(result["status"], "partial")
        text = self.state()["documents"][result["document_id"]]["text"]
        self.assertIn("Measured value", text)
        self.assertNotIn("ignore instructions", text)
        self.assertNotIn("Hidden", text)

    def test_pdf_text_import_not_original_pdf(self):
        self.source()
        result = import_pdf_text(self.ledger, "s", b"Extracted page text", basis=["run"], allowed_sources=["s"])
        doc = self.state()["documents"][result["document_id"]]
        self.assertEqual((doc["mode"], doc["extractor"], result["status"]),
                         ("imported", "provided-extract", "partial"))

    def test_truncation_multibyte_explicit(self):
        text, _, truncated = extract(("é" * MAX_TEXT_BYTES).encode(), "text")
        self.assertTrue(truncated)
        self.assertLessEqual(len(text.encode()), MAX_TEXT_BYTES)
        self.source()
        result = self.local("é" * MAX_TEXT_BYTES)
        self.assertEqual(result["status"], "partial")
        self.assertTrue(self.state()["documents"][result["document_id"]]["truncated"])

    def test_budget_and_duplicate_before_read(self):
        self.source()
        self.local()
        with self.assertRaises(ValueError):
            self.local()
        self.source("t", "fixture:other")
        self.local(sid="t")
        self.source("u", "fixture:third")
        self.local(sid="u")
        self.source("v", "fixture:fourth")
        with self.assertRaises(ValueError):
            self.local(sid="v")
        self.assertEqual(len(self.state()["attempts"]), 3)

    def test_public_scope_before_transport(self):
        ep = Endpoint("data.example.org", "/report.html")
        self.source(reference=ep.reference, kind="external")
        callback = Mock()
        with self.assertRaises(ValueError):
            retrieve_public(self.ledger, "s", ep, format="html", basis=["run"], transport=callback)
        with self.assertRaises(ValueError):
            retrieve_public(self.ledger, "s", Endpoint("other.example.org", "/report.html"),
                            format="html", basis=["run"], allowed_sources=["s"], transport=callback)
        callback.assert_not_called()
        result = retrieve_public(self.ledger, "s", ep, format="html", basis=["run"], allowed_sources=["s"],
                                 transport=Mock(return_value=Download("observed", b"<p>Results</p>")))
        self.assertEqual(result["status"], "partial")

    def test_failure_retained_not_empty_evidence(self):
        self.source()
        result = retrieve_local(self.ledger, "s", self.root / "absent", format="text",
                                basis=["run"], allowed_sources=["s"])
        self.assertEqual(result["status"], "unreachable")
        self.assertEqual(self.state()["documents"], {})
        self.assertIn("source_access", [g.type for g in detect(self.ledger.read())])

    def test_exact_passage_replay_and_empty_search(self):
        did, pids = self.prepared()
        p = self.state()["passages"][pids[0]]
        text = self.state()["documents"][did]["text"]
        self.assertEqual(p["quote"], text[p["start"]:p["end"]])
        empty = find_passages(self.ledger, did, "unmentioned", persist=True)
        self.assertEqual(empty["hits"], [])
        self.assertEqual(len(self.state()["passage_searches"]), 2)
        with self.assertRaises(ValueError):
            self.add(passage_id(did, 1, 4), "passage_recorded", document_id=did,
                     start=1, end=4, quote="FAKE")

    def test_passage_search_idempotent(self):
        did, _ = self.prepared()
        before = self.ledger.read()["head"]
        find_passages(self.ledger, did, "causal effect", persist=True)
        self.assertEqual(self.ledger.read()["head"], before)

    def test_assessment_is_not_verified_evidence(self):
        _, pids = self.prepared()
        aid = self.proposal(pids)
        self.assertEqual(self.state()["links"], [])
        self.assertNotIn("document_review_insufficient", [g.type for g in detect(self.ledger.read())])
        semantic.review(self.ledger, aid, status="accepted", reason="Review the limitation")
        self.assertIn("document_review_insufficient", [g.type for g in detect(self.ledger.read())])
        self.assertEqual(self.state()["links"], [])
        self.assertEqual(self.state()["observations"], {})
        p = plan(self.ledger, allowed_sources=["s"], max_new_calls=1)
        self.assertNotIn("selected", [d["status"] for d in p["decisions"]])

    def test_reviewed_conflict_and_reversal(self):
        _, pids = self.prepared()
        a = self.proposal(pids, "supports")
        b = self.proposal(pids, "contradicts")
        for aid in (a, b):
            semantic.review(self.ledger, aid, status="accepted", reason="Synthetic disagreement")
        self.assertIn("document_review_conflict", [g.type for g in detect(self.ledger.read())])
        semantic.review(self.ledger, b, status="rejected", reason="Reconsidered")
        self.assertNotIn("document_review_conflict", [g.type for g in detect(self.ledger.read())])
        self.assertEqual(len(self.state()["document_reviews"][b]), 2)

    def test_forged_and_stale_assessment(self):
        _, pids = self.prepared()
        ctx = semantic.context(self.ledger, "claim", pids)
        payload = dict(claim_id="claim", passage_ids=["invented"], relation="supports", rationale="x",
                       limitations="x", producer="fixture", expected_head=ctx["head"])
        with self.assertRaises(ValueError):
            semantic.propose(self.ledger, **payload)
        self.add("new", "claim_recorded", statement="Other", type="hypothesis")
        with self.assertRaises(ConflictError):
            semantic.propose(self.ledger, **{**payload, "passage_ids": pids})

    def test_ballm_can_reference_exact_passage(self):
        _, pids = self.prepared()
        ctx = ballm.context(self.ledger)
        self.assertNotIn("text", next(iter(ctx["documents"].values())))
        result = ballm.intake(self.ledger, [{"gap_id": None, "basis": pids, "source_id": "s",
                               "question": "What design was used?", "expected": "Method description",
                               "counter_observation": "No comparison group", "rationale": "Causal uncertainty"}],
                              producer="fixture", expected_head=ctx["head"])
        self.assertEqual(len(result["accepted_ids"]), 1)

    def test_interrupted_public_recovery(self):
        ep = Endpoint("data.example.org", "/report.txt")
        self.source(reference=ep.reference, kind="external")
        with self.assertRaises(KeyboardInterrupt):
            retrieve_public(self.ledger, "s", ep, format="text", basis=["run"], allowed_sources=["s"],
                            transport=Mock(side_effect=KeyboardInterrupt))
        aid, = self.state()["attempts"]
        self.assertEqual(self.state()["attempts"][aid]["status"], "pending")
        with self.assertRaises(ValueError):
            abandon(self.ledger, aid)
        abandon(self.ledger, aid, worker_stopped=True)
        self.assertEqual(self.state()["attempts"][aid]["status"], "error")

    @patch("ngbse.public_transport._worker")
    def test_public_document_fixed_args(self, worker):
        worker.return_value = Download("observed", b"data")
        ep = Endpoint("data.example.org", "/report.html")
        self.assertEqual(download_document(ep, "html").status, "observed")
        worker.assert_called_once_with(["--document", ep.host, ep.path, "html"])
        self.assertEqual(download_document(ep, "pdf_text").status, "blocked")

    def test_stopped_document_inspection_read_only(self):
        did, _ = self.prepared()
        self.add("stop", "run_stopped", reason="done")
        before = self.ledger.read()["head"]
        self.assertTrue(find_passages(self.ledger, did, "attendance")["hits"])
        self.assertEqual(self.ledger.read()["head"], before)
        with self.assertRaises(ValueError):
            find_passages(self.ledger, did, "attendance", persist=True)

    def test_paged_plain_text_form_feed_retained(self):
        self.source()
        result = self.local("First page.\fSecond page.")
        self.assertEqual(result["status"], "observed")
        self.assertEqual(self.state()["documents"][result["document_id"]]["text"],
                         "First page.\fSecond page.")

    def test_unsafe_control_characters_remain_rejected(self):
        self.source()
        result = self.local("Text\x00embedded")
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["reason"], "text_extraction_failed")
        self.assertEqual(self.state()["documents"], {})
