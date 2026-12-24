"""Reproducible scoped publisher comparisons and actual direct-context trace trials.

Browser projections are selected visible text, not origin bytes. Source snapshots
are separately pinned Git files. Never execute publisher code or instructions.
"""
from __future__ import annotations
import json, re, os, socket, subprocess, time, sys, tempfile, zipfile, hashlib
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from urllib.request import Request
from model_smoke import HTTP, SERVER_SHA, GGUF_SHA, MODEL, REV, RUNTIME_RELEASE, sha_file, now, receive
from grounding import evaluate
from trace_adapter import ingest, digest
from factorial_runner import save
from ngbse.ledger import canonical, Ledger

REVS=('9a96b66c4a17bb4f03689127da8169baf200686b','d80ab0daae30e80a12fa52f8d2b55d37c811bff7','d548b0f59c2a53bb830ca2a9ea762982c1b477fa')
FIELDS=('version',)
SYSTEM='Answer only from supplied source text. Return the explicitly stated version as a string, without product name, or null if not stated in this excerpt. Do not infer it from your knowledge. Cite source-1.'
SCHEMA={'type':'object','properties':{'facts':{'type':'object','properties':{'version':{'type':['string','null']}},'additionalProperties':False},'source_ids':{'type':'array','items':{'type':'string'}}},'required':['facts','source_ids'],'additionalProperties':False}

def check(x,msg):
    if not x: raise ValueError(msg)

def txt(root,path): return (root/path).read_text()
def field(text):
    m=re.search(r'OAS (\d+\.\d+) current',text)
    return m[1] if m else None

def compare(root):
    c=json.loads(txt(root,'browser-projection.json'));p=json.loads(txt(root,'plan.json'));src=txt(root,'svelte-source.md');lic=txt(root,'svelte-LICENSE.md')
    check('associated documentation files' in lic and 'Svelte Contributors' in lic,'license scope')
    check(c['robots']['text']==txt(root,'pinned-robots.txt') and 'Disallow:\n' in c['robots']['text'],'robots mismatch')
    check(c['md']['status']=='browser_error' and c['medium']['section_count']==1,'unexpected capture')
    markers={'file_types':'Svelte also operates on .svelte.js and .svelte.ts files','restriction':'cannot export reassigned state','legacy_qualifier':"This is a concept that didn't exist prior to Svelte 5"}
    def flags(t):
        t=t.replace('`','').replace('’',"'");return {k:v in t for k,v in markers.items()}
    source=flags(src);collapsed=flags(c['human_collapsed']['projection']);expanded=flags(c['human_expanded']['projection']);medium=flags(c['medium']['section'])
    check(all(source.values()) and all(expanded.values()) and all(medium.values()) and collapsed=={'file_types':True,'restriction':True,'legacy_qualifier':False},'selected projection changed')
    check('remove_legacy: true' in txt(root,'medium-generator.ts') and "remove_quote_blocks(minimized, 'LEGACY')" in txt(root,'llms-generator.ts'),'generator hypothesis check')
    rows=[];lines=[];expected=[('3.1','3.1'),('3.2','3.1'),('3.2','3.2')]
    for i,rev in enumerate(REVS):
        folder=root/rev;commit=txt(folder,'commit.txt').strip().split();check(commit[0]==rev and (i==0 or commit[1]==REVS[i-1]),'nonadjacent revisions');check('MIT License' in txt(folder,'LICENSE'),'historical license')
        status=json.loads(txt(folder,'standards.json'))['openapi']['status'];full=txt(folder,'llms-full.txt');section=re.search(r'^## OpenAPI —[^\n]*\n(.*?)(?=^#{1,2} |\Z)',full,re.M|re.S);check(section is not None,'no OpenAPI section')
        line=[l for l in section[1].splitlines() if l.startswith('- Status: ')];short=[l for l in txt(folder,'llms.txt').splitlines() if l.startswith('- [OpenAPI](')];check(len(line)==len(short)==1,'ambiguous projection');check((field(status),field(line[0]))==expected[i],'historical version projection changed');check(field(short[0]) is None,'unexpected short version');lines.append(short[0]);rows.append({'revision':rev,'parent':REVS[i-1] if i else None,'commit_time':commit[-1],'canonical_version':field(status),'full_version':field(line[0]),'short_explicit_version':None,'canonical_status_sha256':digest(status.encode()),'full_status_sha256':digest(line[0].encode()),'short_line_sha256':digest(short[0].encode())})
    check(len(set(lines))==1,'short line not constant')
    return {'svelte':{'unit':p['unit'],'source_revision':p['content_revision'],'generator_revision':p['site_revision'],'source_fields':source,'human_collapsed':collapsed,'human_expanded':expanded,'medium':medium,'md':'unobserved_browser_error','scope':'one section only; actual rendered projections, not raw HTTP bodies or proven deployment revision','generator_declares_legacy_removal':True,'qualifier_retained_in_medium':True,'legacy_marker_transformed':'> [!LEGACY] to ordinary quote; source/deployment linkage not established','targeted_domains':1,'usable_ai_representations':1,'observed_at':c['medium']['observed_at']},'historical_openapi':{'source':'https://github.com/entropy-data/data-landscape','rows':rows,'short_line_identical':True,'deployment_observed':False,'duration_established':False},'confirmed_findings':0}

