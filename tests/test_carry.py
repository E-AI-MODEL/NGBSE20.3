import copy,tempfile,unittest
from pathlib import Path
from ngbse import carry, seeds, research
from ngbse.collectors import CollectionResult,FieldObservation
from ngbse.ledger import Ledger,canonical

REV='a'*40
T='2026-01-02T03:04:05Z'
class CarryTests(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.n=0
    def journal(self,fields=('a','b'),*,sid='s',prefix='exp',min_versions=1):
        self.n+=1; l=Ledger.create(Path(self.tmp.name)/f'{self.n}.sqlite');l.append('run','run_started',{'question':'Compare versions','scope':'fixture','max_calls':10,'mode':'fixture'});l.append(sid,'source_registered',{'publisher':'P','reference':'fixture:stable','origin':'stable','kind':'fixture'})
        for f in fields:l.append(prefix+f,'expectation_registered',{'type':'evidence','source_ids':[sid],'record':'r','field':f,'min_versions':min_versions,'purpose':'Evidence for the question'})
        seeds.plan(l);return l
    def attempt(self,l,field,status,*,sid='s',value=None):
        a='attempt:'+field;l.append(a,'attempt_started',{'source_id':sid,'query':canonical(['r',field]),'seed_id':None});
        if value is not None:l.append(a+':obs','observation_recorded',{'attempt_id':a,'record':'r','field':field,'value':value,'version_at':T,'locator':'fixture:capture#'+field})
        l.append(a+':end','attempt_finished',{'attempt_id':a,'status':status})
    def row(self,b,f):return next(r for r in b['rows'] if r['field']==f)
    def test_refusal_no_result_and_unasked(self):
        l=self.journal(('a','b','c'));self.attempt(l,'a','blocked');self.attempt(l,'b','no_result');b=carry.export(l,engine_revision=REV);self.assertEqual(self.row(b,'a')['attempts'][0]['outcome'],'access_or_execution_unresolved');self.assertEqual(self.row(b,'b')['attempts'][0]['outcome'],'completed_query_no_result_not_absence');self.assertEqual(self.row(b,'c')['attempts'],[]);self.assertEqual(b['rows'][0]['field'],'c');self.assertTrue(all(x['weight']==0 for x in b['rows']));self.assertEqual(carry.verify(b,l,expected_engine_revision=REV,expected_origin_head=b["journal_head"]),b)
    def test_anchored_export_survives_append_and_mutant_rejected(self):
        l=self.journal();b=carry.export(l,engine_revision=REV);self.attempt(l,'a','no_result');self.assertEqual(carry.verify(b,l,expected_engine_revision=REV,expected_origin_head=b["journal_head"]),b);m=copy.deepcopy(b);m['rows'][0]['question']='Invented conclusion';m['envelope_sha256']=carry.digest({k:v for k,v in m.items() if k!='envelope_sha256'});self.assertRaises(ValueError,carry.verify,m,l,expected_engine_revision=REV,expected_origin_head=b["journal_head"]);self.assertRaises(ValueError,carry.verify,b,l,expected_engine_revision='b'*40,expected_origin_head=b['journal_head'])
    def test_failure_is_asked_again_after_what_was_never_asked(self):
        old=self.journal();self.attempt(old,'a','rate_limited');b=carry.export(old,engine_revision=REV);new=self.journal(sid='new',prefix='different');calls=[]
        def collector(sid,src,record,field):calls.append(field);return CollectionResult('observed',FieldObservation(sid,record,field,'yes',T,'fixture:capture#'+field))
        result=carry.run_with_carry(b,old,new,collector,expected_engine_revision=REV,expected_origin_head=b["journal_head"],allowed_sources=['new'],max_new_calls=2);self.assertEqual(calls,['b','a']);self.assertEqual(result['carry']['deferred_candidates'],[]);self.assertTrue(any(x['decision']=='current_question_rederived' for x in result['carry']['decisions']));self.assertEqual(carry.verify(b,old,expected_engine_revision=REV,expected_origin_head=b["journal_head"]),b);self.assertFalse(new.read()['state']['claims'])
    def test_partial_not_resolution_and_retry_explicit(self):
        old=self.journal(('a',),min_versions=2);self.attempt(old,'a','partial',value='old');b=carry.export(old,engine_revision=REV);r=self.row(b,'a');self.assertEqual(r['expectation_coverage'][0]['distinct_versions'],1);self.assertFalse(r['expectation_coverage'][0]['met_in_records']);self.assertTrue(r['basis_observations']);new=self.journal(('a',),min_versions=2,prefix='different');calls=[]
        def coll(*args):calls.append(args[-1]);return CollectionResult('no_result')
        carry.run_with_carry(b,old,new,coll,expected_engine_revision=REV,expected_origin_head=b["journal_head"],allow_retry_question_ids=[r['question_id']],allowed_sources=['s'],max_new_calls=1);self.assertEqual(calls,['a'])
    def test_omissions_explicit_and_unmatched_prior_visible(self):
        old=self.journal(('a','b','c'));b=carry.export(old,engine_revision=REV,limit=1);self.assertEqual(b['omitted_by_limit'],2);self.assertEqual(b['total_candidates'],3);new=self.journal(('z',));r=carry.prepare(b,old,new,expected_engine_revision=REV,expected_origin_head=b["journal_head"]);self.assertEqual(r['unmatched_prior_candidate_ids'],[b['rows'][0]['candidate_id']]);self.assertEqual(r['omitted_by_limit'],2);self.assertFalse(r['deferred_candidates'])
    def test_pinned_head_and_run_mode(self):
        old=self.journal(('a',));head=old.read()['head'];b=carry.export(old,engine_revision=REV);self.attempt(old,'a','blocked');latest=old.read()['head']
        self.assertRaises(ValueError,carry.verify,b,old,expected_engine_revision=REV,expected_origin_head=latest)
        self.assertRaises(ValueError,carry.prepare,b,old,old,expected_engine_revision=REV,expected_origin_head=head)
        live=Ledger.create(Path(self.tmp.name)/'live.sqlite');live.append('run','run_started',{'question':'q','scope':'live','max_calls':1,'mode':'live'});before=live.read()['head'];self.assertRaises(ValueError,carry.prepare,b,old,live,expected_engine_revision=REV,expected_origin_head=head);self.assertEqual(live.read()['head'],before)
    def test_deferral_not_lost_when_candidate_limit_omits_action(self):
        old=self.journal(('a','b','c'));self.attempt(old,'a','no_result');b=carry.export(old,engine_revision=REV,limit=1);self.assertNotEqual(b['rows'][0]['field'],'a');new=self.journal(('a',));r=carry.prepare(b,old,new,expected_engine_revision=REV,expected_origin_head=b['journal_head']);self.assertEqual(len(r['deferred_candidates']),1);self.assertEqual(r['decisions'][0]['prior_attempts'][0]['status'],'no_result')
    def test_stale_current_head_refuses_execution(self):
        from ngbse.ledger import ConflictError
        old=self.journal(('a',));b=carry.export(old,engine_revision=REV);new=self.journal(('a',));ad=carry.prepare(b,old,new,expected_engine_revision=REV,expected_origin_head=b['journal_head']);new.append('other','claim_recorded',{'statement':'another hypothesis','type':'hypothesis'});self.assertRaises(ConflictError,research.run,new,lambda *a: self.fail('unexpected call'),allowed_sources=['s'],max_new_calls=1,expected_head=ad['current_head'])
    def test_shared_action_explicit_retry_and_receipt(self):
        old=self.journal(('a',));self.attempt(old,'a','blocked');b=carry.export(old,engine_revision=REV);new=self.journal(('a',));new.append('other-expectation','expectation_registered',{'type':'method','source_ids':['s'],'record':'r','field':'a','min_versions':1,'purpose':'Different question same action'});seeds.plan(new);q=self.row(b,'a')['question_id'];calls=[]
        def coll(*args):calls.append(args[-1]);return CollectionResult('no_result')
        r=carry.run_with_carry(b,old,new,coll,expected_engine_revision=REV,expected_origin_head=b['journal_head'],allow_retry_question_ids=[q],allowed_sources=['s'],max_new_calls=2);self.assertEqual(calls,['a']);self.assertIn('retry_action_authorized_for_question',{d['decision'] for d in r['carry']['decisions']});self.assertIn('shared_retry_action_review_only',{d['decision'] for d in r['carry']['decisions']});self.assertEqual(r['research']['carry_receipt']['envelope_sha256'],b['envelope_sha256']);self.assertEqual(r['research']['carry_receipt']['retry_question_ids'],[q]);self.assertEqual(new.read()['state']['research_loops'][r['research']['loop_id']]['carry_receipt'],r['research']['carry_receipt']);self.assertFalse(any(c['status']=='met_in_records' for c in r['research']['checks']))
    def test_current_scope_still_required(self):
        old=self.journal(('a',));b=carry.export(old,engine_revision=REV);new=self.journal(('a',));r=carry.run_with_carry(b,old,new,lambda *a: self.fail('unexpected execution'),expected_engine_revision=REV,expected_origin_head=b["journal_head"],max_new_calls=1);self.assertEqual(r['research']['attempts'],[])
    def again(self, status, **options):
        """One question that an earlier run put with this outcome; which calls does the next run make?"""
        old = self.journal(('a',)); self.attempt(old, 'a', status, value='true' if status in {'observed', 'partial'} else None)
        b = carry.export(old, engine_revision=REV); new = self.journal(('a',)); calls = []
        def collector(sid, src, record, field):
            calls.append(field)
            return CollectionResult('observed', FieldObservation(sid, record, field, 'false', T, 'fixture:capture#' + field))
        r = carry.run_with_carry(b, old, new, collector, expected_engine_revision=REV, expected_origin_head=b['journal_head'], allowed_sources=['s'], max_new_calls=1, **options)
        return calls, r, new
    def test_same_rule_as_the_sil_pipeline(self):
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'sil-reproduction'))
        import sil_pipeline
        self.assertEqual((carry.FAILED, carry.ANSWERED), (sil_pipeline.FAILED, sil_pipeline.ANSWERED))
        for status in ('rate_limited', 'unreachable', 'blocked', 'error'):
            self.assertEqual(self.again(status)[0], ['a'], status)
        for status in ('observed', 'no_result', 'partial', 'not_configured', 'rejected_scope'):
            self.assertEqual(self.again(status)[0], [], status)
    def test_an_answer_can_be_checked_again_and_the_choice_is_recorded(self):
        # A source can take back what it said. Without a second look the old answer would stand for ever.
        later, earlier = '2999-01-01T00:00:00+00:00', '2000-01-01T00:00:00+00:00'
        calls, r, new = self.again('observed', recheck_before=later)
        self.assertEqual(calls, ['a']); self.assertEqual(r['research']['carry_receipt']['recheck_before'], later)
        self.assertEqual(r['carry']['decisions'][0]['decision'], 'previous_answer_due_for_recheck')
        self.assertEqual([o['value'] for o in new.read()['state']['observations'].values()], ['false'])
        self.assertEqual(self.again('observed', recheck_before=earlier)[0], [])
        self.assertRaises(ValueError, self.again, 'observed', recheck_before='2026-12-25 00:00')
    def test_a_later_failure_does_not_undo_an_answer(self):
        old = self.journal(('a',)); self.attempt(old, 'a', 'no_result')
        old.append('second', 'attempt_started', {'source_id': 's', 'query': canonical(['r', 'a']), 'seed_id': None}); old.append('second:end', 'attempt_finished', {'attempt_id': 'second', 'status': 'unreachable'})
        b = carry.export(old, engine_revision=REV)
        r = carry.prepare(b, old, self.journal(('a',)), expected_engine_revision=REV, expected_origin_head=b['journal_head'])
        self.assertEqual(r['decisions'][0]['decision'], 'previous_action_review_required')
    def test_order_holds_when_an_observation_renews_the_gaps(self):
        # Observing c gives a and b a new gap ID. The failed question must still wait for the one never asked.
        for failed in ('a', 'b', 'c'):
            old = self.journal(('a', 'b', 'c')); self.attempt(old, failed, 'unreachable')
            b = carry.export(old, engine_revision=REV); new = self.journal(('a', 'b', 'c')); calls = []
            def collector(sid, src, record, field):
                calls.append(field)
                return CollectionResult('observed', FieldObservation(sid, record, field, 'x', T, 'fixture:capture#' + field))
            carry.run_with_carry(b, old, new, collector, expected_engine_revision=REV, expected_origin_head=b['journal_head'], allowed_sources=['s'], max_new_calls=3)
            self.assertEqual((calls[-1], sorted(calls)), (failed, ['a', 'b', 'c']))
    def test_between_equal_questions_the_planner_order_decides(self):
        # Carry lists every question, so its own list must not replace evidence-before-coverage by the order of IDs.
        order = ['coverage', 'evidence', 'observability', 'method', 'temporal']
        def journal():
            self.n += 1; l = Ledger.create(Path(self.tmp.name) / f'{self.n}.sqlite')
            l.append('run', 'run_started', {'question': 'q', 'scope': 'fixture', 'max_calls': 10, 'mode': 'fixture'})
            l.append('s', 'source_registered', {'publisher': 'P', 'reference': 'fixture:stable', 'origin': 'stable', 'kind': 'fixture'})
            for t in order: l.append('exp:' + t, 'expectation_registered', {'type': t, 'source_ids': ['s'], 'record': 'r', 'field': t, 'min_versions': 1, 'purpose': 'p'})
            seeds.plan(l); return l
        old, new, calls = journal(), journal(), []
        b = carry.export(old, engine_revision=REV)
        def collector(sid, src, record, field):
            calls.append(field); return CollectionResult('no_result')
        carry.run_with_carry(b, old, new, collector, expected_engine_revision=REV, expected_origin_head=b['journal_head'], allowed_sources=['s'], max_new_calls=5)
        self.assertEqual(calls, ['evidence', 'method', 'observability', 'temporal', 'coverage'])
