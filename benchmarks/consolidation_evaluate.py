"""Frozen developmental comparison; not a new held-out or field study.

Run ordinary and native baseline against the exact base checkout via PYTHONPATH;
run improved against the new checkout. All outcomes are fictional fixtures.
"""
import argparse,hashlib,json,time,tempfile
from pathlib import Path
from ngbse.ledger import Ledger,canonical
from ngbse.collectors import CollectionResult,FieldObservation
from ngbse import seeds,research

BASE='bfc7a2e143d97da1e0447cfd7c7be091e4584be5'
PROTOCOL_SHA='0adec1549f050eb0d5c5a9babc7d0859e0e642ecc509b601e4cb5b7b81b5298c'
T='2026-01-02T03:04:05Z'
FIELDS=('a','b','c')

def make(root,tag):
    j=Ledger.create(root/(tag+'.sqlite'));j.append('run','run_started',{'question':'Compare recorded fields','scope':'frozen fictional development case','max_calls':2,'mode':'fixture'});j.append('s','source_registered',{'publisher':'Fictional registry','reference':'fixture:registry','origin':'registry','kind':'fixture'})
    for f in FIELDS:j.append('exp:'+f,'expectation_registered',{'type':'evidence','source_ids':['s'],'record':'record','field':f,'min_versions':1,'purpose':'Evidence for the question'})
    return j

def run_case(case,arm):
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);old=make(root,'old');seeds.plan(old,max_new_calls=0);old.append('prior','attempt_started',{'source_id':'s','query':canonical(['record','a']),'seed_id':None});old.append('prior:end','attempt_finished',{'attempt_id':'prior','status':case['prior_status']});head=old.read()['head'];cur=make(root,'new');calls=[]
        def collector(sid,src,record,field):
            status=case['second_pass'][field];calls.append({'field':field,'status':status});return CollectionResult(status,FieldObservation(sid,record,field,'fictional-'+field,T,'fixture:capture#'+field) if status=='observed' else None)
        start=time.perf_counter()
        if arm=='ordinary':
            # Equal ordinary notes retain exact prior action/status. An explicit
            # reopening takes priority; otherwise unasked fields come first.
            notes=['a'];order=(['a'] if case['explicit_retry'] else [])+[f for f in FIELDS if f not in notes]
            for i,f in enumerate(order[:2]):
                aid='regular:'+str(i);cur.append(aid,'attempt_started',{'source_id':'s','query':canonical(['record',f]),'seed_id':None});res=collector('s',{},'record',f)
                if res.observation is not None:cur.append(aid+':obs','observation_recorded',{'attempt_id':aid,'record':'record','field':f,'value':res.observation.value,'version_at':T,'locator':res.observation.locator})
                cur.append(aid+':end','attempt_finished',{'attempt_id':aid,'status':res.status})
        elif arm=='baseline':
            from ngbse.gaps import detect
            preferred=[g.id for g in detect(cur.read()) if 'exp:a' in g.basis] if case['explicit_retry'] else []
            research.run(cur,collector,allowed_sources=['s'],max_new_calls=2,preferred_gaps=preferred)
        elif arm=='improved':
            from ngbse import carry
            b=carry.export(old,engine_revision=BASE,head=head);ids=[r['question_id'] for r in b['rows'] if r['field']=='a'] if case['explicit_retry'] else []
            carry.run_with_carry(b,old,cur,collector,expected_engine_revision=BASE,expected_origin_head=head,allowed_sources=['s'],max_new_calls=2,allow_retry_question_ids=ids)
        else:raise ValueError('Unknown arm')
        elapsed=time.perf_counter()-start;cur.append('stop','run_stopped',{'reason':'Frozen development pass completed'});s=cur.read();assert cur.read(anchor=s['head'])['head']==s['head'];assert old.read()['head']==head
        vals={o['field'] for o in s['state']['observations'].values()};return {'case':case['id'],'arm':arm,'calls':calls,'seconds':elapsed,'current_calls':len(calls),'prior_calls':1,'repeated_prior_action':sum(x['field']=='a' for x in calls),'requested_fields_observed':len(vals),'observed_fields':sorted(vals),'unresolved_fields':sorted(set(FIELDS)-vals),'access_failures':sum(x['status'] in {'blocked','rate_limited','unreachable','error'} for x in calls),'no_result':sum(x['status']=='no_result' for x in calls),'journal_replay':True,'ledger_head':s['head'],'claims':len(s['state']['claims']),'tokens':0,'external_requests':0,'paid_cost_eur':0}

def main():
    a=argparse.ArgumentParser();a.add_argument('--protocol',type=Path,required=True);a.add_argument('--arm',choices=('ordinary','baseline','improved'),required=True);a.add_argument('--output',type=Path,required=True);args=a.parse_args();raw=args.protocol.read_bytes();assert hashlib.sha256(raw).hexdigest()==PROTOCOL_SHA;protocol=json.loads(raw);rows=[run_case(c,args.arm) for c in protocol['cases']];args.output.write_text(json.dumps({'protocol_sha256':PROTOCOL_SHA,'arm':args.arm,'rows':rows},indent=2)+'\n')
if __name__=='__main__':main()
