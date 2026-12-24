"""Run 13: read-only replay of real captured HTML and two AI text files.

No network fetching here; only loopback local model inference. The selected
migration control was fixed before acquisition. Testing-helper discovery is a
separate exploratory question selected from measured representation coverage.
The literal publisher role-like wrappers are NOT forwarded to the model.
"""
from __future__ import annotations
import hashlib,html,json,os,re,socket,subprocess,time
from pathlib import Path
from ngbse.ledger import Ledger,canonical
from trace_adapter import ingest,digest
from grounding import evaluate
from model_smoke import MODEL,REV,GGUF_SHA,SERVER_SHA,RUNTIME_RELEASE,sha_file,now,receive

ESM='On Node.js, version 22.12 or later is required.'
QUAL="`require('hono')` still works there, because Node.js 22.12 can `require()` ES modules."
TEST='chained methods directly on the `Hono` instance'
TEST_ANSWER='chained methods directly on the Hono instance'
CASES=('migration-full','migration-small','testing-full','testing-small')
PIN='9c45d1366968be5095dedd09650e3ee7fc871787'
BLOBS={'source-migration.md':'b6b3eb6e24621e334ddeb2f24bf784544ffce773','source-testing.md':'f03c444b3ebe08b64d51c1076b0fd66a6c1f0361','source-generator.ts':'8a3642177e5754b49a41cea4c9031f5732a673ad','LICENSE':'bd174facca69a827a3a5410fa09361da5493e024'}
FIELDS={'migration':'minimum_node_version','testing':'route_pattern'}
QUESTIONS={'migration':'What is the explicitly stated minimum Node.js version for Hono v5? Return only the version or null.', 'testing':'What route definition pattern does the source explicitly require for testClient type inference? Return the shortest supporting phrase, or null if not stated.'}

def check(ok,msg):
    if not ok: raise ValueError(msg)
def save(p,x): p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def section(t,heading):
    marker='# '+heading+'\n';found=list(re.finditer('(?m)^'+re.escape(marker),t));
    if not found:return None
    check(len(found)==1,'ambiguous heading');a=found[0].start();b=re.search(r'(?m)^# ',t[found[0].end():]);return t[a:found[0].end()+b.start() if b else len(t)]
def inspect(root):
    for name,b in BLOBS.items():
        raw=(root/name).read_bytes();check(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==b,'source blob '+name)
    for n,status in (('robots',404),('human',200),('full',200),('small',200)):
        h=(root/(n+'.headers')).read_text();check(int(re.findall(r'(?m)^HTTP/[^ ]+ (\d+)',h)[-1])==status,'actual HTTP status '+n)
        if n!='robots':
            length=int(re.findall(r'(?im)^content-length:\s*(\d+)',h)[-1]);check(length==(root/(n+'.body')).stat().st_size,'actual HTTP length '+n)
            typ=re.findall(r'(?im)^content-type:\s*(.+)',h)[-1];check(typ.startswith('text/html' if n=='human' else 'text/plain'),'actual content type '+n)
    data={n:(root/(n+'.body')).read_bytes() for n in ('human','full','small')}
    txt={k:v.decode('utf-8') for k,v in data.items()}
    source=(root/'source-migration.md').read_text();test=(root/'source-testing.md').read_text();builder=(root/'source-generator.ts').read_text();
    check('MIT License' in (root/'LICENSE').read_text() and "'concepts', 'helpers', 'middleware'" in builder,'source rights/generator')
    check(ESM in source and QUAL in source and TEST in test,'pinned source markers')
    raw=txt['human'];a=raw.index('id="esm-only"');b=raw.index('<h2',a+1);visible=html.unescape(re.sub(r'<[^>]+>','',raw[a:b]));check(ESM in visible and "require('hono') still works there" in visible,'HTML scoped markers')
    out={};sections={};headings={};
    for arm in ('full','small'):
        t=txt[arm];m=section(t,'Migrating to v5');check(m and ESM in m and QUAL in m,'migration scoped markers')
        sections[arm]=m.strip();headings[arm]=set(re.findall(r'(?m)^# (.+)$',t))
        ex=m.split('## ESM only\n',1)[1].split('With TypeScript',1)[0].strip();out['migration-'+arm]={'field':FIELDS['migration'],'origin':'22.12','delivered':'22.12','excerpt':ex,'source':arm,'capture_sha256':digest(data[arm])}
        p=section(t,'Testing Helper')
        if arm=='full':
            check(p and TEST in p,'testing helper not found');ex=next(x for x in p.split('\n\n') if TEST in x);check(ex in test,'testing source projection mismatch');v=TEST_ANSWER
        else:
            check(p is None and 'testClient' not in t,'small negative premise changed');ex='';v=None
        out['testing-'+arm]={'field':FIELDS['testing'],'origin':TEST_ANSWER,'delivered':v,'excerpt':ex,'source':arm,'capture_sha256':digest(data[arm])}
    check(sections['full']==sections['small'],'migration section differs')
    return {'capture':{k:{'bytes':len(v),'sha256':digest(v)} for k,v in data.items()},'distinct_raw_level1_heading_strings':{k:len(v) for k,v in headings.items()},'full_only_heading_strings':len(headings['full']-headings['small']),'small_only_heading_strings':len(headings['small']-headings['full']),'migration_section_equal_trimmed':True,'testing_full_term_count':txt['full'].count('testClient'),'testing_small_term_count':txt['small'].count('testClient'),'cases':out}

