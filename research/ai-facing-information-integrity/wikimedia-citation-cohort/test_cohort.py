import copy, unittest
from cohort import *
ENTRY={'project':'enwiki','title':'Example'}
BASE={'name':'Example','identifier':1,'is_part_of':{'identifier':'enwiki'},'version':{'identifier':123},'date_modified':'2026-01-01','license':[{'identifier':'CC-BY-SA-4.0'}]}
HTML='<p>One claim <sup class="reference"><a href="#cite_note-1">[1]</a></sup></p><p>Another claim <sup class="reference"><a href="#cite_note-2">[2]</a></sup></p><ol><li id="cite_note-1"><a href="#CITEREFTarget2020">Target</a></li><li id="cite_note-2"><a href="https://doi.org/10.1234/second">Study</a></li></ol><cite id="CITEREFTarget2020"><a href="https://doi.org/10.1234/first">Work</a></cite>'
B={'sections':[{'type':'section','has_parts':[{'type':'paragraph','value':'One claim','citations':[{'identifier':'cite_note-1','text':'[1]'}]},{'type':'paragraph','value':'Another claim','citations':[{'identifier':'cite_note-2','text':'[2]'}]}]}],'references':[{'identifier':'cite_note-1','text':{'value':'Target'}},{'identifier':'cite_note-2','text':{'links':[{'url':'https://doi.org/10.1234/second'}]}}]}
def run(a=HTML,b=B):
    return compare(ENTRY,BASE|{'article_body':{'html':a}},BASE|b)
class TestCohort(unittest.TestCase):
    def test_direct_and_indirect(self):
        r=run();self.assertEqual(r['edges']['direct']['specific_doi_at_reference'],1);self.assertEqual(r['edges']['indirect']['specific_doi_not_located'],1)
    def test_indirect_recovery(self):
        b=copy.deepcopy(B);b['references'][0]['text']['value']='10.1234/first';self.assertEqual(run(b=b)['edges']['indirect']['specific_doi_at_reference'],1)
    def test_global_not_local(self):
        b=copy.deepcopy(B);b['references'][1]['text']['value']='10.1234/first';self.assertEqual(run(b=b)['edges']['indirect']['specific_doi_elsewhere'],1)
    def test_suffix(self):
        b=copy.deepcopy(B);b['references'][0]['text']['value']='10.1234/first-long';self.assertEqual(run(b=b)['edges']['indirect']['specific_doi_not_located'],1)
    def test_wrong_marker(self):
        b=copy.deepcopy(B);b['sections'][0]['has_parts'][0]['citations'][0]['identifier']='cite_note-2';self.assertEqual(run(b=b)['edges']['indirect']['marker_identifier_not_located'],1)
    def test_missing_reference(self):
        b=copy.deepcopy(B);b['references'].pop(0);self.assertEqual(run(b=b)['edges']['indirect']['reference_not_located'],1)
    def test_ambiguous_ref(self):
        b=copy.deepcopy(B);b['references'].append(b['references'][0]);self.assertEqual(run(b=b)['edges']['indirect']['reference_ambiguous'],1)
    def test_duplicate_paragraph(self):
        b=copy.deepcopy(B);b['sections'][0]['has_parts'].append(b['sections'][0]['has_parts'][0]);self.assertEqual(run(b=b)['edges']['indirect']['ambiguous_paragraph'],1)
    def test_mismatch_paragraph(self):
        b=copy.deepcopy(B);b['sections'][0]['has_parts'][0]['value']='Changed claim';self.assertEqual(run(b=b)['edges']['indirect']['paragraph_not_exactly_aligned'],1)
    def test_host_rejected(self):
        self.assertNotIn('indirect',run(HTML.replace('href="#CITEREFTarget2020"','href="https://example.org/#CITEREFTarget2020"'))['edges'])
    def test_revision(self):
        b=copy.deepcopy(B);b['version']={'identifier':124};self.assertNotEqual(run(b=b)['status'],'same_revision')
    def test_language_gate(self):
        b=copy.deepcopy(B);b['is_part_of']={'identifier':'frwiki'};self.assertNotEqual(run(b=b)['status'],'same_revision')
    def test_french_same_revision(self):
        a=BASE|{'is_part_of':{'identifier':'frwiki'},'article_body':{'html':HTML}};b=BASE|B|{'is_part_of':{'identifier':'frwiki'}}
        self.assertEqual(compare(ENTRY|{'project':'frwiki'},a,b)['status'],'same_revision')
if __name__=='__main__':unittest.main()
