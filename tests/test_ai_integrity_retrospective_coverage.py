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
    def test_self_signed_aggregate_tampering_is_rejected(self):
        rows=[{"stratum":s,"historical_source_frame":None,"observations":{y:{"row":None,"status":"not_in_source"} for y in ("2025","2026")}} for s in range(1,11) for _ in range(50)]
        stats={"selected":50,"matched_2025":0,"matched_2026":0,"both":0,"positive_2025":0,"positive_2026":0}
        receipt={"units_assessed":500,"historical_units_matched_any":0,"historical_units_matched_both":0,"native_observations":0,
                 "rank_coherent_with_source_input_both":0,"rank_mismatch_or_missing_source_frame":0,
                 "date_status_counts":{d:{"not_in_source":500} for d in ("analysis_2025-09-02.csv","analysis_2026-08-20.csv")},
                 "paired_status_transitions":{},"strata":{str(s):dict(stats) for s in range(1,11)},
                 "confirmed_findings":0,"field_domains_current":0,"usable_representations":0,"native_claims":0}
        self.assertEqual(v.check_aggregates(rows,receipt),receipt)
        receipt["date_status_counts"]["analysis_2025-09-02.csv"]["not_in_source"]=499
        with self.assertRaisesRegex(ValueError,"aggregate"):v.check_aggregates(rows,receipt)
