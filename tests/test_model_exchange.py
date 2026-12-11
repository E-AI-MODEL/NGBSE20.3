import json
import tempfile
import unittest
from pathlib import Path

from ngbse.ledger import Ledger, ConflictError
from ngbse.documents import retrieve_local, find_passages
from ngbse.model_exchange import configure, issue, submit, cancel


class ModelExchangeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.ledger = Ledger.create(root / "run.sqlite")
        self.add("run", "run_started", question="What was measured?", scope="Local fixture",
                 max_calls=3, mode="fixture")
        self.add("s", "source_registered", publisher="P", reference="fixture:report", origin=None, kind="fixture")
        file = root / "report.txt"
        file.write_text("Attendance increased. No causal comparison was reported.", encoding="utf-8")
        did = retrieve_local(self.ledger, "s", file, format="text", basis=["run"], allowed_sources=["s"])["document_id"]
        self.pid = find_passages(self.ledger, did, "attendance", persist=True)["hits"][0]["id"]
        self.add("c", "claim_recorded", statement="The intervention caused improvement", type="hypothesis")
        configure(self.ledger, max_jobs=3)

    def add(self, eid, event_kind, **payload):
        self.ledger.append(eid, event_kind, payload)

    def state(self):
        return self.ledger.read()["state"]

    def job(self, task="ballm"):
        return issue(self.ledger, task=task, runtime="webllm", model="fixture-model",
                     passage_ids=[self.pid], claim_id="c" if task == "semantic" else None)

    def receipt(self, job, output, status="completed", **changes):
        r = job["request"]
        return {"id": r["id"], "request_sha256": job["request_sha256"],
                "runtime": r["runtime"], "model": r["model"], "status": status,
                "output": output, "usage": {"prompt_tokens": 100, "completion_tokens": 30}, **changes}

    def proposal(self, **overrides):
        return {"gap_id": None, "source_id": "s", "basis": [self.pid],
                "question": "Was there a comparison group?", "expected": "Method",
                "counter_observation": "No comparison group", "rationale": "Causal uncertainty", **overrides}

    def test_browser_ballm_receipt_records_review_only(self):
        job = self.job()
        r = submit(self.ledger, self.receipt(job, json.dumps({"proposals": [self.proposal()]})))
        self.assertEqual(r["status"], "completed")
        seed = self.state()["seed_candidates"][r["accepted_ids"][0]]
        self.assertEqual(seed["task"], "review_question")
        self.assertEqual(seed["origin"], "ballm")
        self.assertEqual(self.state()["links"], [])
        self.assertEqual(self.state()["observations"], {})
        self.assertEqual(len(self.state()["attempts"]), 1)

    def test_semantic_receipt_is_not_review_or_evidence(self):
        job = self.job("semantic")
        item = {"passage_ids": [self.pid], "relation": "insufficient",
                "rationale": "No causal comparison", "limitations": "One passage"}
        r = submit(self.ledger, self.receipt(job, json.dumps({"assessments": [item]})))
        a = self.state()["document_assessments"][r["accepted_ids"][0]]
        self.assertEqual(a["claim_id"], "c")
        self.assertEqual(self.state()["document_reviews"], {})
        self.assertEqual(self.state()["links"], [])

    def test_fake_or_unselected_reference_rejected(self):
        self.add("other", "claim_recorded", statement="Unselected", type="hypothesis")
        job = self.job()
        r = submit(self.ledger, self.receipt(job, json.dumps({"proposals": [self.proposal(basis=["other"])]})))
        self.assertEqual(r["status"], "invalid_output")
        self.assertEqual(self.state()["seed_candidates"], {})

    def test_malformed_batch_is_atomic(self):
        job = self.job()
        r = submit(self.ledger, self.receipt(job, json.dumps({"proposals": [
            self.proposal(), self.proposal(authorization=True)]})))
        self.assertEqual(r["status"], "invalid_output")
        self.assertEqual(self.state()["seed_candidates"], {})
        self.assertEqual(self.state()["ballm_intakes"], {})

    def test_empty_batch_is_valid_not_fake_gap(self):
        r = submit(self.ledger, self.receipt(self.job(), '{"proposals":[]}'))
        self.assertEqual(r["status"], "completed")
        self.assertEqual(r["accepted_ids"], [])

    def test_no_ten_item_cutoff(self):
        items = [self.proposal(question=f"Distinct question {i}?") for i in range(13)]
        r = submit(self.ledger, self.receipt(self.job(), json.dumps({"proposals": items})))
        self.assertEqual(len(r["accepted_ids"]), 13)

    def test_duplicate_json_keys_rejected(self):
        r = submit(self.ledger, self.receipt(self.job(), '{"proposals":[],"proposals":[]}'))
        self.assertEqual(r["status"], "invalid_output")

    def test_pending_budget_stop_and_replay(self):
        job = self.job()
        with self.assertRaises(ValueError):
            self.job()
        with self.assertRaises(ValueError):
            self.add("stop", "run_stopped", reason="done")
        self.assertEqual(Ledger(self.ledger.path).read()["state"]["model_jobs"][job["request"]["id"]]["status"], "pending")
        cancel(self.ledger, job["request"]["id"])
        for _ in range(2):
            cancel(self.ledger, self.job()["request"]["id"])
        with self.assertRaises(ValueError):
            self.job()

    def test_mismatched_hash_or_model_no_completion(self):
        job = self.job()
        for change in ({"model": "other"}, {"request_sha256": "0"*64}):
            with self.assertRaises(ValueError):
                submit(self.ledger, self.receipt(job, '{"proposals":[]}', **change))
        self.assertEqual(self.state()["model_jobs"][job["request"]["id"]]["status"], "pending")

    def test_stale_context_fails_then_explicit_cancel(self):
        job = self.job()
        self.add("new", "claim_recorded", statement="New context", type="hypothesis")
        with self.assertRaises(ConflictError):
            submit(self.ledger, self.receipt(job, '{"proposals":[]}'))
        cancel(self.ledger, job["request"]["id"])
        self.assertEqual(self.state()["model_jobs"][job["request"]["id"]]["status"], "cancelled")

    def test_failed_runtime_does_not_create_proposals(self):
        job = self.job()
        r = submit(self.ledger, self.receipt(job, None, status="unsupported"))
        self.assertEqual(r["status"], "unsupported")
        self.assertEqual(self.state()["seed_candidates"], {})
        with self.assertRaises(ValueError):
            submit(self.ledger, self.receipt(job, None, status="unsupported"))

    def test_request_bound_to_original_passage_and_source(self):
        job = self.job()
        context = job["request"]["context"]
        self.assertEqual(context["passages"][0]["quote"], self.state()["passages"][self.pid]["quote"])
        self.assertNotIn("documents", context)
        self.assertNotIn("credentials", context)
