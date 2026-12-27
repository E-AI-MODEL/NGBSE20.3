import unittest
from publisher_robots_policy_review import qualify

class TestQualification(unittest.TestCase):
    def q(self, text, **kw):
        return qualify(text.encode(), ["/docs","/docs.md"], **kw)
    def test_minimum(self):
        self.assertEqual(self.q("User-agent: *\nDisallow:")["wait_seconds"], 3)
    def test_longer_delay(self):
        self.assertEqual(self.q("User-agent: *\nDisallow:\nCrawl-delay: 12")["wait_seconds"], 12)
    def test_multiple_delays(self):
        self.assertEqual(self.q("User-agent: *\nCrawl-delay: 5\nUser-agent: Other\nCrawl-delay: 18")["wait_seconds"], 18)
    def test_ceiling(self):
        self.assertFalse(self.q("User-agent: *\nCrawl-delay: 61")["qualified"])
    def test_bad_values(self):
        for v in ("-1","nan","inf","oops"):
            with self.subTest(v=v):
                self.assertFalse(self.q("User-agent: *\nCrawl-delay: "+v)["qualified"])
    def test_no_wildcard(self):
        self.assertFalse(self.q("User-agent: Other\nDisallow:")["qualified"])
    def test_disallow(self):
        self.assertFalse(self.q("User-agent: *\nDisallow: /docs")["qualified"])
    def test_wildcard_disallow(self):
        self.assertFalse(self.q("User-agent: *\nDisallow: /other/*")["qualified"])
    def test_ai_input(self):
        self.assertFalse(self.q("User-agent: *\nContent-Signal: ai-input=no")["qualified"])
    def test_unknown(self):
        self.assertFalse(self.q("User-agent: *\nMystery: yes")["qualified"])
    def test_unparseable(self):
        self.assertFalse(self.q("User-agent: *\ninvalid")["qualified"])
    def test_invalid_budget(self):
        with self.assertRaises(ValueError):
            self.q("User-agent: *", maximum=61)
    def test_prior_cap(self):
        self.assertFalse(self.q("User-agent: *\nCrawl-delay: 12", maximum=3)["qualified"])

if __name__=="__main__":
    unittest.main()
