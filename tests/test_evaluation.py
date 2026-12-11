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
        # Regression from the first executed evaluation: unused follow-up
        # reservation must not suppress already-discovered readable sources.
        # The frozen source corpus and score stay unchanged.
        rows = {x["arm"]: x for x in r["rows"] if x["case"] == "services"}
        self.assertEqual(rows["structured"]["relevant_captured"], rows["productive"]["relevant_captured"])
        self.assertEqual(rows["productive"]["actions"], 6)
        self.assertEqual(rows["productive"]["search_actions"], 1)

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