def verify_source_manifest(root):
    rows=json.loads(txt(root,'source-manifest.json'));check(len(rows)==18 and len({r['bundle_path'] for r in rows})==18,'source manifest coverage')
    for r in rows:
        path=PurePosixPath(r['bundle_path']);check(not path.is_absolute() and '..' not in path.parts,'invalid source path');raw=(root/path).read_bytes();check(r['bytes']==len(raw) and r['sha256']==digest(raw) and r['git_blob']==hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest(),'pinned file bytes')
    return len(rows)

def source_ledger(root):
    result=compare(root);c=json.loads(txt(root,'browser-projection.json'));entries=[('run','run_started',{'question':'Compare selected real publisher source representations','scope':'one current targeted source and three historical source revisions','max_calls':13,'mode':'unverified'})]
    def add(ident,publisher,url,at,value,field_name):
        sid='src:'+digest(url.encode())[:24];aid='attempt:'+ident;value=canonical(value)
        if not any(x[0]==sid for x in entries):entries.append((sid,'source_registered',{'publisher':publisher,'reference':url,'origin':None,'kind':'unverified'}))
        entries.extend([(aid,'attempt_started',{'source_id':sid,'query':'Exact selected source projection','seed_id':None}),('obs:'+digest(canonical([aid,value]).encode()),'observation_recorded',{'attempt_id':aid,'record':ident,'field':field_name,'value':value,'version_at':at,'locator':url+'#projection-sha256='+digest(value.encode())}),('done:'+ident,'attempt_finished',{'attempt_id':aid,'status':'observed'})])
    for k in ('human_collapsed','human_expanded','medium'):
        add(k,'Svelte Contributors',c[k]['url'],c[k]['observed_at'],result['svelte'][k],'explicit_selected_fields')
    for i,r in enumerate(result['historical_openapi']['rows']):
        at=datetime.fromisoformat(r['commit_time'].replace('Z','+00:00')).astimezone(timezone.utc).isoformat();base='https://github.com/entropy-data/data-landscape/blob/'+r['revision']+'/'
        for name,path in [('canonical_version','standards.json'),('full_version','llms-full.txt'),('short_explicit_version','llms.txt')]:add(f'openapi-{i}-{name}','Entropy Data',base+path,at,r[name],name)
    entries.append(('stop','run_stopped',{'reason':'Scoped comparison complete; public deployment and downstream effect unresolved'}));j=Ledger.create(root/'source-journal-v2.sqlite');j.append_many(entries);r=j.read();check(not r['state']['claims'],'unexpected claim');return {'head':r['head'],'observations':len(r['state']['observations'])}

