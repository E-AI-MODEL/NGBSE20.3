import unittest
from render import checked_focus, badge, FIELDS

class FocusTests(unittest.TestCase):
    def test_scoped_success(self):
        self.assertEqual(checked_focus('artifact_presence',dict(zip(FIELDS,(47426,0,0)))),{'primary':True,'work_done':True})
    def test_support_only(self):
        self.assertEqual(checked_focus('generic_source_structure',dict(zip(FIELDS,(0,0,0)))),{'primary':False,'work_done':False})
    def test_blocked_actual_zero(self):
        self.assertEqual(checked_focus('artifact_presence',dict(zip(FIELDS,(0,0,0)))),{'primary':True,'work_done':False})
    def test_unknown_not_zero(self):
        self.assertEqual(checked_focus('unknown',dict(zip(FIELDS,(None,0,None)))),{'primary':None,'work_done':None})
    def test_qualified_text(self):
        self.assertEqual(checked_focus('artifact_text_risk',dict(zip(FIELDS,(None,7,None)))),{'primary':True,'work_done':True})
    def test_denies_invalid(self):
        for bad in (-1,True,'3'):
            with self.assertRaises(ValueError):checked_focus('artifact_presence',dict(zip(FIELDS,(bad,0,0))))
        with self.assertRaises(ValueError):checked_focus('anything',dict(zip(FIELDS,(0,0,0))))
    def test_badge(self):
        bad=badge({'required':{'met':0,'not_met':2,'unknown':0}},170)
        self.assertIn('focus 0/2',bad);self.assertIn('height="18"',bad);self.assertIn('run 170',bad)
        self.assertIn('focus 1/2?',badge({'required':{'met':1,'not_met':0,'unknown':1}},171))
        self.assertIn('focus 2/2',badge({'required':{'met':2,'not_met':0,'unknown':0}},172))

if __name__=='__main__':unittest.main()