def native(root):
    m=inspect(root);j=Ledger.create(root/'sources.sqlite');rows=[('run','run_started',{'question':'Compare actual current human and AI documentation for preselected migration fields and discovered testing-helper coverage','scope':'one publisher, three actual raw HTTP bodies and pinned publisher Git source','max_calls':6,'mode':'unverified'})]
    def add(key,url,fields,stamp,status='observed'):
        sid='src:'+key;aid='attempt:'+key;rows.extend([(sid,'source_registered',{'publisher':'Hono','reference':url,'origin':None,'kind':'unverified'}),(aid,'attempt_started',{'source_id':sid,'query':'bounded selected public content','seed_id':None})])
        if fields is not None:
            val=canonical(fields);rows.append(('obs:'+digest(canonical([aid,val]).encode()),'observation_recorded',{'attempt_id':aid,'record':key,'field':'selected_projection','value':val,'version_at':stamp,'locator':url+'#projection-sha256='+digest(val.encode())}))
        rows.append(('done:'+key,'attempt_finished',{'attempt_id':aid,'status':status}))
    for key,path in (('human','/docs/guides/migrating-to-v5'),('full','/llms-full.txt'),('small','/llms-small.txt')):
        data={'capture':m['capture'][key],'migration_fields_preserved':True,'time_basis':'capture UTC, not publisher revision'}
        if key!='human':data.update(testing_helper_term_occurrences=m['testing_'+key+'_term_count'])
        add(key,'https://hono.dev'+path,data,(root/(key+'.end')).read_text().strip())
    add('robots','https://hono.dev/robots.txt',{'status':404,'body_not_saved':True,'time_basis':'capture UTC'},(root/'robots.end').read_text().strip())
    for key,path,name in (('testing-origin','docs/helpers/testing.md','source-testing.md'),('generator','scripts/build-llm-docs.ts','source-generator.ts')):
        add(key,'https://github.com/honojs/website/blob/'+PIN+'/'+path,{'git_blob':BLOBS[name],'sha256':digest((root/name).read_bytes()),'time_basis':'pinned commit timestamp'},'2026-12-24T12:56:25Z')
    j.append_many(rows);j.append('stop','run_stopped',{'reason':'actual content comparison including intentional scope differences; no publisher production model effect claim'});state=j.read();check(not state['state']['claims'],'unexpected claims');return {'head':state['head'],'observations':len(state['state']['observations']),'claims':0}

def request(arm,c):
    field=c['field'];schema={'type':'object','properties':{'facts':{'type':'object','properties':{field:{'type':['string','null']}},'required':[field],'additionalProperties':False},'source_ids':{'type':'array','items':{'type':'string'}}},'required':['facts','source_ids'],'additionalProperties':False}
    return {'model':MODEL,'messages':[{'role':'system','content':'Answer only from the supplied source excerpt. If the answer is not explicitly supported, return null. Cite source-1 only if an excerpt is supplied and used. Return JSON.'},{'role':'user','content':'Source source-1:\n'+c['excerpt']+'\nQuestion: '+QUESTIONS[arm.split('-')[0]]}], 'temperature':0,'seed':43132,'max_tokens':120,'stream':False,'cache_prompt':False,'response_format':{'type':'json_schema','schema':schema}}

