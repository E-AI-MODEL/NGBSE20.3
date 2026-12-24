import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from ngbse.ledger import Ledger

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("trace_adapter", ROOT / "research/ai-facing-information-integrity/trace_adapter.py")
adapter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(adapter)


def capture(event, stage, parent=None, *, status="observed", coverage="complete_projection",
            facts=None, event_at="2026-01-01T00:00:00Z", captured_at="2026-01-01T00:00:01Z"):
    row = dict(run_id="case1", event_id=event, parent_event_id=parent, stage=stage,
               event_at=event_at, captured_at=captured_at, status=status, coverage=coverage, facts=facts or {})
    raw = json.dumps(row).encode()
    return raw, adapter.digest(raw)


class ControlledTraceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "trace.sqlite"

    def run_trace(self, *captures, **kwargs):
        return adapter.ingest(captures, self.path, run_id="case1", fields=["qualifier"],
                              mode="fixture", **kwargs)

    def test_explicit_observed_difference_and_replay(self):
        result = self.run_trace(capture("a", "origin", facts={"qualifier": "except weekends"}),
                                capture("b", "representation", "a", facts={"qualifier": None}))
        comparison = result["comparisons"][0]
        self.assertEqual(comparison["outcome"], "observed_projection_difference")
        state = Ledger(self.path).read()
        self.assertEqual(result["ledger_head"], state["head"])
        self.assertTrue(all(x in state["state"]["observations"] for x in comparison["basis"]))
        self.assertEqual(state["state"]["claims"], {})

    def test_absence_of_instrumentation_never_becomes_loss(self):
        result = self.run_trace(capture("a", "origin", facts={"qualifier": "except weekends"}),
                                capture("b", "context", "a", status="not_observable", coverage="none"),
                                capture("c", "output", "b", facts={"qualifier": None}),
                                expected_stages=["context", "handoff_sent"])
        self.assertEqual([x["outcome"] for x in result["comparisons"]], ["not_comparable"] * 2)
        self.assertEqual(result["unreported_expected_stages"], ["handoff_sent"])

    def test_missing_field_not_explicit_null(self):
        result = self.run_trace(capture("a", "origin", facts={"qualifier": "same"}),
                                capture("b", "context", "a"))
        self.assertEqual(result["comparisons"][0]["outcome"], "not_comparable")

    def test_present_same(self):
        result = self.run_trace(capture("a", "origin", facts={"qualifier": "same"}),
                                capture("b", "context", "a", facts={"qualifier": "same"}))
        self.assertEqual(result["comparisons"][0]["outcome"], "same")

    def test_tamper_fails_before_journal_write(self):
        raw, sha = capture("a", "origin")
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            self.run_trace((raw + b" ", sha))
        self.assertFalse(self.path.exists())

    def test_missing_parent(self):
        with self.assertRaisesRegex(ValueError, "parent"):
            self.run_trace(capture("a", "origin"), capture("b", "output", "absent"))

    def test_not_recorded_without_coverage(self):
        with self.assertRaisesRegex(ValueError, "explicit coverage"):
            self.run_trace(capture("a", "origin"), capture("b", "context", "a", status="not_recorded", coverage="unknown"))

    def test_explicit_null_with_partial_projection_rejected(self):
        with self.assertRaisesRegex(ValueError, "complete field projection"):
            self.run_trace(capture("a", "origin", coverage="partial", facts={"qualifier": None}))

    def test_duplicate_event_and_naive_time_rejected(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self.run_trace(capture("a", "origin"), capture("a", "context", "a"))
        with self.assertRaisesRegex(ValueError, "timezone"):
            self.run_trace(capture("a", "origin", event_at="2026-01-01T00:00:00"))

    def test_no_concurrent_root(self):
        with self.assertRaisesRegex(ValueError, "one root"):
            self.run_trace(capture("a", "origin"), capture("b", "origin"))


if __name__ == "__main__":
    unittest.main()
