"""Weightless, replay-bound cross-run question memory.

An envelope is a local read-only export, never proof or permission. Referenced
journals must remain available. No raw observation or model answer is copied.
Current native gap/seed logic must independently rederive any selected task.
"""
from __future__ import annotations

import hashlib
import re
from .ledger import Ledger, canonical, fresh_state, apply, expectation_records, utc_time
from .gaps import detect
from .seeds import RULE_ORDER, plan

SCHEMA='ngbse-weightless-carry/v1'
SHA=re.compile(r'[0-9a-f]{40}\Z')
# The rule of docs/WEIGHTLESS.md, the same as in the SIL pipeline: a request that failed was not asked, an answer was.
FAILED={'rate_limited','unreachable','blocked','error','budget_exhausted'}
ANSWERED={'observed','no_result','partial'}
ACCESS_FAILURES={'error','rejected_scope','blocked','unreachable','rate_limited','not_configured','pending'}


def require(ok,message):
    if not ok: raise ValueError(message)


def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()


def anchored(ledger, head=None):
    snap=ledger.read(anchor=head)
    if head is None:return snap
    events=snap['events'][:head['count']];state=fresh_state()
    for e in events:apply(state,e['id'],e['kind'],e['payload'])
    return {'events':events,'state':state,'head':head}


def source_identity(s,sid):
    source=s['sources'].get(sid)
    return {k:source[k] for k in ('reference','origin','kind')} if source is not None else None


def expectations(s,seed):
    return [{**{k:v for k,v in x.items() if k!='source_ids'},'sources':sorted((source_identity(s,sid) for sid in x['source_ids']),key=canonical)}
            for k,x in sorted(s['expectations'].items()) if k in seed['basis']]


def identity(s,seed):
    exp=expectations(s,seed);gap=s['gaps'].get(seed['gap_id'],{})
    # Native expected-field questions often include a run-local expectation ID.
    # Explicit semantics, rather than that local ID, bind their cross-run identity.
    return digest({'origin':seed['origin'],'task':seed['task'],'source':source_identity(s,seed['source_id']),
                   'expectations':exp,'gap_type':gap.get('type'),'topic':None if exp else gap.get('topic_key'),
                   'question':None if exp and seed['origin']=='rule' else seed['question'],
                   'expected':None if exp and seed['origin']=='rule' else seed['expected'],
                   'counter':seed['counter_observation'],'record':seed['record'],'field':seed['field'],'query':seed['query']})


def action_key(source, query):
    return None if source is None or query is None else digest({'source':source,'query':query})


def _attempts(s,cid,seed):
    out=[];source=source_identity(s,seed['source_id']);key=action_key(source,seed['query'])
    for aid,a in sorted(s['attempts'].items()):
        explicit=a.get('candidate_id')==cid
        exact=key is not None and key==action_key(source_identity(s,a['source_id']),a['query'])
        if not (explicit or exact):continue
        status=a['status'];covered=[]
        if status in {'observed','partial'}:
            covered=[oid for oid in a['observations'] if (s['observations'][oid]['record'],s['observations'][oid]['field'])==(seed['record'],seed['field'])]
        if status in ACCESS_FAILURES:result='access_or_execution_unresolved'
        elif status=='no_result':result='completed_query_no_result_not_absence'
        elif covered:result='requested_projection_recorded_not_resolution'
        else:result='completed_without_requested_projection'
        out.append({'attempt_id':aid,'source':source_identity(s,a['source_id']),'action_key':key,'status':status,'outcome':result,
                    'association':'candidate' if explicit else 'exact_source_query','matching_observation_ids':covered})
    return out


