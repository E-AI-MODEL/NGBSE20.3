import os,sys,unittest
from pathlib import Path
P=Path(__file__).resolve().parents[1]/"research/ai-facing-information-integrity"
sys.path.insert(0,str(P))
try:import archive_unit_audit as a
finally:sys.path.remove(str(P))
class ArchiveUnitTests(unittest.TestCase):
    def test_bytes_codepoints_and_bom_distinct(self):
        m=a.measure("\ufeffé中".encode(),8)
        self.assertEqual((m["octets"],m["codepoints"]), (8,3))
        self.assertTrue(m["reported_equals_octets"]);self.assertFalse(m["reported_equals_codepoints"])
    @unittest.skipUnless(os.environ.get("AI_INTEGRITY_ORIGINAL_ARCHIVE"),"private archive required")
    def test_exact_archive(self):
        d=a.audit(os.environ["AI_INTEGRITY_ORIGINAL_ARCHIVE"]);full=d["counts"]["llms_full_txt"]
        self.assertEqual((full["body_verified"],full["reported_equals_octets"],full["reported_equals_codepoints"],full["body_not_bundled"]),(26,26,3,11))
        self.assertEqual(d["counts"]["llms_txt"]["body_verified"],87)
        self.assertEqual(d["co_observed_pairs"],{"verified/verified":26,"verified/missing":10})
