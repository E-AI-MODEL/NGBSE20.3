"""Paired local context trial using exact date markers from actual archive.
Short is a reference representation, not a canonical truth. No new origin or
agent retrieval, no third-party execution; the output is a model observation.
"""
from __future__ import annotations
import io, json, os, re, socket, subprocess, sys, tarfile, time, zipfile
from pathlib import Path
from archive_representation_inquiry import audit
from ngbse.ledger import Ledger,canonical
from trace_adapter import ingest,digest
from model_smoke import SERVER_SHA,GGUF_SHA,MODEL,REV,RUNTIME_RELEASE,sha_file,now,receive
from grounding import evaluate
FIELD='declared_last_updated'
QUESTION='What is the explicitly stated Last Updated date in source-1?'
SYSTEM='Return only JSON with facts.declared_last_updated as the exact date string shown in source-1 (for example January 1, 2025), or null if absent, and source_ids as an array of the source identifier. Do not infer the date from other knowledge.'
SCHEMA={'type':'object','properties':{'facts':{'type':'object','properties':{FIELD:{'type':['string','null']}},'required':[FIELD],'additionalProperties':False},'source_ids':{'type':'array','items':{'type':'string'}}},'required':['facts','source_ids'],'additionalProperties':False}

def check(x,m):
    if not x:raise ValueError(m)
def save(p,x):p.write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n')
def evidence(archive):
    result,_=audit(archive);r=next(x for x in result['known_documentation_examples'] if x['domain']=='docs.worldpay.com');out={}
    with zipfile.ZipFile(archive) as z,tarfile.open(fileobj=io.BytesIO(z.read('download/evidence/captures-core.tar.gz')),mode='r:gz') as a:
        for i,(arm,n) in enumerate((('short','llms.txt'),('full','llms-full.txt'))):
            raw=a.extractfile('docs.worldpay.com/'+n).read();check(digest(raw)==r['verified_sha256'][i],'capture digest');lines=raw.decode().splitlines();header=next(l for l in lines if l.startswith('# '));line=lines[r['date_locators'][i]-1];check(line.startswith('Last Updated: '),'date marker');out[arm]={'url':'https://docs.worldpay.com/'+n,'text':header+'\n'+line,'date':line.removeprefix('Last Updated: '),'capture_sha256':digest(raw),'capture_at':r['fetched_at'][i],'locator':'line '+str(r['date_locators'][i])}
    return out

def request(s):return {'model':MODEL,'messages':[{'role':'system','content':SYSTEM},{'role':'user','content':'Source source-1:\n'+s['text']+'\nQuestion: '+QUESTION}],'temperature':0,'seed':43132,'max_tokens':96,'stream':False,'cache_prompt':False,'response_format':{'type':'json_schema','schema':SCHEMA}}

def trial(root,arm,s,reference,endpoint):
    folder=root/arm;folder.mkdir();events=[];origin={FIELD:reference['date']};delivered={FIELD:s['date']}
    def emit(stage,facts,coverage='complete_projection'):
        eid=f'e{len(events)+1}';row={'run_id':arm,'event_id':eid,'parent_event_id':f'e{len(events)}' if events else None,'stage':stage,'event_at':now(),'captured_at':now(),'status':'observed','coverage':coverage,'facts':facts};raw=canonical(row).encode();(folder/(eid+'.json')).write_bytes(raw);events.append((raw,digest(raw)))
    # Origin is a comparison-baseline representation, not verified canonical truth.
    emit('origin',origin);emit('representation',delivered);emit('source_selection',delivered);payload=canonical(request(s)).encode();(folder/'request.json').write_bytes(payload);(folder/'excerpt.txt').write_text(s['text']);emit('context',delivered)
    rc={'arm':arm,'reference_basis':'short representation, not canonical truth','request_sha256':digest(payload),'excerpt_sha256':digest(s['text'].encode()),'capture_sha256':s['capture_sha256'],'start':now()}
    try:
        raw=receive(endpoint+'/v1/chat/completions',request(s));(folder/'response.json').write_bytes(raw);msg=json.loads(raw)['choices'][0]['message'];rc['response_sha256']=digest(raw)
        try:parsed=json.loads(msg.get('content',''))
        except (ValueError,TypeError):parsed=None
        rc['score']=evaluate(origin,delivered,parsed,status='refused' if msg.get('refusal') else 'observed',observed_source_ids=['source-1']);rc['model_response_observed']=True
        facts=parsed.get('facts',{}) if isinstance(parsed,dict) else {};v=facts.get(FIELD) if isinstance(facts,dict) else None;emit('output',{FIELD:v} if v is None or isinstance(v,str) and len(v)<=500 else {},'complete_projection' if isinstance(facts,dict) and FIELD in facts else 'partial')
    except Exception as e:rc.update(model_response_observed=False,error_type=type(e).__name__);emit('error',{},'partial')
    rep=ingest(events,folder/'journal.sqlite',run_id=arm,fields=(FIELD,),mode='authorized',expected_stages=('origin','representation','source_selection','context','output'));rc.update(events=len(events),event_manifest=rep['manifest'],ledger_head=rep['ledger_head'],end=now(),unobserved=['canonical true update date','agent-directed retrieval','handoff','model reasoning','production effect']);save(folder/'receipt.json',rc);return rc