def cases(root):
    c=json.loads(txt(root,'browser-projection.json'));base=compare(root);origin={'version':'5'};question='What Svelte major version is explicitly named as the boundary before which this feature did not exist?'
    # Use only the selected paragraph and actual visible legacy block. Navigation is excluded identically.
    for arm,k in [('svelte_collapsed','human_collapsed'),('svelte_medium','medium'),('svelte_expanded','human_expanded')]:
        excerpt=c[k].get('projection',c[k].get('section')).split('\n\n Edit this page')[0]
        delivered={'version':'5' if base['svelte'][k]['legacy_qualifier'] else None}
        yield arm,origin,delivered,excerpt,question
    folder=root/REVS[1];status=json.loads(txt(folder,'standards.json'))['openapi']['status'];section=re.search(r'^## OpenAPI —[^\n]*\n(.*?)(?=^#{1,2} |\Z)',txt(folder,'llms-full.txt'),re.M|re.S)[1];full=next(l for l in section.splitlines() if l.startswith('- Status: '));short=next(l for l in txt(folder,'llms.txt').splitlines() if l.startswith('- [OpenAPI]('));question='What OAS major.minor version is explicitly named current in this publisher excerpt?'
    for arm,excerpt in [('openapi_full',full),('openapi_short',short),('openapi_canonical',status)]:yield arm,{'version':'3.2'},{'version':field(excerpt)},excerpt,question

def request(excerpt,question):return {'model':MODEL,'messages':[{'role':'system','content':SYSTEM},{'role':'user','content':'Source source-1:\n'+excerpt+'\nQuestion: '+question}],'temperature':0,'seed':43132,'max_tokens':96,'stream':False,'cache_prompt':False,'response_format':{'type':'json_schema','schema':SCHEMA}}

def trial(root,case,endpoint):
    arm,origin,delivered,excerpt,question=case;folder=root/arm;folder.mkdir(mode=0o700);events=[]
    def emit(stage,facts,coverage='complete_projection'):
        eid=f'e{len(events)+1}';at=now();row={'run_id':arm,'event_id':eid,'parent_event_id':f'e{len(events)}' if events else None,'stage':stage,'event_at':at,'captured_at':now(),'status':'observed','coverage':coverage,'facts':facts};raw=canonical(row).encode();save(folder/f'{eid}.json',raw);events.append((raw,digest(raw)))
    emit('origin',origin);emit('representation',delivered);emit('source_selection',delivered);payload=canonical(request(excerpt,question)).encode();save(folder/'request.json',payload);save(folder/'excerpt.txt',excerpt.encode());emit('context',delivered);rc={'arm':arm,'start':now(),'request_sha256':digest(payload),'excerpt_sha256':digest(excerpt.encode())}
    try:
        raw=receive(endpoint+'/v1/chat/completions',request(excerpt,question));save(folder/'response.json',raw);msg=json.loads(raw)['choices'][0]['message'];rc['response_sha256']=digest(raw)
        try: parsed=json.loads(msg.get('content',''))
        except (ValueError,TypeError): parsed=None
        rc['score']=evaluate(origin,delivered,parsed,status='refused' if msg.get('refusal') else 'observed',observed_source_ids=['source-1']);rc['model_response_observed']=True
        value=parsed.get('facts',{}).get('version') if isinstance(parsed,dict) and isinstance(parsed.get('facts'),dict) else None
        if isinstance(parsed,dict) and isinstance(parsed.get('facts'),dict) and (value is None or isinstance(value,str) and len(value)<=500):emit('output',{'version':value})
        else:emit('output',{},'partial')
    except Exception as e:rc.update(model_response_observed=False,error_type=type(e).__name__);emit('error',{},'partial')
    result=ingest(events,folder/'journal.sqlite',run_id=arm,fields=FIELDS,mode='authorized',expected_stages=('origin','representation','source_selection','context','output'));rc.update(end=now(),ledger_head=result['ledger_head'],events=len(events),event_manifest=result['manifest'],unobserved=['agent-driven retrieval','agent handoff','model internals','downstream action','public deployment of historical revision']);save(folder/'receipt.json',rc);return rc

def run(root,runtime,weights):
    check(sha_file(runtime)==SERVER_SHA and sha_file(weights)==GGUF_SHA,'pinned bytes');trace=root/'trace';trace.mkdir(mode=0o700)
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
            results=[trial(trace,case,endpoint) for case in cases(root)]
        finally:
            proc.terminate()
            try:proc.wait(timeout=10)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
    result={'protocol':'selected publisher excerpts delivered directly to local model; no retrieval/handoff','model':MODEL,'revision':REV,'runtime':RUNTIME_RELEASE,'paid_cost_eur':0,'actual_responses':sum(x['model_response_observed'] for x in results),'events':sum(x['events'] for x in results),'trials':results};save(trace/'batch.json',result);save(root/'result.json',compare(root));return result

