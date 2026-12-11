import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from ngbse.discovery import SearchResult
from ngbse.ledger import Ledger
from ngbse.orchestrator import Policy, execute, resume, report
from ngbse.model_exchange import submit
from ngbse.public_transport import Download

NEW = "https://data.example.org/latest.json"
OLD = "https://archive.example.net/old.json"
METHOD = "https://method.example.com/guide"
QUESTION = "river measurement"
FOLLOW = "Which sampling method could account for the difference?"
CONFIG = {"runtime": "external", "model": "fixture-model", "max_jobs": 1, "max_output_tokens": 1024}


def hit(url):
    return {"url": url, "title": "Public measurement sources"}


class HandoffTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.ledger = Ledger.create(Path(temp.name) / "run.sqlite")
        self.provider = Mock(side_effect=lambda q, limit: SearchResult("observed", [hit(NEW if q == QUESTION else METHOD)]))
        self.providers = {"index": self.provider}
        docs = {
            NEW: Download("observed", b'{"previousVersion":"https://archive.example.net/old.json","records":[{"code":"A","reading":9},{"code":"B","reading":3}]}', "application/json"),
            OLD: Download("observed", b'{"nextVersion":"https://data.example.org/latest.json","records":[{"code":"A","reading":3},{"code":"B","reading":3}]}', "application/json"),
            METHOD: Download("observed", b"Sampling method and record alignment documentation.", "text/plain")}
        self.transport = Mock(side_effect=lambda ep: docs[ep.reference])

    def start(self):
        return execute(self.ledger, QUESTION, scope="Public synthetic dataset",
                       providers=self.providers, open_discovery=True, structured_research=True,
                       productive_research=True, model_handoff=CONFIG,
                       policy=Policy(max_actions=5, max_rounds=2, hits_per_search=1),
                       open_transport=self.transport)

    def receipt(self, r, *, status="completed", question=FOLLOW, invalid=False):
        envelope = r["model_handoff"]["request"]
        request = envelope["request"]
        gid = request["gap_ids"][0]
        proposal = {"gap_id": gid, "basis": [gid], "source_id": None, "question": question,
                    "expected": "Documented comparison of sampling methods",
                    "counter_observation": "Same methods in both versions",
                    "rationale": "Assumption: the same field may use different measurement methods"}
        if invalid:
            proposal["basis"] = ["not-in-request"]
        return {"id": request["id"], "request_sha256": envelope["request_sha256"],
                "runtime": request["runtime"], "model": request["model"], "status": status,
                "output": json.dumps({"proposals": [proposal]}) if status == "completed" else None,
                "usage": None}

    def continue_run(self, **kwargs):
        return resume(Ledger(self.ledger.path), providers=self.providers,
                      open_transport=self.transport, **kwargs)

    def test_exact_checkpoint_and_model_selected_followup(self):
        r = self.start()
        self.assertEqual(r["model_handoff"]["status"], "awaiting_receipt")
        self.assertEqual(r["actions"], 3)
        self.assertEqual(self.provider.call_count, 1)
        self.assertEqual(r["model_handoff"]["request"]["request"]["schema_version"], 2)
        self.assertEqual(report(Ledger(self.ledger.path)), r)
        rec = submit(self.ledger, self.receipt(r))
        self.assertEqual(rec["status"], "completed")
        cid, = rec["accepted_ids"]
        self.assertEqual(report(self.ledger)["model_handoff"]["status"], "awaiting_selection")
        r = self.continue_run(selected_candidate=cid)
        self.assertEqual(r["status"], "finished")
        self.assertEqual(r["actions"], 5)
        self.assertEqual(self.provider.call_args_list[1].args[0], FOLLOW)
        self.assertEqual(self.transport.call_count, 3)
        self.assertEqual(list(r["rounds"].values())[1]["candidate_id"], cid)
        self.assertEqual(list(r["rounds"].values())[1]["approval"], "caller_approved")
        self.assertEqual(report(self.ledger), r)
        with self.assertRaises(ValueError):
            self.continue_run(selected_candidate=cid)

    def test_skip_model_continues_rules_without_model_proposal(self):
        r = self.start()
        r = self.continue_run(skip_model=True)
        self.assertEqual(r["productive_followups"][0]["outcome"], "new_capture")
        self.assertEqual(list(r["model_jobs"].values())[0]["status"], "cancelled")
        self.assertEqual(self.provider.call_count, 2)

    def test_invalid_receipt_leaves_rule_route(self):
        r = self.start()
        rec = submit(self.ledger, self.receipt(r, invalid=True))
        self.assertEqual(rec["status"], "invalid_output")
        self.assertEqual(rec["accepted_ids"], [])
        r = self.continue_run()
        self.assertEqual(r["productive_followups"][0]["outcome"], "new_capture")

    def test_model_error_leaves_rule_route(self):
        r = self.start()
        rec = submit(self.ledger, self.receipt(r, status="unsupported"))
        self.assertEqual(rec["status"], "unsupported")
        self.assertEqual(self.continue_run()["productive_followups"][0]["outcome"], "new_capture")

    def test_pending_or_unapproved_selection_cannot_search(self):
        r = self.start()
        with self.assertRaises(ValueError):
            self.continue_run()
        with self.assertRaises(ValueError):
            self.continue_run(selected_candidate="unknown")
        self.assertEqual(self.provider.call_count, 1)
        rec = submit(self.ledger, self.receipt(r))
        with self.assertRaises(ValueError):
            self.continue_run(selected_candidate="unknown")
        self.assertEqual(self.provider.call_count, 1)
        # Merely receiving a model output is not permission; default is rules.
        r = self.continue_run()
        self.assertEqual(r["productive_followups"][0]["outcome"], "new_capture")
        self.assertNotEqual(self.provider.call_args_list[1].args[0], FOLLOW)
        self.assertTrue(rec["accepted_ids"])

    def test_provider_change_rejected_before_cancel(self):
        r = self.start()
        with self.assertRaises(ValueError):
            resume(self.ledger, providers={"other": Mock()}, skip_model=True)
        self.assertEqual(report(self.ledger), r)

    def test_network_reservation_during_checkpoint_rejected(self):
        r = self.start()
        with self.assertRaises(ValueError):
            self.ledger.append("forged-search", "discovery_search_started",
                               {"provider":"index", "query":QUESTION, "basis":["run"],
                                "limit":1, "mode":"executed"})
        self.assertEqual(report(self.ledger), r)

    def test_receipt_must_match_exact_request(self):
        r = self.start()
        receipt = self.receipt(r)
        receipt["request_sha256"] = "0"*64
        with self.assertRaises(ValueError):
            submit(self.ledger, receipt)
        self.assertEqual(report(self.ledger), r)
