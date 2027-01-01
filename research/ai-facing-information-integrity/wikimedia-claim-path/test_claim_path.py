import unittest, copy
from claim_path import *
E=PANEL['Education'][2][0]
B=PANEL['Bacteria'][2][0]
EX='<p>Categories of education based on the subject include science. <sup class="reference"><a href="#cite_note-example-68">[68]</a></sup></p><ol><li id="cite_note-example-68"><a href="#CITEREFBerry2016">Berry 2016</a><a href="#CITEREFOther2012">Other</a></li></ol><ul><li><cite id="CITEREFBerry2016"><a href="https://doi.org/10.1002/sce.21213">Article</a></cite></li><li id="CITEREFOther2012">Other source</li></ul>'
def structured():
 return {'sections':[{'type':'section','has_parts':[{'type':'paragraph','value':'Categories of education based on the subject include science.','citations':[{'identifier':'cite_note-example-68','text':'[68]'}]}]}],'references':[{'identifier':'cite_note-example-68','text':{'value':'Journal','links':[{'url':'https://doi.org/10.1002/sce.21213'}]}}]}
class TestPaths(unittest.TestCase):
 def test_html_two_hop(self):
  h=html_graph(EX,'Education',E);self.assertTrue(h['specific_work_path']);self.assertEqual(len(h['short_reference_links']),2);self.assertEqual(len(h['direct_paths']),0)
 def test_html_wrong_note(self):
  h=html_graph(EX.replace('href="#CITEREFBerry2016"','href="#CITEREFOther2012"'),'Education',E);self.assertFalse(h['specific_work_path'])
 def test_html_duplicate(self):
  self.assertEqual(html_graph(EX+EX,'Education',E)['status'],'unresolved_paragraph')
 def test_external_fragment_rejected(self):
  self.assertFalse(html_graph(EX.replace('href="#CITEREFBerry2016"','href="https://other.invalid/#CITEREFBerry2016"'),'Education',E)['specific_work_path'])
 def test_exact_ref(self):
  h=html_graph(EX,'Education',E);s=sc_graph(structured(),'Education',E,h);self.assertTrue(s['specific_work_path'])
 def test_unrelated_global_doi(self):
  h=html_graph(EX,'Education',E);b=structured();b['references'][0]['identifier']='another';s=sc_graph(b,'Education',E,h);self.assertTrue(s['explicit_identifier_anywhere']);self.assertFalse(s['specific_work_path']);self.assertEqual(s['resolved_notes'],[])
 def test_same_display_wrong_id(self):
  h=html_graph(EX,'Education',E);b=structured();b['sections'][0]['has_parts'][0]['citations'][0]['identifier']='unrelated';s=sc_graph(b,'Education',E,h);self.assertEqual(s['same_display_label_count'],1);self.assertFalse(s['specific_work_path'])
 def test_missing_reference(self):
  h=html_graph(EX,'Education',E);b=structured();b['references']=[];s=sc_graph(b,'Education',E,h);self.assertEqual(s['same_note_ids'],['cite_note-example-68']);self.assertFalse(s['specific_work_path'])
 def test_duplicate_reference(self):
  h=html_graph(EX,'Education',E);b=structured();b['references']*=2;s=sc_graph(b,'Education',E,h);self.assertFalse(s['specific_work_path'])
 def test_matching_corrected_author(self):
  self.assertEqual(exact_work({'text': E[5]+' Berry Billingsley 2016'},E),'same_object_title_author_year')
 def test_identifier_not_suffix(self):
  self.assertIsNone(exact_work({'text':'10.1002/sce.212130'},E))
 def test_no_cross_unit(self):
  b=structured();b['references']=[{'identifier':'cite_note-example-68','text':{'value':E[5]}},{'identifier':'different','text':{'value':'Berry Billingsley 2016'}}];h=html_graph(EX,'Education',E);s=sc_graph(b,'Education',E,h);self.assertFalse(s['specific_work_path'])
if __name__=='__main__':unittest.main()
