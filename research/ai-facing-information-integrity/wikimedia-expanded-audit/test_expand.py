import unittest, json
from expand import *
class Test(unittest.TestCase):
    def base(self):
        return {"name":"Fixture","identifier":1,"version":{"identifier":3},"is_part_of":{"identifier":"enwiki"},"date_modified":"2027-01-01T00:00:00Z","license":[{"identifier":"CC-BY-SA-4.0"}]}
    def sample(self,metadata=True):
        dm={"parts":[{"template":{"target":{"wt":"Cite journal"},"params":{"title":{"wt":"The historical evolution of complex educational social institutions"},"last":{"wt":"Smith"},"year":{"wt":"2022"}}}}]}
        attr=html_escape(json.dumps(dm)) if metadata else "{}"
        a=self.base()|{"article_body":{"html":f'<p><span about="#mwt1" data-mw="{attr}"></span><cite about="#mwt1">Smith 2022. The historical evolution of complex educational social institutions. <a href="https://doi.org/10.1000/test">DOI</a>.</cite></p>'}}
        b=self.base()|{"sections":[{"type":"section","has_parts":[{"type":"list_item","value":"Smith 2022, The historical evolution of complex educational social institutions."}]}]}
        return a,b
    def test_template_fallback(self):
        a,b=self.sample();r=measure({"title":"Fixture","page":1,"revision":3},a,b)
        self.assertEqual(r["strict"],{"insufficient_bibliographic_metadata":1})
        self.assertEqual(r["enhanced"],{"source_supported_title_author_year":1})
    def test_fuzzy(self):
        c={"title":"the long historical development evolution of complex educational social institutions","author":"smith","year":"2022"}
        self.assertTrue(fuzzy_title_match(c,"smith 2022 the long historical development evolution of complex educational societal institutions"))
    def test_fuzzy_false_author(self):
        c={"title":"the long historical development evolution of complex educational social institutions","author":"smith","year":"2022"}
        self.assertFalse(fuzzy_title_match(c,"jones 2022 the long historical development evolution of complex educational social institutions"))
    def test_short_title(self):
        c={"title":"education theory","author":"smith","year":"2022"}
        self.assertFalse(fuzzy_title_match(c,"smith 2022 education theory"))
    def test_doi_encoding(self):
        self.assertTrue(doi_in_joined("10.1000/test","https://doi.org/10.1000/test\n"))
        self.assertFalse(doi_in_joined("10.1000/test","https://doi.org/10.1000/test.xyz"))
    def test_revision(self):
        a,b=self.sample();b["version"]["identifier"]=4
        self.assertEqual(measure({"title":"Fixture","page":1,"revision":3},a,b)["status"],"revision_mismatch")
    def test_changed_prior(self):
        a,b=self.sample();r=measure({"title":"Fixture","page":1,"revision":2},a,b);self.assertFalse(r["matches_prior_revision"])
    def test_no_title_if_malformed_template(self):
        self.assertEqual(template_metadata('xxx'),[])
    def test_controls(self):
        a,b=self.sample();b["references"]=[{"source":{"links":[{"url":"https://doi.org/10.1000/test"}]}}]
        r=measure({"title":"Fixture","page":1,"revision":3},a,b);self.assertEqual(r["enhanced"],{"doi_retained_canonical":1})
def html_escape(s):
    import html
    return html.escape(s,quote=True)
if __name__=="__main__":unittest.main()
