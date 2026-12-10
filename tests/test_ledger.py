import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ngbse.engine import Source, Observation, investigate
from ngbse.ledger import Ledger, IntegrityError, ConflictError, evidence_summary


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "research.sqlite"
        self.ledger = Ledger.create(self.path)

    def begin(self, budget=4, mode="live"):
        self.ledger.append("run", "run_started", {"question": "What changed?", "scope": "Fixture", "max_calls": budget, "mode": mode})

    def source(self, sid, origin="one", kind="external"):
        self.ledger.append(sid, "source_registered", {"publisher": "Publisher", "reference": "fixture:" + sid, "origin": origin, "kind": kind})

    def observe(self, sid, n, value="A"):
        aid, oid = f"a{n}", f"o{n}"
        self.ledger.append(aid, "attempt_started", {"source_id": sid, "query": "record", "seed_id": None})
        self.ledger.append_many([
            (oid, "observation_recorded", {"attempt_id": aid, "record": "r", "field": "f", "value": value,
                                          "version_at": "2026-12-10T00:00:00Z", "locator": "r/f"}),
            (f"end{n}", "attempt_finished", {"attempt_id": aid, "status": "observed"})])
        return oid

    def test_create_never_overwrites(self):
        self.begin()
        with self.assertRaises(FileExistsError):
            Ledger.create(self.path)
        self.assertEqual(Ledger(self.path).read()["head"]["count"], 1)

    def test_open_missing_does_not_create(self):
        path = self.path.with_name("missing.sqlite")
        with self.assertRaises(sqlite3.OperationalError):
            Ledger(path).read()
        self.assertFalse(path.exists())

    def test_restart_replay_checkpoint(self):
        self.begin()
        anchor = self.ledger.read()["head"]
        self.source("s")
        self.observe("s", 1)
        a = self.ledger.read()
        b = Ledger(self.path).read(anchor)
        self.assertEqual(a, b)
        self.assertEqual(b["state"]["attempts"]["a1"]["status"], "observed")

    def test_idempotency_and_conflict(self):
        self.begin()
        self.source("s")
        head = self.ledger.read()["head"]
        p = {"publisher": "Publisher", "reference": "fixture:s", "origin": "one", "kind": "external"}
        self.ledger.append("s", "source_registered", p)
        self.assertEqual(self.ledger.read()["head"], head)
        with self.assertRaises(ConflictError):
            self.ledger.append("s", "source_registered", {**p, "origin": "changed"})

    def test_atomic_batch_rollback(self):
        self.begin()
        before = self.ledger.read()["head"]
        with self.assertRaises(ValueError):
            self.ledger.append_many([
                ("s", "source_registered", {"publisher": "P", "reference": "fixture:s", "origin": "x", "kind": "external"}),
                ("bad", "attempt_started", {"source_id": "missing", "query": "q", "seed_id": None})])
        self.assertEqual(self.ledger.read()["head"], before)
        self.assertEqual(self.ledger.read()["state"]["sources"], {})

    def test_compare_and_swap(self):
        self.begin()
        anchor = self.ledger.read()["head"]
        self.source("s")
        with self.assertRaises(ConflictError):
            self.ledger.append("c", "claim_recorded", {"statement": "Hypothesis", "type": "hypothesis"}, expected_head=anchor)

    def test_concurrent_writes(self):
        self.begin()
        def write(n):
            return Ledger(self.path).append(f"c{n}", "claim_recorded",
                    {"statement": str(n), "type": "hypothesis"})
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(write, range(12)))
        self.assertEqual(self.ledger.read()["head"]["count"], 13)

    def test_append_only_sql_and_mutation_detected(self):
        self.begin()
        with sqlite3.connect(self.path) as conn:
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("UPDATE events SET payload='{}' WHERE seq=1")
            conn.execute("DROP TRIGGER no_event_update")
            conn.execute("UPDATE events SET payload='{}' WHERE seq=1")
        with self.assertRaises(IntegrityError):
            self.ledger.read()
        with self.assertRaises(IntegrityError):
            self.source("s")

    def test_truncation_requires_external_checkpoint(self):
        self.begin()
        self.source("s")
        anchor = self.ledger.read()["head"]
        with sqlite3.connect(self.path) as conn:
            conn.execute("DROP TRIGGER no_event_delete")
            conn.execute("DELETE FROM events WHERE seq=2")
        self.assertEqual(self.ledger.read()["head"]["count"], 1)
        with self.assertRaises(IntegrityError):
            self.ledger.read(anchor)

    def test_sources_grouped_and_counterevidence_retained(self):
        self.begin()
        self.source("s1", "same")
        self.source("s2", "same")
        self.source("s3", None)
        for n, sid in enumerate(("s1", "s2", "s3"), 1):
            self.observe(sid, n)
        self.ledger.append("claim", "claim_recorded", {"type": "hypothesis", "statement": "It changed"})
        for n, relation in enumerate(("supports", "supports", "contradicts"), 1):
            self.ledger.append(f"link{n}", "claim_linked", {"claim_id": "claim", "observation_id": f"o{n}", "relation": relation})
        summary = evidence_summary(self.ledger.read(), "claim")
        self.assertEqual(summary["supports"]["declared_origin_groups"], ["same"])
        self.assertEqual(len(summary["supports"]["observation_ids"]), 2)
        self.assertEqual(summary["contradicts"]["unknown_origin_source_ids"], ["s3"])

    def test_generated_and_fixture_support_rejected(self):
        self.begin()
        self.ledger.append("claim", "claim_recorded", {"type": "hypothesis", "statement": "It changed"})
        for n, kind in enumerate(("generated", "fixture", "unverified"), 1):
            sid = f"s{n}"
            self.source(sid, kind=kind)
            oid = self.observe(sid, n)
            p = {"claim_id": "claim", "observation_id": oid, "relation": "supports"}
            with self.assertRaises(ValueError):
                self.ledger.append(f"link{n}", "claim_linked", p)
            self.ledger.append(f"ctx{n}", "claim_linked", {**p, "relation": "context"})
        self.assertEqual(evidence_summary(self.ledger.read(), "claim")["supports"]["observation_ids"], [])

    def test_pending_budget_stop(self):
        self.begin(1)
        self.source("s")
        self.ledger.append("a", "attempt_started", {"source_id": "s", "query": "q", "seed_id": None})
        with self.assertRaises(ValueError):
            self.ledger.append("b", "attempt_started", {"source_id": "s", "query": "q", "seed_id": None})
        with self.assertRaises(ValueError):
            self.ledger.append("stop", "run_stopped", {"reason": "done"})
        self.ledger.append("end", "attempt_finished", {"attempt_id": "a", "status": "error"})
        self.ledger.append("stop", "run_stopped", {"reason": "done"})
        with self.assertRaises(ValueError):
            self.source("new")

    def test_gap_requires_basis_and_resolution_refs(self):
        self.begin()
        self.source("s")
        p = {"type": "temporal", "question": "When?", "expected": "Earlier", "basis": ["missing"]}
        with self.assertRaises(ValueError):
            self.ledger.append("g", "gap_opened", p)
        self.ledger.append("g", "gap_opened", {**p, "basis": ["s"]})
        with self.assertRaises(ValueError):
            self.ledger.append("r", "gap_assessed", {"gap_id": "g", "status": "resolved_for_observed_versions",
                               "reason": "claim", "observation_ids": []})

    def test_temporal_experiment_logs_followup_before_call(self):
        current, archive = Source("current", "CISA", "fixture:current"), Source("archive", "CISA", "fixture:archive")
        def collect(source, record, field):
            state = Ledger(self.path).read()["state"]
            self.assertEqual(state["attempts"][f"attempt:{len(state['attempts'])}"]["status"], "pending")
            if source == archive:
                self.assertIn("seed:earlier", state["seeds"])
                self.assertEqual(state["attempts"]["attempt:1"]["status"], "observed")
            return Observation(source.id, record, field,
                               "Known" if source == current else "Unknown",
                               "2026-12-10T19:06:23Z" if source == current else "2026-12-10T06:11:47Z")
        result = investigate("r", "status", current, archive, collect, ledger=self.ledger)
        self.assertEqual(result["outcome"], "different_versions")
        snapshot = self.ledger.read(result["ledger_head"])
        self.assertEqual(snapshot["state"]["gaps"]["exact-change-time"]["status"], "open")
        self.assertEqual(snapshot["state"]["gaps"]["earlier-version"]["status"], "resolved_for_observed_versions")
        self.assertEqual(evidence_summary(snapshot, "claim:comparison")["supports"]["observation_ids"], [])

    def test_failed_attempt_persists(self):
        def fail(*args):
            raise TimeoutError("do not store secret")
        result = investigate("r", "f", Source("c", "P", "fixture:c"), Source("a", "P", "fixture:a"),
                             fail, ledger=self.ledger)
        state = self.ledger.read()["state"]
        self.assertEqual(result["outcome"], "unresolved")
        self.assertEqual(state["attempts"]["attempt:1"]["status"], "error")
        self.assertEqual(state["gaps"]["earlier-version"]["status"], "unresolved")
        self.assertNotIn("do not store secret", str(state))

    def test_crash_leaves_pending_not_success(self):
        def interrupt(*args):
            raise KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt):
            investigate("r", "f", Source("c", "P", "fixture:c"), Source("a", "P", "fixture:a"),
                        interrupt, ledger=self.ledger)
        snapshot = Ledger(self.path).read()
        self.assertEqual(snapshot["state"]["attempts"]["attempt:1"]["status"], "pending")
        self.assertIsNone(snapshot["state"]["stop"])

    def test_budget_gap_is_persisted(self):
        result = investigate("r", "f", Source("c", "P", "fixture:c"), Source("a", "P", "fixture:a"),
                             lambda s,r,f: Observation(s.id,r,f,"x","2026-12-10T00:00:00Z"),
                             max_calls=1, ledger=self.ledger)
        state = self.ledger.read()["state"]
        self.assertEqual(result["outcome"], "unresolved")
        self.assertEqual(len(state["attempts"]), 1)
        self.assertEqual(state["stop"]["reason"], "budget")
