import copy
import unittest
from pilot import compare, TITLES, NoRedirect
def row():
    return {"name":TITLES[0],"identifier":50319244,"version":{"identifier":1249907381},"is_part_of":{"identifier":"enwiki"},"date_modified":"2024-10-07T13:20:34Z","license":[{"identifier":"CC-BY-SA-4.0"}]}
def example():
    a=row()|{"article_body":{"html":"<p>Florence Montecascioli Andrew of Gaeta Gregory of San Grisogono</p><p><cite>Bloch 1986</cite><cite>Falkenhausen 1989</cite><cite>Horst 1980</cite><cite>Hüls 1977</cite></p><script>do not count</script>"}}
    b=row()|{"sections":[{"name":"Sources","has_parts":[{"type":"list","has_parts":[{"value":"Falkenhausen 1989"},{"value":"Florence Montecascioli Andrew of Gaeta Gregory of San Grisogono"}]}]}]}
    return a,b
class CompareTests(unittest.TestCase):
    def test_loss(self):
        a,b=example(); r=compare(TITLES[0],a,b)
        self.assertEqual(r["status"],"same_revision")
        self.assertEqual([x["structured_same_leaf"] for x in r["bibliography_keys"]],[False,True,False,False])
        self.assertTrue(all(x["article"] and x["structured"] for x in r["body_anchor_checks"]))
    def test_revision(self):
        a,b=example(); b["version"]["identifier"]+=1
        self.assertEqual(compare(TITLES[0],a,b)["status"],"revision_mismatch")
    def test_date(self):
        a,b=example(); b["date_modified"]="2026-01-01"
        self.assertEqual(compare(TITLES[0],a,b)["status"],"revision_mismatch")
    def test_references_nested(self):
        a,b=example(); b["references"]=[{"source":{"value":"Horst 1980"}}]
        r=compare(TITLES[0],a,b)
        self.assertTrue(r["bibliography_keys"][2]["structured_same_leaf"])
    def test_license(self):
        a,b=example(); b["license"]=[]
        self.assertEqual(compare(TITLES[0],a,b)["status"],"license_unverified")
    def test_missing_body(self):
        a,b=example(); a["article_body"]={}
        self.assertEqual(compare(TITLES[0],a,b)["status"],"missing_body")
    def test_name(self):
        a,b=example(); b["name"]="Different"
        self.assertEqual(compare(TITLES[0],a,b)["status"],"title_mismatch")
    def test_project(self):
        a,b=example(); b["is_part_of"]["identifier"]="frwiki"
        with self.assertRaises(ValueError): compare(TITLES[0],a,b)
    def test_no_redirect(self):
        self.assertIsNone(NoRedirect().redirect_request(None,None,302,"",None,"https://outside.example/"))
if __name__=="__main__":
    unittest.main()
