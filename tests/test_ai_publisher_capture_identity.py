"""Contract tests; not observations or field evidence."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'research'/'ai-facing-information-integrity'))
from publisher_capture_identity import identity,verify
class CaptureIdentityTests(unittest.TestCase):
    def make(self,**other):
        p={'url':'https://example.org/article','media':'text/html','observed_utc':'2026-01-01T00:00:00Z','raw':b'fixed body'}
        p.update(other);return identity(**p)
    def test_equal_content_not_equal_observation(self):
        a,b=self.make(),self.make(observed_utc='2026-01-02T00:00:00Z')
        self.assertEqual(a['content_id'],b['content_id']);self.assertNotEqual(a['capture_id'],b['capture_id'])
        self.assertIsNone(a['publisher_version'])
    def test_opaque_validator_not_version(self):
        a,b=self.make(etag='"opaque"'),self.make(etag='"opaque"',url='https://example.org/other')
        self.assertIsNone(a['publisher_version']);self.assertNotEqual(a['capture_id'],b['capture_id'])
    def test_tamper(self):
        a=self.make();self.assertTrue(verify(a,b'fixed body'))
        for b in (b'fixed typo',b'fixed body!'):
            with self.assertRaises(ValueError):verify(a,b)
        with self.assertRaises(ValueError):verify({**a,'publisher_version':{'revision':'made-up'}},b'fixed body')
    def test_invalid_identity(self):
        for kwargs in ({'url':'https://u:p@example.org/article'}, {'url':'https://example.org/a#x'}, {'observed_utc':'2026-01-01T00:00:00'}, {'raw':b''}, {'publisher_version':'fake'}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):self.make(**kwargs)
if __name__=='__main__':unittest.main()
