import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from ngbse.collectors import LocalSnapshots
from ngbse.discovery import SearchResult
from ngbse.ledger import Ledger
from ngbse.orchestrator import DocumentBinding, FieldBinding, FieldExpectation, Policy, execute, report
from ngbse.core import run_config


class CoreResearchTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.ledger = Ledger.create(self.root / "run.sqlite")

    def snapshot(self, sid, value, stamp, record="district", field="estimate"):
        path = self.root / (sid + ".json")
        ref = "fixture:" + sid
        path.write_text(json.dumps({"source_reference": ref, "version_at": stamp,
                                    "records": {record: {field: value}}}), encoding="utf-8")
        return FieldBinding(sid, "Synthetic publisher", ref, "series"), path

    def document(self):
        path = self.root / "method.txt"
        path.write_text("District estimate: the method changed. A comparison is needed.", encoding="utf-8")
        return DocumentBinding("method", "Synthetic publisher", "fixture:method", "text",
                               local_path=path, direct=True)

    def inputs(self, record="district", field="estimate"):
        a, pa = self.snapshot("a", "10", "2026-01-01T00:00:00Z", record, field)
        b, pb = self.snapshot("b", "12", "2026-02-01T00:00:00Z", record, field)
        exp = FieldExpectation("required-versions", ("a", "b"), record, field, "Compare dated observations",
                               type="temporal", min_versions=2)
        return dict(field_bindings=[a, b], field_expectations=[exp],
                    field_collector=LocalSnapshots({"a": pa, "b": pb}))

    def test_mixed_research_without_any_model(self):
        with patch("ngbse.orchestrator.ballm.intake", side_effect=AssertionError("Model path forbidden")) as model:
            r = execute(self.ledger, "District estimate method", scope="Synthetic material",
                        bindings=[self.document()], policy=Policy(max_actions=4), **self.inputs())
        model.assert_not_called()
        self.assertEqual(r["actions"], 3)
        self.assertEqual(len(r["observations"]), 2)
        self.assertEqual([x["status"] for x in r["expectation_checks"].values()], ["unmet", "met_in_records"])
        self.assertTrue(r["passages"])
        self.assertEqual(r["model_jobs"], {})
        self.assertIn("temporal_change", [g["type"] for g in r["current_gaps"]])
        self.assertNotIn("expected_temporal", [g["type"] for g in r["current_gaps"]])
        self.assertEqual(report(Ledger(self.ledger.path)), r)
        state = self.ledger.read()["state"]
        self.assertEqual(state["claims"], {})
        self.assertEqual(state["ballm_intakes"], {})

    def test_shared_budget_includes_discovery_documents_fields(self):
        provider = Mock(return_value=SearchResult("no_result", []))
        r = execute(self.ledger, "District estimate", scope="Fixture", bindings=[self.document()],
                    providers={"index": provider}, policy=Policy(max_actions=3), **self.inputs())
        self.assertEqual(r["actions"], 3)
        self.assertEqual(r["reason"], "action_budget")
        self.assertEqual(len(r["observations"]), 1)
        self.assertEqual(len(r["searches"]), 1)
        self.assertEqual(len(r["attempts"]), 2)
        self.assertTrue(r["passages"])
        self.assertIn("expected_temporal", [g["type"] for g in r["current_gaps"]])

    def test_field_only_multiple_attempts_in_one_round(self):
        r = execute(self.ledger, "District estimate", scope="Fixture",
                    policy=Policy(max_actions=2, max_rounds=1), **self.inputs())
        self.assertEqual(r["actions"], 2)
        self.assertEqual(len(r["rounds"]), 1)
        self.assertEqual(len(r["research_loops"]), 1)
        self.assertEqual(len(r["observations"]), 2)

    def test_second_domain_same_model_free_path(self):
        r = execute(self.ledger, "Library borrowing", scope="Synthetic records",
                    policy=Policy(max_actions=2), **self.inputs("library", "loans"))
        self.assertEqual({o["record"] for o in r["observations"].values()}, {"library"})
        self.assertEqual({o["field"] for o in r["observations"].values()}, {"loans"})
        self.assertIn("temporal_change", [g["type"] for g in r["current_gaps"]])

    def test_missing_source_continues_to_next(self):
        args = self.inputs()
        (self.root / "a.json").unlink()
        r = execute(self.ledger, "District estimate", scope="Fixture",
                    policy=Policy(max_actions=2), **args)
        self.assertEqual([a["status"] for a in r["attempts"].values()], ["unreachable", "observed"])
        self.assertEqual(len(r["observations"]), 1)
        self.assertIn("expected_temporal", [g["type"] for g in r["current_gaps"]])

    def test_unscoped_expectation_rejected_before_collection(self):
        args = self.inputs()
        args["field_expectations"] = [FieldExpectation("bad", ("method",), "district", "estimate", "Outside field scope")]
        collector = Mock()
        args["field_collector"] = collector
        with self.assertRaises(ValueError):
            execute(self.ledger, "Estimate", scope="Fixture", bindings=[self.document()], **args)
        collector.assert_not_called()
        self.assertEqual(self.ledger.read()["head"]["count"], 0)

    def test_ledger_rejects_late_expectation_and_document_field_scope(self):
        args = self.inputs()
        delegate = args["field_collector"]
        def collect(*call):
            with self.assertRaises(ValueError):
                self.ledger.append("late", "expectation_registered",
                    FieldExpectation("late", ("a",), "other", "secret", "Unapproved lookup").payload())
            with self.assertRaises(ValueError):
                self.ledger.append("bad-doc", "document_attempt_started",
                    {"source_id": "a", "format": "text", "mode": "local", "basis": ["run"]})
            return delegate(*call)
        args["field_collector"] = collect
        r = execute(self.ledger, "District estimate", scope="Fixture", policy=Policy(max_actions=2), **args)
        self.assertEqual([a["status"] for a in r["attempts"].values()], ["observed", "observed"])

    def test_field_loop_shared_budget_and_scope_enforced_at_start(self):
        args = self.inputs()
        doc = self.document()
        def provider(query, limit):
            for allowed, calls in ((["method"], 1), (["a"], 50)):
                with self.assertRaises(ValueError):
                    self.ledger.append("bad-loop", "research_loop_started",
                                       {"allowed_sources": allowed, "call_limit": calls})
            return SearchResult("no_result", [])
        r = execute(self.ledger, "Estimate method", scope="Fixture", bindings=[doc],
                    providers={"index": provider}, policy=Policy(max_actions=4), **args)
        self.assertEqual(r["actions"], 4)
        self.assertEqual(next(iter(r["searches"].values()))["status"], "no_result")
        self.assertNotIn("bad-loop", r["research_loops"])

    def test_interruption_preserves_field_attempt_and_running_round(self):
        args = self.inputs()
        args["field_collector"] = Mock(side_effect=KeyboardInterrupt)
        with self.assertRaises(KeyboardInterrupt):
            execute(self.ledger, "Estimate", scope="Fixture", **args)
        state = self.ledger.read()["state"]
        self.assertEqual(next(iter(state["attempts"].values()))["status"], "pending")
        self.assertEqual(next(iter(state["orchestration_rounds"].values()))["status"], "running")
        self.assertEqual(next(iter(state["research_loops"].values()))["status"], "running")

    def test_cli_demo_real_files_and_inspect(self):
        config = Path(__file__).resolve().parents[1] / "examples" / "core" / "research.json"
        journal = self.root / "cli.sqlite"
        proc = subprocess.run([sys.executable, "-m", "ngbse.core", "run", str(config), str(journal)],
                              capture_output=True, text=True, timeout=30, check=True)
        result = json.loads(proc.stdout)
        self.assertEqual(result["actions"], 3)
        self.assertEqual(len(result["observations"]), 2)
        self.assertEqual(result["model_jobs"], {})
        self.assertIn("temporal_change", [g["type"] for g in result["current_gaps"]])
        second = subprocess.run([sys.executable, "-m", "ngbse.core", "inspect", str(journal)],
                                capture_output=True, text=True, timeout=30, check=True)
        self.assertEqual(json.loads(second.stdout), result)

    def test_no_datacite_unless_explicit_opt_in(self):
        config = Path(__file__).resolve().parents[1] / "examples" / "core" / "research.json"
        with patch("ngbse.core.datacite", side_effect=AssertionError("Unexpected network")) as search:
            result = run_config(config, self.root / "offline.sqlite")
        search.assert_not_called()
        self.assertEqual(result["searches"], {})
