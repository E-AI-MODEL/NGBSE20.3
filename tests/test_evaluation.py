import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from benchmarks.dev_v1 import cases, frozen
from benchmarks.evaluate import development, Index
from scripts.hosting_probe import run


class EvaluationTests(unittest.TestCase):
    def test_equal_cap_and_explicit_denominators(self):
        r = development()
        self.assertEqual(len(r["rows"]), len(cases()) * 4)
        self.assertEqual(r["corpus_sha256"], frozen())
        self.assertEqual(sum(r["productive_vs_fixed_relevant_capture"].values()), len(cases()))
        for row in r["rows"]:
            self.assertLessEqual(row["actions"], row["max_actions"])
            self.assertLessEqual(row["relevant_captured"], row["relevant_total"])
            self.assertEqual(row["model_jobs"], 0)
        counts = {a: v["relevant_total"] for a, v in r["aggregate"].items()}
        self.assertEqual(len(set(counts.values())), 1)
        # Counterexample is deliberately not an acceptance requirement that
        # NGBSE outperform the baseline.
        rows = {x["arm"]: x for x in r["rows"] if x["case"] == "services"}
        self.assertGreater(rows["structured"]["relevant_captured"], rows["productive"]["relevant_captured"])

    def test_index_does_not_receive_labels(self):
        source = cases()[0]["sources"]
        index = Index(source)
        self.assertFalse(any("oracle" in row for row in index.rows.values()))
        self.assertEqual(index.search("completelyunrelatedword", 5).hits, [])

    def test_local_probe_no_network_and_path_rejection(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            web = root / "public"
            web.mkdir()
            r = run(root / "private", web)
            for k in ("sqlite", "subprocess", "private_storage", "local_lock"):
                self.assertEqual(r[k], "passed")
            self.assertEqual(r["public_transport"], "not_run")
            self.assertFalse(r["batch_ready"])
            self.assertEqual(r["web_application_mapping"], "not_tested")
            invalid = web / "secret"
            r = run(invalid, web)
            self.assertEqual(r["private_storage"], "failed")
            self.assertFalse(invalid.exists())