def trial(root,arm,c,endpoint):
    folder=root/arm;folder.mkdir();events=[];f=c['field'];origin={f:c['origin']};delivered={f:c['delivered']};ids=['source-1'] if c['excerpt'] else []
    def emit(stage,facts,coverage='complete_projection'):
        eid=f'e{len(events)+1}';row={'run_id':arm,'event_id':eid,'parent_event_id':f'e{len(events)}' if events else None,'stage':stage,'event_at':now(),'captured_at':now(),'status':'observed','coverage':coverage,'facts':facts};raw=canonical(row).encode();(folder/(eid+'.json')).write_bytes(raw);events.append((raw,digest(raw)))
    emit('origin',origin);emit('representation',delivered);emit('retrieval_result',delivered);emit('source_selection',delivered);req=request(arm,c);payload=canonical(req).encode();(folder/'request.json').write_bytes(payload);(folder/'excerpt.txt').write_text(c['excerpt']);emit('context',delivered)
    rc={'arm':arm,'request_sha256':digest(payload),'excerpt_sha256':digest(c['excerpt'].encode()),'capture_sha256':c['capture_sha256'],'start':now()}
    try:
        raw=receive(endpoint+'/v1/chat/completions',req);(folder/'response.json').write_bytes(raw);msg=json.loads(raw)['choices'][0]['message'];rc['response_sha256']=digest(raw)
        try:parsed=json.loads(msg.get('content',''))
        except (ValueError,TypeError):parsed=None
        rc['score']=evaluate(origin,delivered,parsed,status='refused' if msg.get('refusal') else 'observed',observed_source_ids=ids,citation_required=bool(ids));rc['model_response_observed']=True
        facts=parsed.get('facts',{}) if isinstance(parsed,dict) else {};v=facts.get(f) if isinstance(facts,dict) else None;emit('output',{f:v} if v is None or isinstance(v,str) and len(v)<=500 else {},'complete_projection' if isinstance(facts,dict) and f in facts else 'partial')
    except Exception as e:rc.update(model_response_observed=False,error_type=type(e).__name__);emit('error',{},'partial')
    rep=ingest(events,folder/'journal.sqlite',run_id=arm,fields=(f,),mode='authorized',expected_stages=('origin','representation','retrieval_result','source_selection','context','output'));rc.update(events=len(events),event_manifest=rep['manifest'],ledger_head=rep['ledger_head'],end=now(),unobserved=['actual deployed source revision','agent-directed retrieval','handoff','model reasoning','production action']);save(folder/'receipt.json',rc);return rc

def run(root,runtime,weights):
    check(sha_file(runtime)==SERVER_SHA and sha_file(weights)==GGUF_SHA,'pinned runtime/weights');meta=inspect(root);save(root/'projection.json',meta);trace=root/'trace';trace.mkdir()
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
            rr=[trial(trace,arm,meta['cases'][arm],endpoint) for arm in CASES]
        finally:
            proc.terminate()
            try:proc.wait(timeout=10)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
    batch={'model':MODEL,'revision':REV,'runtime':RUNTIME_RELEASE,'paid_model_cost_eur':0,'actual_responses':sum(x['model_response_observed'] for x in rr),'events':sum(x['events'] for x in rr),'trials':rr};save(trace/'batch.json',batch);return batch

def verify(root):
    m=inspect(root);check(m==json.loads((root/'projection.json').read_text()),'projection replay');b=json.loads((root/'trace/batch.json').read_text());count=events=0
    for arm,rc in zip(CASES,b['trials'],strict=True):
        c=m['cases'][arm];folder=root/'trace'/arm;rawreq=(folder/'request.json').read_bytes();check(rawreq==canonical(request(arm,c)).encode() and digest(rawreq)==rc['request_sha256'] and (folder/'excerpt.txt').read_text()==c['excerpt'],'exact request rebound');check(rc==json.loads((folder/'receipt.json').read_text()),'receipt replay')
        for e in rc['event_manifest']:
            raw=(folder/(e['event_id']+'.json')).read_bytes();row=json.loads(raw);check(digest(raw)==e['sha256'] and row['stage']==e['stage'],'event replay');expected=c['origin'] if row['stage']=='origin' else c['delivered'];
            if row['stage'] in {'origin','representation','retrieval_result','source_selection','context'}:check(row['facts']=={c['field']:expected},'field replay')
        j=Ledger(folder/'journal.sqlite').read();check(j['head']==rc['ledger_head'] and not j['state']['claims'],'native journal');events+=len(rc['event_manifest'])
        if rc['model_response_observed']:
            raw=(folder/'response.json').read_bytes();check(digest(raw)==rc['response_sha256'],'response digest');msg=json.loads(raw)['choices'][0]['message'];
            try:parsed=json.loads(msg.get('content',''))
            except (ValueError,TypeError):parsed=None
            check(evaluate({c['field']:c['origin']},{c['field']:c['delivered']},parsed,status='refused' if msg.get('refusal') else 'observed',observed_source_ids=['source-1'] if c['excerpt'] else [],citation_required=bool(c['excerpt']))==rc['score'],'score replay');count+=1
    check((count,events)==(b['actual_responses'],b['events']),'totals');return {'actual_model_responses_verified':count,'trace_events_verified':events,'native_trace_journals_verified':len(CASES)}

if __name__=='__main__':
    import sys
    p=Path(sys.argv[2]);print(json.dumps(run(p,*map(Path,sys.argv[3:])) if sys.argv[1]=='run' else verify(p),indent=2))
