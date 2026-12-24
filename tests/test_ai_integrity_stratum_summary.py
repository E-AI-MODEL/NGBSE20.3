import importlib.util
from pathlib import Path
import unittest
p=Path(__file__).resolve().parents[1]/"research/ai-facing-information-integrity/stratum_summary.py"
s=importlib.util.spec_from_file_location("stratum_summary",p)
m=importlib.util.module_from_spec(s);s.loader.exec_module(m)

class StratifiedTests(unittest.TestCase):
    def row(self,id,N,n,p,q,sample="broad"):
        return dict(stratum=id,eligible=N,sampled=n,positive=p,negative=q,sample=sample)
    def test_equal_quotas_not_equal_weights(self):
        r=m.summarize([self.row(1,90,10,1,9),self.row(2,10,10,9,1)])
        self.assertAlmostEqual(r["design_weighted_point_estimate"],.18)
        self.assertEqual(r["design_weighted_sample_missing_bounds"],[.18,.18])
    def test_missing_is_not_negative(self):
        r=m.summarize([self.row(1,90,10,1,4),self.row(2,10,10,9,1)])
        self.assertIsNone(r["design_weighted_point_estimate"])
        self.assertAlmostEqual(r["design_weighted_sample_missing_bounds"][0],.18)
        self.assertAlmostEqual(r["design_weighted_sample_missing_bounds"][1],.63)
        self.assertAlmostEqual(r["design_weighted_observation_coverage"],.55)
    def test_targeted_excluded_and_counts_checked(self):
        for rows in ([self.row(1,10,1,0,1,"targeted")],
                     [self.row(1,10,1,1,1)],[self.row(1,10,1,0,1)]*2):
            with self.assertRaises(ValueError):m.summarize(rows)
    def test_all_unknown(self):
        r=m.summarize([self.row(1,100,10,0,0)])
        self.assertIsNone(r["observed_weighted_fraction"])
        self.assertEqual(r["design_weighted_sample_missing_bounds"],[0,1])
