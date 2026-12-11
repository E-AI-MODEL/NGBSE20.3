import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from ngbse.discovery import SearchResult
from ngbse.ledger import Ledger
from ngbse.orchestrator import DocumentBinding, Policy, execute, report
from ngbse.public_transport import Endpoint, Download


class OrchestratorTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.ledger = Ledger.create(self.root / "run.sqlite")

    def binding(self, sid, content, direct=False):
        path = self.root / (sid + ".txt")
        path.write_text(content, encoding="utf-8")
        return DocumentBinding(sid, "Example publisher", "https://data.example.org/" + sid,
                               "text", local_path=path, direct=direct)

    def state(self):
        return self.ledger.read()["state"]

    def hit(self, b):
        return {"url": b.reference, "title": b.source_id}

    def proposal(self, ctx, question="How was retention measured?"):
        if not ctx["passages"]:
            return []
        return [{"gap_id": None, "basis": [ctx["passages"][0]["id"]],
                 "question": question, "expected": "Measurement description",
                 "counter_observation": "No measurement reported",
                 "rationale": "A later measurement may be necessary", "source_id": None}]

    def test_two_rounds_new_source_from_followup(self):
        a = self.binding("attendance", "Attendance increased in the pilot. Retention was not measured.")
        b = self.binding("retention", "Retention was measured six weeks later.")
        provider = Mock(side_effect=[SearchResult("observed", [self.hit(a)]),
                                     SearchResult("observed", [self.hit(b)])])
        result = execute(self.ledger, "What changed in attendance?", scope="Public synthetic material",
                         providers={"index": provider}, bindings=[a, b],
                         policy=Policy(max_actions=4, max_rounds=3),
                         proposer=self.proposal, approve_followup=lambda seed: True)
        self.assertEqual(result["actions"], 4)
        self.assertEqual(result["reason"], "action_budget")
        self.assertEqual(len(result["rounds"]), 2)
        self.assertEqual([x.args[0] for x in provider.call_args_list],
                         ["What changed in attendance?", "How was retention measured?"])
        self.assertEqual({a["source_id"] for a in result["attempts"].values()}, {"attendance", "retention"})
        self.assertTrue(any("six weeks" in p["quote"] for p in result["passages"].values()))
        self.assertEqual(self.state()["claims"], {})
        self.assertEqual(self.state()["links"], [])
        self.assertEqual(report(Ledger(self.ledger.path)), result)

    def test_default_no_followup_without_approval(self):
        a = self.binding("a", "Attendance increased.")
        provider = Mock(return_value=SearchResult("observed", [self.hit(a)]))
        result = execute(self.ledger, "Attendance", scope="Fixture", providers={"index": provider},
                         bindings=[a], proposer=self.proposal)
        self.assertEqual(result["reason"], "no_approved_followup")
        self.assertEqual(len(result["rounds"]), 1)
        self.assertTrue(result["seed_candidates"])
        provider.assert_called_once()

    def test_unknown_search_hit_not_retrieved(self):
        provider = Mock(return_value=SearchResult("observed", [
            {"url": "https://unknown.example.org/report", "title": "Unreviewed"}]))
        transport = Mock()
        result = execute(self.ledger, "Climate", scope="Fixture", providers={"index": provider},
                         transport=transport)
        self.assertEqual(len(result["source_candidates"]), 1)
        self.assertEqual(result["attempts"], {})
        self.assertEqual(self.state()["sources"], {})
        transport.assert_not_called()

    def test_direct_document_reserved_when_search_budget_tight(self):
        a = self.binding("direct", "Water temperature observations.", direct=True)
        provider = Mock()
        result = execute(self.ledger, "Water temperature", scope="Fixture", providers={"index": provider},
                         bindings=[a], policy=Policy(max_actions=1))
        self.assertEqual(result["actions"], 1)
        self.assertTrue(result["passages"])
        provider.assert_not_called()

    def test_public_binding_exact_and_partial(self):
        endpoint = Endpoint("data.example.org", "/report.html")
        b = DocumentBinding("s", "P", endpoint.reference, "html", endpoint=endpoint, direct=True)
        transport = Mock(return_value=Download("observed", b"<p>Measurement error</p>"))
        result = execute(self.ledger, "Measurement error", scope="Fixture", bindings=[b],
                         transport=transport)
        transport.assert_called_once_with(endpoint, "html")
        self.assertEqual(next(iter(result["attempts"].values()))["status"], "partial")
        self.assertTrue(result["passages"])

    def test_rejects_mismatched_public_binding(self):
        with self.assertRaises(ValueError):
            DocumentBinding("s", "P", "https://data.example.org/other", "text",
                            endpoint=Endpoint("data.example.org", "/report.txt"))

    def test_provider_failure_does_not_prevent_direct_document(self):
        a = self.binding("a", "Measurement uncertainty", direct=True)
        result = execute(self.ledger, "Measurement uncertainty", scope="Fixture",
                         providers={"index": Mock(side_effect=RuntimeError("secret"))},
                         bindings=[a], policy=Policy(max_actions=2))
        self.assertEqual(next(iter(result["searches"].values()))["status"], "error")
        self.assertTrue(result["passages"])
        self.assertNotIn("secret", str(result))

    def test_invalid_proposer_fields_not_executed(self):
        a = self.binding("a", "Measurement", direct=True)
        approval = Mock(return_value=True)
        result = execute(self.ledger, "Measurement", scope="Fixture", bindings=[a],
                         proposer=lambda c: [{**self.proposal(c)[0], "authorization": True}],
                         approve_followup=approval)
        self.assertEqual(len(result["rounds"]), 1)
        self.assertEqual(result["seed_candidates"], {})
        approval.assert_not_called()

    def test_approval_denial_and_round_limit(self):
        a = self.binding("a", "Attendance", direct=True)
        approve = Mock(return_value=False)
        result = execute(self.ledger, "Attendance", scope="Fixture", bindings=[a],
                         proposer=self.proposal, approve_followup=approve)
        self.assertEqual(result["reason"], "no_approved_followup")
        approve.assert_called_once()

    def test_no_repeat_query_even_if_approved(self):
        a = self.binding("a", "Attendance", direct=True)
        approve = Mock(return_value=True)
        result = execute(self.ledger, "Attendance", scope="Fixture", bindings=[a],
                         proposer=lambda c: self.proposal(c, "Attendance"), approve_followup=approve)
        self.assertEqual(len(result["rounds"]), 1)
        approve.assert_not_called()

    def test_round_cap(self):
        a = self.binding("a", "Attendance", direct=True)
        result = execute(self.ledger, "Attendance", scope="Fixture", bindings=[a],
                         proposer=self.proposal, approve_followup=lambda s: True,
                         policy=Policy(max_rounds=1))
        self.assertEqual(result["reason"], "round_budget")
        self.assertEqual(len(result["rounds"]), 1)

    def test_interruption_persists_pending_state(self):
        with self.assertRaises(KeyboardInterrupt):
            execute(self.ledger, "Attendance", scope="Fixture",
                    providers={"index": Mock(side_effect=KeyboardInterrupt)})
        self.assertEqual(report(self.ledger)["status"], "running")
        self.assertEqual(next(iter(self.state()["discovery_searches"].values()))["status"], "pending")
        with self.assertRaises(ValueError):
            execute(self.ledger, "Attendance", scope="Fixture")

    def test_combined_budget_and_scope_enforced_in_ledger(self):
        def provider(query, limit):
            # Attempt an out-of-round discovery; it must fail before any call.
            with self.assertRaises(ValueError):
                self.ledger.append("forged", "discovery_search_started",
                                   {"provider": "index", "query": "other", "basis": ["run"],
                                    "limit": 1, "mode": "executed"})
            return SearchResult("no_result", [])
        result = execute(self.ledger, "Attendance", scope="Fixture",
                         providers={"index": provider}, policy=Policy(max_actions=1))
        self.assertEqual(result["actions"], 1)
        self.assertEqual(result["remaining_actions"], 0)
        self.assertEqual(next(iter(result["searches"].values()))["status"], "no_result")

    def test_no_capabilities_is_explicit_empty_run(self):
        result = execute(self.ledger, "Attendance", scope="Fixture")
        self.assertEqual(result["actions"], 0)
        self.assertEqual(result["reason"], "no_actions")

    def test_proposer_context_excludes_entire_documents(self):
        a = self.binding("a", "Attendance " + "x " * 1200, direct=True)
        def propose(ctx):
            self.assertNotIn("documents", ctx)
            self.assertTrue(ctx["passages"])
            self.assertLessEqual(len(ctx["passages"]), 20)
            self.assertTrue(all(len(p["quote"]) <= 800 for p in ctx["passages"]))
            return []
        execute(self.ledger, "Attendance", scope="Fixture", bindings=[a], proposer=propose)
        intake, = self.state()["ballm_intakes"].values()
        self.assertEqual(intake["received"], 0)
        self.assertEqual(intake["rejected"], [])

    def test_document_basis_must_match_active_round(self):
        a = self.binding("a", "Attendance", direct=True)
        def provider(query, limit):
            self.ledger.append("unrelated", "claim_recorded",
                               {"statement": "Other topic", "type": "hypothesis"})
            with self.assertRaises(ValueError):
                self.ledger.append("forged", "document_attempt_started",
                                   {"source_id": "a", "format": "text", "mode": "local",
                                    "basis": ["unrelated"]})
            return SearchResult("no_result", [])
        result = execute(self.ledger, "Attendance", scope="Fixture",
                         providers={"index": provider}, bindings=[a], policy=Policy(max_actions=2))
        self.assertEqual(next(iter(result["searches"].values()))["status"], "no_result")
        self.assertEqual(len(result["attempts"]), 1)
        self.assertNotIn("forged", result["attempts"])
