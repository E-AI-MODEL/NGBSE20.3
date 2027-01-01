import unittest
from audit import measure, doi_located, match_work, normalized, Reader, coin
class Test(unittest.TestCase):
    def base(self):
        return {"name":"Fixture","identifier":1,"version":{"identifier":3},"is_part_of":{"identifier":"enwiki"},"date_modified":"2027-01-01T00:00:00Z","license":[{"identifier":"CC-BY-SA-4.0"}]}
    def sample(self):
        a=self.base()|{"article_body":{"html":'<p><cite about="#mwt1">Smith 2022. A long precise scholarly title. <a href="https://doi.org/10.1000/test">DOI</a>.</cite><span about="#mwt1" class="Z3988" title="ctx_ver=Z39.88-2004&amp;rft.atitle=A+long+precise+scholarly+title&amp;rft.aulast=Smith&amp;rft.date=2022"></span></p>'}}
        b=self.base()|{"sections":[{"type":"section","has_parts":[{"type":"list_item","value":"Smith 2022, A long precise scholarly title."}]}]}
        return a,b
    def test_title_author_year(self):
        a,b=self.sample();r=measure("Fixture",a,b)
        self.assertEqual(r["doi_source_audit"]["counts"],{"source_supported_title_author_year":1})
    def test_retained_doi(self):
        a,b=self.sample();b["references"]=[{"source":{"links":[{"url":"https://doi.org/10.1000/test"}]}}]
        self.assertEqual(measure("Fixture",a,b)["doi_source_audit"]["counts"],{"doi_retained_canonical":1})
    def test_not_located(self):
        a,b=self.sample();b["sections"]=[{"type":"paragraph","value":"different story"}]
        self.assertEqual(measure("Fixture",a,b)["doi_source_audit"]["counts"],{"bibliographic_keys_not_located":1})
    def test_title_only(self):
        a,b=self.sample();b["sections"]=[{"type":"paragraph","value":"A long precise scholarly title"}]
        self.assertEqual(measure("Fixture",a,b)["doi_source_audit"]["counts"],{"title_located_only":1})
    def test_prefix_and_punctuation(self):
        self.assertFalse(doi_located("10.1000/test",["https://doi.org/10.1000/test.xyz"]))
        self.assertTrue(doi_located("10.1000/test",["DOI 10.1000/test. End."]))
    def test_encoded(self):
        self.assertTrue(doi_located("10.1000/test",["https://doi.org/10.1000%2FTEST"]))
    def test_mismatch(self):
        a,b=self.sample();b["version"]["identifier"]=4
        self.assertEqual(measure("Fixture",a,b)["status"],"revision_mismatch")
    def test_multilevel(self):
        a,b=self.sample();b["sections"]=[{"type":"section","has_parts":[{"type":"list","has_parts":[{"type":"list_item","value":"Smith 2022, A long precise scholarly title."}]}]}]
        self.assertEqual(measure("Fixture",a,b)["doi_source_audit"]["counts"],{"source_supported_title_author_year":1})
    def test_non_colocated(self):
        a,b=self.sample();b["sections"]=[{"type":"paragraph","value":"Smith 2022"},{"type":"paragraph","value":"A long precise scholarly title"}]
        self.assertEqual(measure("Fixture",a,b)["doi_source_audit"]["counts"],{"title_located_only":1})
    def test_other_identifier(self):
        a,b=self.sample();a["article_body"]["html"]=a["article_body"]["html"].replace("</cite>",'<a href="https://pubmed.ncbi.nlm.nih.gov/12345678/">PMID</a></cite>')
        b["sections"]=[{"type":"paragraph","value":"PMID 12345678"}]
        self.assertEqual(measure("Fixture",a,b)["doi_source_audit"]["counts"],{"source_supported_alternate_identifier":1})
if __name__=="__main__":unittest.main()
