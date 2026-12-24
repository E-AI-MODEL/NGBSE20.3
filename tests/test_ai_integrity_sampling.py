import importlib.util
import hashlib
from pathlib import Path
import unittest

P=Path(__file__).resolve().parents[1]/"research/ai-facing-information-integrity"
spec=importlib.util.spec_from_file_location("sampling",P/"sampling.py")
s=importlib.util.module_from_spec(spec); spec.loader.exec_module(s)
RULES=b"""// ===BEGIN ICANN DOMAINS===
com
org
uk
co.uk
cn
com.cn
*.ck
!www.ck
// ===END ICANN DOMAINS===
// ===BEGIN PRIVATE DOMAINS===
github.io
// ===END PRIVATE DOMAINS===
"""
# Include the underlying registry suffix for testing ICANN-only policy.
RULES=RULES.replace(b"org\n",b"org\nio\n")
class SamplingTests(unittest.TestCase):
    def setUp(self):
        self.rules=s.SuffixRules(RULES,hashlib.sha256(RULES).hexdigest())
    def test_domain_and_site_units(self):
        self.assertEqual(self.rules.registrable("WWW.Example.Co.UK."),"example.co.uk")
        self.assertEqual(self.rules.registrable("tenant.github.io"),"github.io")
        self.assertEqual(self.rules.registrable("tenant.github.io",private=True),"tenant.github.io")
        self.assertIsNone(self.rules.registrable("co.uk"))
        self.assertIsNone(self.rules.registrable("example.unknown"))
    def test_wildcard_exceptions_and_idna(self):
        for v,w in [("b.test.ck","b.test.ck"),("test.ck",None),("www.www.ck","www.ck"),
                    ("faß.com","xn--fa-hia.com"),("www.食狮.com.cn","xn--85x722f.com.cn")]:
            self.assertEqual(self.rules.registrable(v),w)
        for v in ("127.0.0.1","https://example.com",".example.com","bad_thing.com"):
            self.assertIsNone(self.rules.registrable(v))
    def test_digest_and_structure(self):
        with self.assertRaises(ValueError):s.SuffixRules(RULES,"0"*64)
        bad=RULES.replace(b"// ===END PRIVATE DOMAINS===\n",b"")
        with self.assertRaises(ValueError):s.SuffixRules(bad,hashlib.sha256(bad).hexdigest())
    def test_selection_reproducible_collapses_across_strata(self):
        rows=[(1,"a.com"),(2,"www.a.com"),(3,"b.com"),(4,"c.com"),
              (5,"x.a.com"),(6,"d.com"),(7,"e.com"),(8,"f.com")]
        args=dict(frame_size=8,strata=2,per_stratum=2,seed="frozen-fixture")
        a=s.select_ranked(rows,self.rules,**args)
        b=s.select_ranked(reversed(rows),self.rules,**args)
        self.assertEqual(a,b)
        self.assertEqual(a["eligible_by_stratum"],[3,3])
        self.assertEqual(a["exclusions"],{"duplicate_domain_unit":2})
        self.assertEqual(len({x["domain"] for x in a["selected"]}),4)
    def test_incomplete_or_insufficient_fails(self):
        for rows, size in [([(1,"a.com")],2), ([(1,"a.com"),(2,"a.com")],2), ([(1,"a.com"),(1,"b.com")],2)]:
            with self.assertRaises(ValueError):
                s.select_ranked(rows,self.rules,frame_size=size,strata=2,per_stratum=1,seed="predeclared")
