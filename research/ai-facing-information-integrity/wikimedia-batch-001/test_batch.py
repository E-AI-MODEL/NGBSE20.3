import unittest, copy
from batch import measured, summarize, Limit, has_span, Reader
import pilot
def row():
    return {"name":"Fixture","identifier":1,"version":{"identifier":3},"is_part_of":{"identifier":"enwiki"},"date_modified":"2027-01-01T00:00:00Z","license":[{"identifier":"CC-BY-SA-4.0"}]}
def example():
    a=row()|{"article_body":{"html":'<p>It was founded in 2024 but only during summer.</p><cite>Sample 2024 <a href="https://doi.org/10.1000/test">DOI</a></cite>'}}
    b=row()|{"sections":[{"has_parts":[{"value":"It was founded in 2024."},{"value":"during summer."}]}],"references":[]}
    return a,b
class Test(unittest.TestCase):
    def test_exact_anchor(self):
        a,b=example();r=measured("Fixture",a,b,["founded in 2024","only during summer","not ever present"])
        self.assertEqual(r["anchors"]["html_present"],2)
        self.assertEqual(r["anchors"]["structured_any_contiguous"],1)
        self.assertEqual(r["anchors"]["constraint_html_present"],1)
        self.assertEqual(r["anchors"]["constraint_structured_contiguous"],0)
    def test_doi(self):
        a,b=example();r=measured("Fixture",a,b,[])
        self.assertEqual(r["doi_links_in_html_citations"],1)
        self.assertEqual(r["doi_identifiers_found_in_structured"],0)
        b["references"]=[{"source":{"links":[{"url":"https://doi.org/10.1000/test"}]}}]
        self.assertEqual(measured("Fixture",a,b,[])["doi_identifiers_found_in_structured"],1)
    def test_reference_not_citation(self):
        a,b=example();a["article_body"]["html"]+='<a href="https://doi.org/10.1000/outside">outside</a>'
        self.assertEqual(measured("Fixture",a,b,[])["doi_links_in_html_citations"],1)
    def test_mismatch(self):
        a,b=example();b["version"]["identifier"]+=1
        self.assertEqual(measured("Fixture",a,b,[])["status"],"revision_mismatch")
    def test_word_boundary(self):
        self.assertFalse(has_span("some otherthing","other"))
    def test_all_tokens(self):
        a,b=example();b["sections"]=[{"value":"summer only during"}]
        r=measured("Fixture",a,b,["only during summer"])["anchors"]
        self.assertEqual(r["structured_any_contiguous"],0);self.assertEqual(r["structured_all_tokens"],1)
    def test_summary(self):
        a,b=example();r=measured("Fixture",a,b,["only during summer"])
        s=summarize([{"status":"same_revision","comparison":r},{"status":"revision_mismatch"}],4,2)
        self.assertEqual(s["statuses"],{"same_revision":1,"revision_mismatch":1})
        self.assertEqual(s["citation_and_doi"]["articles_with_doi_identifier_not_located"],1)
    def test_stop(self):
        l=Limit();l.stop.set()
        with self.assertRaises(Exception): l.acquire()
if __name__=="__main__":unittest.main()
