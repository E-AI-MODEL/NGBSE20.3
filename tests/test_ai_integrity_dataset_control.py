import importlib.util
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.request import Request
from urllib.error import HTTPError

P=Path(__file__).resolve().parents[1]/"research/ai-facing-information-integrity"
sys.path.insert(0,str(P))
try: import archive_dataset_control as c
finally:sys.path.remove(str(P))

class Response:
    def __init__(self,status,headers,data):self.status=status;self.headers=headers;self.data=data
    def __enter__(self):return self
    def __exit__(self,*args):pass
    def read(self,n):return self.data[:n]
class RangeTests(unittest.TestCase):
    def test_only_exact_http_range(self):
        reader=c.ShardReader()
        with patch.object(reader.opener,"open",return_value=Response(206,{"Content-Range":f"bytes 0-3/{c.SIZE}"},b"abcd")):
            self.assertEqual(reader.read(4),b"abcd")
        self.assertEqual(reader.bytes_read,4)
        self.assertEqual(reader.range_receipts[0]["start"],0)
        self.assertEqual(reader.tell(),4)
    def test_http200_or_wrong_range_rejected_before_body(self):
        for status,r in [(200,f"bytes 0-3/{c.SIZE}"),(206,f"bytes 1-4/{c.SIZE}")]:
            reader=c.ShardReader()
            with patch.object(reader.opener,"open",return_value=Response(status,{"Content-Range":r},b"abcd")):
                with self.assertRaises(OSError):reader.read(4)
            self.assertEqual(reader.bytes_read,0)
    def test_budgets_and_redirect(self):
        reader=c.ShardReader()
        for n in [-1,c.MAX_READ_BYTES+1]:
            with self.assertRaises(OSError):reader.read(n)
        reader.requests=c.MAX_REQUESTS
        with self.assertRaises(OSError):reader.read(1)
        with self.assertRaises(OSError):
            c.AllowedRedirect().redirect_request(Request(c.URL),None,302,"redirect",{},"https://outside.test/file")