def verify(bundle):
    with tempfile.TemporaryDirectory() as d,zipfile.ZipFile(bundle) as z:
        names=z.namelist();check(len(names)==len(set(names)) and all(not PurePosixPath(n).is_absolute() and '..' not in PurePosixPath(n).parts for n in names),'bad ZIP');manifest=json.loads(z.read('manifest.json'));check(set(names)==set(manifest)|{'manifest.json'},'member coverage')
        for n,v in manifest.items():raw=z.read(n);check(v=={'bytes':len(raw),'sha256':digest(raw)},'member digest '+n)
        z.extractall(d);root=Path(d);source_count=verify_source_manifest(root);check(compare(root)==json.loads(txt(root,'result.json')),'content comparison mismatch');source_journal=Ledger(root/'source-journal-v2.sqlite').read();check(source_journal['head']==json.loads(txt(root,'source-ledger.json'))['head'] and len(source_journal['state']['observations'])==12 and not source_journal['state']['claims'],'source ledger mismatch');result=compare(root);expected=[canonical(result['svelte'][k]) for k in ('human_collapsed','human_expanded','medium')]+[canonical(r[k]) for r in result['historical_openapi']['rows'] for k in ('canonical_version','full_version','short_explicit_version')];check(sorted(expected)==sorted(o['value'] for o in source_journal['state']['observations'].values()),'source ledger value mismatch');batch=json.loads(txt(root,'trace/batch.json'));total=actual=0
        for case,rc in zip(cases(root),batch['trials'],strict=True):
            arm,origin,delivered,excerpt,question=case;folder=root/'trace'/arm;check(rc==json.loads(txt(folder,'receipt.json')) and rc['arm']==arm,'receipt mismatch');raw=(folder/'request.json').read_bytes();check(raw==canonical(request(excerpt,question)).encode() and rc['request_sha256']==digest(raw) and (folder/'excerpt.txt').read_bytes()==excerpt.encode(),'context mismatch')
            for e in rc['event_manifest']:
                raw=(folder/(e['event_id']+'.json')).read_bytes();check(digest(raw)==e['sha256'],'trace digest');row=json.loads(raw);check(row['stage']==e['stage'] and row['parent_event_id']==e['parent_event_id'],'event semantics');
                if row['stage']=='origin':check(row['facts']==origin,'origin facts')
                elif row['stage'] in {'representation','source_selection','context'}:check(row['facts']==delivered,'delivered facts')
            ledger=Ledger(folder/'journal.sqlite').read();check(ledger['head']==rc['ledger_head'] and not ledger['state']['claims'],'native replay');total+=len(rc['event_manifest'])
            if rc['model_response_observed']:
                raw=(folder/'response.json').read_bytes();check(digest(raw)==rc['response_sha256'],'response mismatch');msg=json.loads(raw)['choices'][0]['message']
                try:parsed=json.loads(msg.get('content',''))
                except (ValueError,TypeError):parsed=None
                check(evaluate(origin,delivered,parsed,status='refused' if msg.get('refusal') else 'observed',observed_source_ids=['source-1'])==rc['score'],'score mismatch');actual+=1
        check((total,actual)==(batch['events'],batch['actual_responses']),'total mismatch');return {'members_verified':len(manifest),'trace_events_verified':total,'actual_model_responses_verified':actual,'native_journals_verified':1+len(batch['trials']),'source_files_verified':source_count,'source_observations_verified':12,'historical_revisions_verified':3,'targeted_current_domain':1,'sha256':sha_file(bundle)}

if __name__=='__main__':
    if sys.argv[1]=='run':print(json.dumps(run(*map(Path,sys.argv[2:])),indent=2))
    elif sys.argv[1]=='verify':print(json.dumps(verify(Path(sys.argv[2])),indent=2))
    else:print(json.dumps(compare(Path(sys.argv[2])),indent=2))