def _export(snap,revision,limit):
    require(isinstance(revision,str) and SHA.fullmatch(revision),'Declare engine revision (caller assertion)')
    require(type(limit) is int and 1<=limit<=500,'Explicit carry limit 1..500')
    s=snap['state'];require(s['run'] is not None,'No recorded research run')
    current_gaps=detect(snap);active={g.id for g in current_gaps};active_topics={g.topic_key for g in current_gaps};ev={e['id']:e['digest'] for e in snap['events']};rows=[]
    for cid,seed in sorted(s['seed_candidates'].items()):
        gap=s['gaps'].get(seed['gap_id'],{});gs=gap.get('status','unresolved')
        attempts=_attempts(s,cid,seed);exp_refs=[k for k in seed['basis'] if k in s['expectations']]
        exp_status=[]
        for k in exp_refs:
            exp=s['expectations'][k];matches,versions=expectation_records(s,exp);exp_status.append({'expectation_id':k,'recorded_observation_ids':sorted(matches),'distinct_versions':len(versions),'required_versions':exp['min_versions'],'met_in_records':len(versions)>=exp['min_versions']})
        # An absent current gap does not erase the old question. Retain archive
        # status separately. Model-only proposals never gain rule authority.
        lifecycle='open' if ((seed['gap_id'] in active or gap.get('topic_key') in active_topics) and gs in {'open','unresolved'}) or seed['gap_id'] is None else 'historical_review'
        if gs in {'resolved_for_observed_versions','dismissed'}:lifecycle='historical_review'
        refs=sorted(set([cid,*seed['basis'],*([seed['gap_id']] if seed['gap_id'] else []),*(a['attempt_id'] for a in attempts),*(x for a in attempts for x in a['matching_observation_ids']),*(x for item in exp_status for x in item['recorded_observation_ids'])]))
        rows.append({'question_id':identity(s,seed),'candidate_id':cid,'gap_id':seed['gap_id'],'gap_status':gs,
            'lifecycle':lifecycle,'weight':0,'authority':'none','question':seed['question'],'expected':seed['expected'],'counter_observation':seed['counter_observation'],
            'record':seed['record'],'field':seed['field'],'source':source_identity(s,seed['source_id']),'expectations':expectations(s,seed),'task':seed['task'],'query':seed['query'],'action_key':action_key(source_identity(s,seed['source_id']),seed['query']),
            'attempts':attempts,'expectation_coverage':exp_status,'event_refs':[{'id':k,'event_digest':ev[k]} for k in refs],
            'basis_observations':[{'id':k,'source':source_identity(s,s['observations'][k]['source_id']),'record':s['observations'][k]['record'],'field':s['observations'][k]['field'],'version_at':s['observations'][k]['version_at'],'locator':s['observations'][k]['locator'],'value_sha256':digest(s['observations'][k]['value'])} for k in refs if k in s['observations']]})
    rows.sort(key=lambda r:(r['lifecycle']!='open',bool(r['attempts']),r['question_id'],r['candidate_id']))
    # First retain one row per logical question, then additional candidate
    # versions in the remaining budget. All provenance stays in the source journal.
    first=[];extra=[];seen=set()
    for r in rows:
        (extra if r['question_id'] in seen else first).append(r);seen.add(r['question_id'])
    rows=first+extra
    chosen=rows[:limit]
    body={'schema':SCHEMA,'engine_revision_asserted':revision,'journal_head':snap['head'],'run_id':s['run']['id'],'run_mode':s['run']['mode'],'limit':limit,'total_candidates':len(rows),'total_questions':len(seen),'omitted_by_limit':max(0,len(rows)-limit),'omitted_questions':len(seen-{r['question_id'] for r in chosen}),'rows':chosen}
    return {**body,'envelope_sha256':digest(body)}


def export(ledger,*,engine_revision,limit=100,head=None):
    return _export(anchored(ledger,head),engine_revision,limit)


def verify(envelope,ledger,*,expected_engine_revision,expected_origin_head):
    require(isinstance(envelope,dict) and envelope.get('schema')==SCHEMA and envelope.get('engine_revision_asserted')==expected_engine_revision,'Unknown contract or engine revision')
    require(isinstance(expected_origin_head,dict) and set(expected_origin_head)=={'count','digest'} and envelope.get('journal_head')==expected_origin_head,'Carry must match an independently supplied origin checkpoint')
    expected=export(ledger,engine_revision=expected_engine_revision,limit=envelope.get('limit'),head=expected_origin_head)
    require(canonical(envelope)==canonical(expected),'Carry envelope does not match anchored journal replay')
    return expected


