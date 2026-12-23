import copy
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

DIR = Path(__file__).resolve().parents[1] / "experiments" / "sil-reproduction"
sys.path.insert(0, str(DIR))

import sil_seed_lives as L  # noqa: E402

CHAIN = [DIR / "pilot" / name for name in ("20261220T221542Z-ngbse", "20261220T223522Z-ngbse",
                                           "20261221T031819Z-ngbse", "20261221T040143Z-ngbse")]


class SeedLivesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runs = {d: L.load(d) for d in CHAIN}

    def count(self, runs, change=None):
        loaded = {d: copy.deepcopy(self.runs[d]) if change and d == change[0] else self.runs[d] for d in runs}
        if change:
            change[1](loaded[change[0]])
        original, L.load = L.load, loaded.__getitem__
        try:
            return L.lives(runs)
        finally:
            L.load = original

    def test_recorded_chain(self):
        out = self.count(CHAIN)
        self.assertEqual([r["carried_in"] for r in out["runs"]], [0, 136, 136, 165])
        self.assertEqual([r["searches"] for r in out["runs"]], [0, 16, 7, 19])
        self.assertEqual([r["same_search_as_earlier_run"] for r in out["runs"]], [0, 1, 7, 7])
        self.assertEqual((out["seeds"], out["ever_worded_a_search"], out["ever_reached_a_page"], out["ever_cited_in_a_finding"]),
                         (165, 31, 11, 0))
        self.assertEqual([r["pages_of_other_searches_cited_in_findings"] for r in out["runs"]][1:], [0, 0, 11])
        for run in out["runs"][1:]:
            self.assertEqual(run["reactivated"] + run["waiting"] + run["dormant"] + run["expired"], run["carried_in"])
        self.assertTrue(all(x["weight"] == 0 for x in out["lives"].values()))

    def test_a_citation_would_be_seen(self):
        last = CHAIN[-1]

        def cite(run):
            s = run["state"]
            carried = {g for g, x in s["gaps"].items() if x["type"] == "carried_seed"}
            own = {h["url"] for r in s["discovery_searches"].values() if not set(r["basis"]) & carried for h in r["hits"]}
            old = {h["url"] for d in CHAIN[:-1] for r in self.runs[d]["state"]["discovery_searches"].values() for h in r["hits"]}
            url = next(h["url"] for r in s["discovery_searches"].values() if set(r["basis"]) & carried
                       for h in r["hits"] if h["url"] not in own | old)
            run["result"]["categories"]["candidate_findings"] = [{"downstream_issues": [{"url": url}]}]
        out = self.count(CHAIN, (last, cite))
        self.assertEqual(out["runs"][-1]["pages_cited_in_findings"], 1)
        self.assertGreaterEqual(out["ever_cited_in_a_finding"], 1)

    def test_only_a_verified_unbroken_chain_is_counted(self):
        with self.assertRaises(ValueError):
            self.count([CHAIN[0], CHAIN[2]])
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("journal.sqlite", "result.json"):
                shutil.copy(CHAIN[0] / name, tmp)
            path = Path(tmp) / "result.json"
            result = json.loads(path.read_text())
            result["ledger"]["head_after_stop"]["count"] += 1
            path.write_text(json.dumps(result))
            with self.assertRaises(ValueError):
                L.load(tmp)


if __name__ == "__main__":
    unittest.main()
