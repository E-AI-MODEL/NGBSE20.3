import gzip,hashlib,importlib.util,unittest
from pathlib import Path
P=Path(__file__).resolve().parents[1]/"research/ai-facing-information-integrity/archive_boundary.py"
s=importlib.util.spec_from_file_location("archive_boundary",P)
m=importlib.util.module_from_spec(s);s.loader.exec_module(m)

TARGET="https://example.test/guide"
AT="2025-10-16T19:21:09Z"
def make(body, marker=None):
    http=b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: "+str(len(body)).encode()+b"\r\n\r\n"+body
    fields=["WARC/1.1","WARC-Type: response","WARC-Target-URI: "+TARGET,"WARC-Date: "+AT,"Content-Length: "+str(len(http)),"WARC-Block-Digest: "+m.sha1(http),"WARC-Payload-Digest: "+m.sha1(body)]
    if marker is not None:fields.append("WARC-Truncated: "+marker)
    return gzip.compress("\r\n".join(fields).encode()+b"\r\n\r\n"+http+b"\r\n\r\n",mtime=0)
def inspect(data,**kw):
    args=dict(expected_sha256=hashlib.sha256(data).hexdigest(),release="CC-MAIN-2025-43",expected_target=TARGET,expected_capture_at=AT)|kw
    return m.assess(data,**args)
class BoundaryTests(unittest.TestCase):
    def test_digest_valid_cutoff_is_not_publisher_loss(self):
        r=inspect(make(b"Open at 10:00. ","length"))
        self.assertTrue(r["warc_payload_digest_verified"])
        self.assertEqual(r["archive_boundary_status"],"archive_incomplete")
        self.assertFalse(r["absence_attribution_allowed"])
    def test_unflagged_is_not_proof_of_complete(self):
        r=inspect(make(b"Open at 10:00. Weekdays only."),index_truncated=False)
        self.assertEqual(r["archive_boundary_status"],"unknown_origin_completeness")
        self.assertFalse(r["field_completeness_established"])
    def test_index_flag_or_size_boundary(self):
        self.assertEqual(inspect(make(b"only partial"),index_truncated=True)["archive_boundary_status"],"archive_incomplete")
        self.assertEqual(inspect(make(b"x"*m.CAP_OLD),release="CC-MAIN-2024-43")["archive_boundary_status"],"suspected_incomplete")
        self.assertEqual(inspect(make(b"x"*m.CAP_NEW))["archive_boundary_status"],"suspected_incomplete")
    def test_reject_wrong_digest_or_identity(self):
        data=make(b"valid")
        for kw in ({"expected_sha256":"0"*64},{"expected_target":"https://other.test/guide"},{"index_truncated":"false"}):
            with self.assertRaises(ValueError): inspect(data,**kw)
    def test_no_header_values_exported(self):
        r=inspect(make(b"known data"))
        self.assertNotIn("target",r)
        self.assertNotIn("body",r)