def prepare(envelope,original,current,*,expected_engine_revision,expected_origin_head,allow_retry_question_ids=(),recheck_before=None):
    """Only prioritize/defer native current candidates; never invent a new task.

    No new source or query comes from old text. A request that only failed was
    not asked, so it may be asked again, after everything that was never put.
    An answer is not asked again by itself. Sources change, so the caller can
    set recheck_before: answers recorded before that UTC time may be asked anew.
    What was pending or outside the scope waits for an explicit choice.
    Historical questions remain visible; absence of a match is not closure.
    """
    old=verify(envelope,original,expected_engine_revision=expected_engine_revision,expected_origin_head=expected_origin_head);retry=set(allow_retry_question_ids)
    require(original.path!=current.path,'Carry requires separate journals')
    current_run=current.read()['state']['run'];require(current_run is not None and current_run['mode']==old['run_mode'],'Carry cannot cross run modes')
    recheck=None if recheck_before is None else utc_time(recheck_before)
    # Exact operation history is evaluated from the full anchored journal,
    # even when the exported question display is bounded.
    history=anchored(original,expected_origin_head);previous=history['state'];action_history={}
    finished={e['payload']['attempt_id']:utc_time(e['recorded_at']) for e in history['events'] if e['kind']=='attempt_finished'}
    for aid,a in previous['attempts'].items():
        key=action_key(source_identity(previous,a['source_id']),a['query'])
        if key is not None:action_history.setdefault(key,[]).append({'attempt_id':aid,'status':a['status'],'finished_at':finished.get(aid)})
    # Harvest existing rederived candidates at zero call budget.
    plan(current,max_new_calls=0)
    snap=current.read();s=snap['state'];active={g.id:g for g in detect(snap)}
    by_id={};by_action={}
    for row in old['rows']:
        by_id.setdefault(row['question_id'],[]).append(row)
        if row['action_key'] is not None:by_action.setdefault(row['action_key'],[]).append(row)
    eligible={identity(s,seed):action_key(source_identity(s,seed['source_id']),seed['query']) for seed in s['seed_candidates'].values() if seed['origin']=='rule' and seed['task']=='field_lookup' and seed['gap_id'] in active and s['gaps'][seed['gap_id']]['status'] in {'open','unresolved'}}
    require(retry<=eligible.keys(),'Unknown or inactive current retry question')
    authorized_actions={eligible[q] for q in retry}
    deferred=[];preferred=[];fresh=[];again=[];decisions=[];matched=set()
    def planner_order(item):
        # Between equal questions the planner's own order decides, not an ID.
        cid,seed=item;gap=active.get(seed['gap_id'])
        return (RULE_ORDER.get(gap.type,99) if gap else 99,gap.topic_key if gap else '',seed['source_id'] or '',cid)
    for cid,seed in sorted(s['seed_candidates'].items(),key=planner_order):
        if seed['origin']!='rule' or seed['task']!='field_lookup' or seed['gap_id'] not in active or s['gaps'][seed['gap_id']]['status'] not in {'open','unresolved'}:continue
        q=identity(s,seed);a=action_key(source_identity(s,seed['source_id']),seed['query']);same=[r for r in by_id.get(q,[]) if r['lifecycle']=='open'];related=by_action.get(a,[])
        matched.update(r['candidate_id'] for r in same);attempted=action_history.get(a,[])
        # Even with a shared action, never mark another question answered. Only
        # explicit review can permit repeating a prior action on different scope.
        answers=[x['finished_at'] for x in attempted if x['status'] in ANSWERED]
        if attempted and a not in authorized_actions and not answers and all(x['status'] in FAILED for x in attempted):
            again.append(seed['gap_id']);decision='previous_failure_may_be_asked_again'
        elif answers and a not in authorized_actions and recheck is not None and max(answers)<recheck:
            again.append(seed['gap_id']);decision='previous_answer_due_for_recheck'
        elif attempted and a not in authorized_actions:
            deferred.append(cid);decision='previous_action_review_required'
        elif attempted and a in authorized_actions:
            if seed['gap_id'] not in preferred:preferred.append(seed['gap_id'])
            decision='retry_action_authorized_for_question' if q in retry else 'shared_retry_action_review_only'
        elif same:
            if seed['gap_id'] not in preferred:preferred.append(seed['gap_id'])
            decision='current_question_rederived'
        else:
            fresh.append(seed['gap_id']);decision='new_current_question'
        decisions.append({'candidate_id':cid,'question_id':q,'action_key':a,'decision':decision,'prior_candidate_ids':[r['candidate_id'] for r in related],'prior_attempts':attempted})
    authorized_gaps=[seed['gap_id'] for seed in s['seed_candidates'].values() if seed['origin']=='rule' and seed['task']=='field_lookup' and identity(s,seed) in retry and seed['gap_id'] in active]
    preferred=list(dict.fromkeys([*authorized_gaps,*preferred,*fresh,*again]))
    return {'schema':SCHEMA,'origin_head':old['journal_head'],'envelope_sha256':old['envelope_sha256'],'engine_revision_asserted':expected_engine_revision,'retry_question_ids':sorted(retry),'recheck_before':recheck,'current_head':snap['head'],'deferred_candidates':deferred,'preferred_gaps':preferred,'decisions':decisions,
            'unmatched_prior_candidate_ids':[r['candidate_id'] for r in old['rows'] if r['candidate_id'] not in matched],
            'omitted_by_limit':old['omitted_by_limit'],'omitted_questions':old['omitted_questions'],'scope':'Advisory only; no source execution or claim authority. Replay original to recover omitted rows.'}


def run_with_carry(envelope,original,current,collector,*,expected_engine_revision,expected_origin_head,allowed_sources=(),max_new_calls=0,allow_retry_question_ids=(),recheck_before=None):
    advisory=prepare(envelope,original,current,expected_engine_revision=expected_engine_revision,expected_origin_head=expected_origin_head,allow_retry_question_ids=allow_retry_question_ids,recheck_before=recheck_before)
    from .research import run
    receipt={k:advisory[k] for k in ('schema','origin_head','envelope_sha256','engine_revision_asserted','retry_question_ids','current_head','deferred_candidates','preferred_gaps')}
    if advisory['recheck_before'] is not None:receipt['recheck_before']=advisory['recheck_before']
    result=run(current,collector,allowed_sources=allowed_sources,max_new_calls=max_new_calls,preferred_gaps=advisory['preferred_gaps'],deferred_candidates=advisory['deferred_candidates'],expected_head=advisory['current_head'],carry_receipt=receipt)
    return {'carry':advisory,'research':result}
