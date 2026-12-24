import os
import importlib.util
import json
from pathlib import Path
import sys
import unittest

P=Path(__file__).resolve().parents[1]/"research/ai-facing-information-integrity"
sys.path.insert(0,str(P))
try:
    import pipeline
    import frame_admission
finally:sys.path.remove(str(P))

class ManifestTests(unittest.TestCase):
    def manifest(self):
        def row(host):
            return dict(domain=host,sample="broad",url=f"https://{host}/llms.txt",retrieved_at="2026-01-01T10:00:00Z",
                    representation="llms_txt",status="no_result",sha256=None,path=None,version_at=None)
        return dict(schema=1,mode="archive",authorization_ref="synthetic manifest validation only",terms_reviewed=True,
                    audit_repaired=True,selection_ref="mock frame",entries=[row("a.example.org"),row("example.org")])
    def test_self_declaration_insufficient(self):
        with self.assertRaisesRegex(ValueError,"pinned domain admission"):pipeline.check_manifest(self.manifest())
    def test_group_by_registrable_unit_without_changing_host(self):
        class FixtureAdmission:
            canonical=staticmethod(lambda s:s.lower())
            provenance={"fixture":True}
            def domain_unit(self,host,sample):return "example.org"
        m=pipeline.check_manifest(self.manifest(),admission=FixtureAdmission())
        self.assertEqual({x["domain_unit"] for x in m["entries"]},{"example.org"})
        self.assertEqual({x["domain"] for x in m["entries"]},{"example.org","a.example.org"})
    @unittest.skipUnless(os.environ.get("AI_INTEGRITY_PSL") and os.environ.get("AI_INTEGRITY_FRAME"),"private frozen inputs needed")
    def test_actual_frame_admission_only(self):
        a=frame_admission.Admission(os.environ["AI_INTEGRITY_PSL"],os.environ["AI_INTEGRITY_FRAME"])
        unit=next(iter(a.selected))
        self.assertEqual(a.domain_unit(unit,"broad"),unit)
        with self.assertRaises(ValueError):a.domain_unit("example.test","broad")
        self.assertEqual(len(a.selected),100000)