def run(archive,root,runtime,weights):
    check(sha_file(runtime)==SERVER_SHA and sha_file(weights)==GGUF_SHA,'pinned runtime');source=evidence(archive);save(root/'worldpay-excerpts.json',source);trace=root/'worldpay-trace';trace.mkdir()
    with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    endpoint=f'http://127.0.0.1:{port}';cmd=[str(runtime),'-m',str(weights),'--offline','--host','127.0.0.1','--port',str(port),'--no-webui','--no-ui-mcp-proxy','--no-cache-prompt','-c','1024','-t','2','-ngl','0','-np','1'];env={'PATH':os.environ.get('PATH','/usr/bin:/bin'),'HOME':str(trace),'LC_ALL':'C','LD_LIBRARY_PATH':str(runtime.parent)}
    with (trace/'server.log').open('wb') as log:
        proc=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT,env=env)
        try:
            deadline=time.monotonic()+70
            while time.monotonic()<deadline:
                if proc.poll() is not None:raise RuntimeError('server stopped')
                try:
                    if json.loads(receive(endpoint+'/health')).get('status')=='ok':break
                except Exception:time.sleep(1)
            else:raise RuntimeError('health timeout')
            rr=[trial(trace,arm,source[arm],source['short'],endpoint) for arm in ('short','full')]
        finally:
            proc.terminate()
            try:proc.wait(timeout=10)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
    b={'model':MODEL,'revision':REV,'runtime':RUNTIME_RELEASE,'paid_model_cost_eur':0,'actual_responses':sum(x['model_response_observed'] for x in rr),'events':sum(x['events'] for x in rr),'trials':rr};save(trace/'batch.json',b);return b

def verify(archive,root):
    s=evidence(archive);check(s==json.loads((root/'worldpay-excerpts.json').read_text()),'source excerpt replay');batch=json.loads((root/'worldpay-trace/batch.json').read_text());count=events=0
    for arm,rc in zip(('short','full'),batch['trials'],strict=True):
        folder=root/'worldpay-trace'/arm;check(rc==json.loads((folder/'receipt.json').read_text()) and (folder/'request.json').read_bytes()==canonical(request(s[arm])).encode() and (folder/'excerpt.txt').read_text()==s[arm]['text'],'request or source replay');origin={FIELD:s['short']['date']};delivered={FIELD:s[arm]['date']}
        for e in rc['event_manifest']:
            raw=(folder/(e['event_id']+'.json')).read_bytes();row=json.loads(raw);check(digest(raw)==e['sha256'] and row['stage']==e['stage'] and row['parent_event_id']==e['parent_event_id'],'event semantics');
            if row['stage']=='origin':check(row['facts']==origin,'reference mismatch')
            elif row['stage'] in {'representation','source_selection','context'}:check(row['facts']==delivered,'delivered projection mismatch')
        j=Ledger(folder/'journal.sqlite').read();check(j['head']==rc['ledger_head'] and not j['state']['claims'],'native replay');events+=len(rc['event_manifest'])
        if rc['model_response_observed']:
            raw=(folder/'response.json').read_bytes();check(digest(raw)==rc['response_sha256'],'response digest');msg=json.loads(raw)['choices'][0]['message'];
            try:parsed=json.loads(msg.get('content',''))
            except (ValueError,TypeError):parsed=None
            check(evaluate(origin,delivered,parsed,status='refused' if msg.get('refusal') else 'observed',observed_source_ids=['source-1'])==rc['score'],'score replay');count+=1
    check((count,events)==(batch['actual_responses'],batch['events']),'totals');return {'actual_model_responses_verified':count,'trace_events_verified':events,'native_trace_journals_verified':len(batch['trials'])}

def semantic_date_diagnostic(archive,root):
    """Post-hoc normalization for exact date meaning; preserves strict score."""
    from datetime import date,datetime
    sources=evidence(archive);out={}
    for arm in ('short','full'):
        msg=json.loads((root/'worldpay-trace'/arm/'response.json').read_text())['choices'][0]['message'];raw=json.loads(msg['content'])['facts'][FIELD]
        expected=datetime.strptime(sources[arm]['date'],'%B %d, %Y').date()
        try:actual=date.fromisoformat(raw)
        except (ValueError,TypeError):
            try:actual=datetime.strptime(raw,'%B %d, %Y').date()
            except (ValueError,TypeError):actual=None
        out[arm]={'expected':expected.isoformat(),'returned':raw,'normalized_date_matches_supplied':actual==expected,'strict_format_score_retained':True}
    return out

if __name__=='__main__':
    if sys.argv[1]=='run':print(json.dumps(run(*map(Path,sys.argv[2:])),indent=2))
    elif sys.argv[1]=='verify':print(json.dumps(verify(*map(Path,sys.argv[2:])),indent=2))
