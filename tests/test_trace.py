import json,tempfile,unittest
from pathlib import Path
from ngbse import trace, gaps
from ngbse.ledger import Ledger,canonical

T='2026-01-02T03:04:05Z'
def event(eid,stage,*,parents=(),facts=None,status='observed',coverage='complete_projection',event_at=T):
    return {'schema':trace.SCHEMA,'trace_id':'test','event_id':eid,'stage':stage,'status':status,'coverage':coverage,'source_ref':'src-'+eid,'source_version':None,'source_capture_sha256':None,'source_locator':None,'actor':None,'event_at':event_at,'captured_at':T,'parents':list(parents),'facts':facts or {}}
def edge(eid,*,status='observed',relation='transfer',fields=('a',)):
    return {'event_id':eid,'status':status,'relation':relation,'fields':list(fields),'locator':'event-receipt'}
def captures(rows):
    return [(b,trace.digest(b)) for b in (canonical(r).encode() for r in rows)]
class TraceTests(unittest.TestCase):
    def run_trace(self,rows,fields=('a',)):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);p=Path(tmp.name)/'j.sqlite';r=trace.ingest(captures(rows),p,trace_id='test',fields=fields,mode='fixture');return p,r
    def test_graph_join_feedback_and_replay(self):
        rows=[event('verify','verification',parents=[edge('out',relation='feedback')],facts={'a':'two'}),event('out','output',parents=[edge('origin1'),edge('origin2')],facts={'a':'two'}),event('origin2','origin',facts={'a':'two'},event_at='2026-01-01T22:00:00Z'),event('origin1','origin',facts={'a':'one'},event_at=None)]
        p,r=self.run_trace(rows);out={(c['from'],c['to']):c['outcome'] for c in r['comparisons']};self.assertEqual(out,{('origin1','out'):'changed',('origin2','out'):'same',('out','verify'):'not_comparable'});self.assertEqual(len(r['gap_ids']),2);self.assertTrue(all(c['multiple_parents'] for c in r['comparisons'] if c['to']=='out'));s=Ledger(p).read();self.assertFalse(s['state']['claims']);self.assertEqual(trace.verify(captures(rows),Ledger(p),trace_id='test',fields=['a'],mode='fixture',anchor=r['ledger_head']),r);self.assertEqual(trace.ingest(captures(rows),p,trace_id='test',fields=['a'],mode='fixture'),r)
    def test_null_missing_and_refused_are_not_loss(self):
        rows=[event('o','origin',facts={'a':'yes','b':'yes'}),event('r','retrieval',parents=[edge('o',fields=('a','b'))],facts={'a':None}),event('blocked','retrieval',parents=[edge('o',status='declared',fields=('a','b'))],status='refused',coverage='none')];p,r=self.run_trace(rows,('a','b')); outcomes={(c['to'],c['field']):c['outcome'] for c in r['comparisons']};self.assertEqual(outcomes[('r','a')],'explicit_absence_at_receiver');self.assertEqual(outcomes[('r','b')],'not_comparable');self.assertEqual(outcomes[('blocked','a')],'not_comparable');d=gaps.detect(Ledger(p).read());self.assertIn('trace_coverage',{x.type for x in d});self.assertTrue(all('loss' not in x.type for x in d));self.assertFalse(Ledger(p).read()['state']['claims'])
    def test_metadata_not_recorded_no_fabricated_projection(self):
        rows=[event('o','origin',status='not_recorded',coverage='complete_projection'),event('r','retrieval',parents=[edge('o',status='unknown')],facts={'a':'value'})];p,r=self.run_trace(rows);self.assertEqual(r['comparisons'][0]['outcome'],'not_comparable');self.assertFalse(any(o['record']=='o' and o['field'].startswith('trace_projection:') for o in Ledger(p).read()['state']['observations'].values()))
    def test_tampered_capture_or_replay_rejected(self):
        rows=[event('o','origin',facts={'a':'yes'})];p,r=self.run_trace(rows);raw,sha=captures(rows)[0];self.assertRaises(ValueError,trace.verify,[(raw+b' ',sha)],Ledger(p),trace_id='test',fields=['a'],mode='fixture');changed=[event('o','origin',facts={'a':'different'})];self.assertRaises(ValueError,trace.verify,captures(changed),Ledger(p),trace_id='test',fields=['a'],mode='fixture');self.assertRaises(ValueError,trace.ingest,captures(changed),p,trace_id='test',fields=['a'],mode='fixture')
    def test_reject_cycle_dangling_and_implicit_absence(self):
        for rows in ([event('a','handoff',parents=[edge('b')]),event('b','context',parents=[edge('a')])],[event('a','context',parents=[edge('missing')])],[event('o','origin',coverage='partial',facts={'a':None})],[event('o','origin',status='refused',coverage='none',facts={'a':'x'})],[event('o','origin'),event('a','context',parents=[edge('o'),edge('o')])]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):trace.validate(captures(rows),trace_id='test',fields=['a'])
    def test_does_not_infer_transfer_from_adjacency(self):
        p,r=self.run_trace([event('o','origin',facts={'a':'one'}),event('c','context',parents=[edge('o',status='declared')],facts={'a':'two'})]);self.assertEqual(r['comparisons'][0]['reason'],'no_observed_transfer');self.assertNotIn('trace_difference',{g.type for g in gaps.detect(Ledger(p).read())})
    def test_empty_journal_resume(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'j.sqlite';Ledger.create(p);r=trace.ingest(captures([event('o','origin')]),p,trace_id='test',fields=['a'],mode='fixture');self.assertEqual(r['schema'],trace.SCHEMA)
    def test_aggregate_edge_projection_bound(self):
        fields=tuple('f'+str(i) for i in range(32));roots=[event('o'+str(i),'origin') for i in range(130)];joined=event('join','context',parents=[edge(x['event_id'],fields=fields) for x in roots]);self.assertRaises(ValueError,trace.validate,captures(roots+[joined]),trace_id='test',fields=fields)
    def test_exact_status_and_rejection_before_creation(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'invalid.sqlite';rows=[event('o','origin',coverage='partial',facts={'a':None})];self.assertRaises(ValueError,trace.ingest,captures(rows),p,trace_id='test',fields=['a'],mode='fixture');self.assertFalse(p.exists())
    def test_v1_scope_not_reclassified(self):
        with tempfile.TemporaryDirectory() as d:
            j=Ledger.create(Path(d)/'j.sqlite');j.append('run','run_started',{'question':'old','scope':'Offline controlled event capture','max_calls':1,'mode':'fixture'});self.assertEqual(trace.comparisons(j.read()),[]);self.assertEqual(gaps.detect(j.read()),[])
