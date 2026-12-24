import os
from pathlib import Path
import tempfile
import sys
import unittest
P=Path(__file__).resolve().parents[1]/"research/ai-facing-information-integrity"
sys.path.insert(0,str(P))
try:
    import retrospective_coverage as r
    import verify_retrospective as v
finally:sys.path.remove(str(P))

class CoverageTests(unittest.TestCase):
    def test_exact_host_not_subdomain_and_failed_not_negative(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"input.csv"
            p.write_text(",".join(r.COLS)+"\n1,example.org,2,0,,0,0,0\n2,sub.example.org,2,200,text/plain,900,0,12\n3,other.org,1,200,text/plain,800,0,10\n")
            rows,n,dup=r.read_matches(p,{"example.org","other.org","missing.org"})
            self.assertEqual((n,dup),(3,0))
            self.assertEqual(r.category(rows["example.org"]),"request_failure_unspecified")
            self.assertEqual(r.category(rows["other.org"]),"publisher_heuristic_positive")
            self.assertEqual(r.category(rows.get("missing.org")),"not_in_source")
    def test_duplicate_source_unit_ambiguous(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"input.csv"
            p.write_text(",".join(r.COLS)+"\n1,example.org,2,404,text/html,8,2,0\n2,EXAMPLE.ORG,2,200,text/plain,900,0,12\n")
            rows,n,dup=r.read_matches(p,{"example.org"})
            self.assertEqual(dup,1)
            self.assertEqual(r.category(rows["example.org"]),"ambiguous_duplicate")
    @unittest.skipUnless(os.environ.get("AI_INTEGRITY_RETRO_BUNDLE") and os.environ.get("AI_INTEGRITY_RETRO_SOURCE") and os.environ.get("AI_INTEGRITY_FRAME"),"restricted evidence inputs required")
    def test_actual_durable_bundle_readback(self):
        x=v.verify(os.environ["AI_INTEGRITY_RETRO_BUNDLE"],os.environ["AI_INTEGRITY_RETRO_SOURCE"],os.environ["AI_INTEGRITY_FRAME"])
        self.assertEqual(x["source_rows_independently_rechecked"],156)
        self.assertTrue(x["native_head_verified"])
        self.assertEqual(x["actual_current_domains"],0)
