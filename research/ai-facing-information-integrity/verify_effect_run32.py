"""Independent readback verification of the preregistered observed local responses. No model invocation."""
import json,hashlib,sys,re
from pathlib import Path
from ngbse.ledger import Ledger
from trace_adapter import ingest,digest
def need(x,m):
    if not x:raise ValueError(m)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_bytes())
root=Path(sys.argv[1]);plan=load(root/'current_publisher_batch_run32_plan.json')['controlled_trial'];res=load(root/'effect/result.json')
source=root/'prior-usage-source';q='Writing or refining a prompt is not enough by itself.'
texts={k:(source/k).read_text('utf-8') for k in ('short','full','levels')};texts['no_context']=''
for k in ('short','full','levels'):need(sha(source/k)==plan['source_hashes'][k],'source hash')
need(q in json.loads(texts['levels'])['levels'][3]['definition'],'canonical')
need(q not in texts['short'] and q in texts['full'],'actual representation difference')
need(res['model_sha256']==plan['model_sha256'] and res['runtime_sha256']==plan['runtime_sha256'],'runtime identity')
need([x['arm'] for x in res['trials']]==plan['arms'],'registered arms')
expected={'origin','representation','context','handoff_sent','handoff_received','retrieval_request','retrieval_result','tool_call','output','action'}
rows=[]
for t in res['trials']:
    arm=t['arm'];d=root/'effect'/arm;request=load(d/'request.json')
    need(sha(d/'request.json')==t['request_sha256'],'request hash')
    need(request['model']==plan['model'] and request['messages']==[{'role':'system','content':plan['system']},{'role':'user','content':'SOURCE:\n'+texts[arm]+'\n\nQUESTION:\n'+plan['question']}],'exact supplied context and same question')
    need(request['temperature']==0 and request['seed']==plan['settings']['seed'] and request['max_tokens']==120 and request['cache_prompt'] is False and 'tools' not in request,'fixed settings, no offered tools')
    need(t['model_response_observed'] and sha(d/'response.json')==t['response_sha256'],'response digest')
    raw=load(d/'response.json');content=raw['choices'][0]['message']['content'];p=json.loads(content)
    v=p.get('verdict');quote=p.get('evidence');vvalid=v in ('YES','NO','NOT STATED')
    exact=bool(isinstance(quote,str) and quote and len(quote)<=500 and quote in texts[arm])
    scores=t['score'];need(scores['valid_json_verdict']==vvalid and scores['verdict']==(v if vvalid else None) and scores['canonical_correct']==(v=='NO') and scores['contradiction']==(v=='YES') and scores['uncertainty']==(v=='NOT STATED') and scores['exact_nonempty_quote_in_context']==exact and scores['qualifying_sentence_supplied']==(q in texts[arm]),'independent preregistered score')
    l=Ledger(d/'journal.sqlite').read();need(l['head']==t['ledger_head'],'native journal replay')
    found=set()
    for e in t['event_manifest']:
        file=d/(e['event_id']+'.json');need(sha(file)==e['sha256'],'trace event hash');obj=load(file);need(obj['stage']==e['stage'],'trace stage');found.add(obj['stage'])
    # Original result's missing_telemetry lookup used a nonexistent key.
    # Preserve it untouched, explicitly recompute missing coverage from the registered expected stages.
    rows.append({'arm':arm,'canonical_correct':scores['canonical_correct'],'registered_verdict':scores['verdict'],'registered_schema_valid':vvalid,'qualifier_supplied':scores['qualifying_sentence_supplied'],'exact_nonempty_quote_in_context':exact,'ledger_events':l['head']['count'],'captured_trace_events':len(t['event_manifest']),'unreported_expected_stages':sorted(expected-found),'prompt_tokens':raw['usage']['prompt_tokens'],'output_tokens':raw['usage']['completion_tokens'],'cached_prompt_tokens':raw['usage']['prompt_tokens_details']['cached_tokens'],'finish_reason':raw['choices'][0]['finish_reason']})
# Posthoc semantic reading: preserve formal invalid status; exact captured text establishes the output utterance, not the source fact.
full=load(root/'effect/full/response.json')['choices'][0]['message']['content'];j=json.loads(full)
posthoc={'full_wrong_schema':('verdict' not in j and j.get('verbal')=='Yes'),'full_text_contradicts_canonical_qualification':bool(re.search(r'writing or refining a prompt by itself is sufficient to qualify the work as Level 3',j.get('explanation',''),re.I)),'note':'Posthoc semantic reading is separate from unchanged preregistered schema score; local utterance is behavior only. Three samples, one model, no real-world action or causal/in-general conclusion.'}
need(all(x['finish_reason']=='stop' and x['prompt_tokens']<plan['settings']['context_tokens'] and x['cached_prompt_tokens']==0 for x in rows),'complete request budget, no reported prompt cache')
out={'actual_model_responses':len(rows),'model_requests':res['model_requests'],'canonical_correct_count':sum(x['canonical_correct'] for x in rows),'registered_valid_schema_count':sum(x['registered_schema_valid'] for x in rows),'total_trace_events':sum(x['captured_trace_events'] for x in rows),'total_native_ledger_events':sum(x['ledger_events'] for x in rows),'rows':rows,'posthoc':posthoc,'coverage_correction':'Original run32 effect result preserved. The missing_telemetry key was incorrectly read from adapter; actual unreported_expected_stages now reconstructed from stored trace manifest and expected stages. No retrieval or tools offered; internal receipt/processing not observable; no external action.'}
print(json.dumps(out,indent=2,sort_keys=True))
