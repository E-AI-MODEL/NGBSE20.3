"""One actual scoped publisher/connector comparison; no source code execution.
Connector metadata is a receipt, not raw origin HTTP, and browser text is a
selected projection. This is not a measurement of Astro's MCP service.
"""
from __future__ import annotations
import hashlib, json, os, re, socket, subprocess, sys, tempfile, time, zipfile
from pathlib import Path, PurePosixPath
from ngbse.ledger import Ledger, canonical
from trace_adapter import ingest, digest
from model_smoke import SERVER_SHA, GGUF_SHA, MODEL, REV, RUNTIME_RELEASE, sha_file, now, receive
from grounding import evaluate

CURRENT='ebc639ee5894122ce5c7e9ea96daed64a48e5f29'
BEFORE='f0d7917c0ea9c39c3bcfe402e2a358d8cdf78e70'
AFTER='21214cc3e10e2df4340250b8b67c24f4b132b7d1'
FIELDS=('config_file','build_time_config_file','adapter_required')
ORIGIN={'config_file':'src/live.config.ts','build_time_config_file':'src/content.config.ts','adapter_required':'yes'}
QUESTION='According to this excerpt, which config file is used for live collections, which config file is used for build-time collections, and is an adapter required for on-demand rendering of live collection data?'
SCHEMA={'type':'object','properties':{'facts':{'type':'object','properties':{k:{'type':['string','null']} for k in FIELDS},'additionalProperties':False},'source_ids':{'type':'array','items':{'type':'string'}}},'required':['facts','source_ids'],'additionalProperties':False}
SYSTEM='Answer only from provided source data. Return exact file paths as strings and adapter_required as "yes" or "no". If not explicitly stated return null. Cite source-1.'

def check(x,msg):
    if not x:raise ValueError(msg)

def load(root,p):return json.loads((root/p).read_text())
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def source(root,rev,path):return (root/rev/path.replace('/','__')).read_text()
def extract(t):
    t=re.sub(r'\[([^\]]+)\]\([^)]*\)',r'\1',t).replace('`','').replace('**','')
    m=re.search(r'Configuration file: Use (src/live\.config\.ts) instead of (src/content\.config\.ts)',t)
    return {'config_file':m[1] if m else None,'build_time_config_file':m[2] if m else None,'adapter_required':'yes' if 'must have an adapter configured for on-demand rendering' in t else None}

def excerpts(root):
    orig=source(root,CURRENT,'src/content/docs/en/guides/content-collections.mdx');start=orig.index('\n## Live content collections\n')+1;end=orig.index('\nEach individual collection configures:',start)
    return {'publisher_git':orig[start:end].strip(),'browser':'\n'.join(load(root,'browser-projection.json')['rows']),'connector':load(root,'firecrawl-projection.json')['selected_section']}

def compare(root):
    members=load(root,'source-manifest.json');check(len(members)==10 and len({x['bundle_path'] for x in members})==10,'source count')
    for r in members:
        raw=(root/r['bundle_path']).read_bytes();check(r['bytes']==len(raw) and r['sha256']==digest(raw) and r['git_blob']==hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest(),'source digest')
    for rev in (CURRENT,BEFORE,AFTER):check('MIT License' in source(root,rev,'LICENSE') and 'associated documentation files' in source(root,rev,'LICENSE'),'license')
    h=load(root,'history-meta.json');check(h['after_parent']==BEFORE and h['after']==AFTER and not h['plugin_after_present'],'history')
    b=source(root,BEFORE,'astro.config.ts');a=source(root,AFTER,'astro.config.ts');check('starlightPluginLlmsTxt()' in b and 'starlightPluginLlmsTxt' not in a,'generation config')
    check('starlight-llms-txt' in source(root,BEFORE,'config/plugins/llms-txt.ts'),'plugin source')
    old=source(root,BEFORE,'src/content/docs/en/guides/build-with-ai.mdx');new=source(root,AFTER,'src/content/docs/en/guides/build-with-ai.mdx');check('## Context files' in old and '## Context files' not in new and 'Astro Docs MCP Server' in new,'guide change')
    current=source(root,CURRENT,'src/content/docs/en/guides/build-with-ai.mdx');check('https://mcp.docs.astro.build/mcp' in current and 'kapa.ai' in current,'current declared alternative')
    br=load(root,'browser-projection.json');fc=load(root,'firecrawl-projection.json');route=load(root,'channel-observation.json');budget=load(root,'credit-receipt.json');p=load(root,'plan.json')
    check(br['robots']['projection']=='User-agent: *\nAllow: /','robots observed');check(fc['receipt']['statusCode']==200 and fc['receipt']['markdownSource']=='html-conversion' and fc['receipt']['sourceURL']==p['human_url'] and fc['receipt']['url']==p['human_url'],'connector receipt');check(route['status_code']==404 and route['retry'] is False,'static observed status')
    check(budget['reported_call_credits']==fc['receipt']['creditsUsed'] and budget['planned_credit_cap']==p['max_existing_credits'] and budget['reported_call_credits']>budget['planned_credit_cap'],'budget deviation preserved')
    fields={k:extract(t) for k,t in excerpts(root).items()};check(all(v==ORIGIN for v in fields.values()),'selected comparison changed')
    return {'unit':p['unit'],'publisher_revision':CURRENT,'historical_before':BEFORE,'historical_after':AFTER,'historical_generator_removal':True,'current_static_route_404':True,'full_static_route_unmeasured':True,'current_mcp_content_unmeasured':True,'connector_kind':'html-conversion (provider receipt)','fields':fields,'selected_qualifiers_retained':True,'new_current_domain_observed':1,'new_connector_representation_observed':1,'targeted_count_admitted':False,'admission_reason':'credit expectation exceeded and connector-derived output is separate from publisher-origin target representation','actual_connector_credits':budget['reported_call_credits'],'planned_credits':p['max_existing_credits'],'no_additional_paid_obligation':True,'confirmed_harmful_loss':0,'raw_origin_http_body_observed':False,'selected_excerpt_only':True,'deployment_identity_proven':False}

def source_ledger(root,result):
    entries=[('run','run_started',{'question':'Compare selected Astro information across documented channels and actual connector projection','scope':'one licensed scoped current section + adjacent publisher Git revisions','max_calls':7,'mode':'unverified'})]
    def add(ident,url,value,at,basis):
        value={'projection':value,'time_basis':basis}
        sid='src:'+digest(url.encode())[:24];aid='attempt:'+ident;v=canonical(value)
        if not any(row[0]==sid for row in entries):entries.append((sid,'source_registered',{'publisher':'withastro or observed connector as recorded','reference':url,'origin':None,'kind':'unverified'}))
        entries.extend([(aid,'attempt_started',{'source_id':sid,'query':'selected source projection; no production impact inference','seed_id':None}),('obs:'+digest(canonical([aid,v]).encode()),'observation_recorded',{'attempt_id':aid,'record':ident,'field':'selected_projection','value':v,'version_at':at,'locator':url+'#projection-sha256='+digest(v.encode())}),('done:'+ident,'attempt_finished',{'attempt_id':aid,'status':'observed'})])
    base='https://github.com/withastro/docs/blob/'
    add('git-source',base+CURRENT+'/src/content/docs/en/guides/content-collections.mdx',result['fields']['publisher_git'],load(root,'history-meta.json')['commit_times_utc'][CURRENT],'pinned Git revision committer timestamp')
    add('browser',load(root,'browser-projection.json')['url'],result['fields']['browser'],load(root,'browser-projection.json')['observed_at'],'observed projection timestamp; not origin page revision')
    add('connector',load(root,'firecrawl-projection.json')['url'],{'provider':'Firecrawl','fields':result['fields']['connector'],'status':200},load(root,'firecrawl-projection.json')['observed_at'],'observer timestamp of connector projection; not origin page revision')
    add('static-route',load(root,'channel-observation.json')['url'],{'status':404,'scope':'one observed browser request'},load(root,'channel-observation.json')['register_created_at'],'registration timestamp of approximate-time receipt; not HTTP event time')
    add('prior-generator',base+BEFORE+'/astro.config.ts',{'generator_present':True},load(root,'history-meta.json')['commit_times_utc'][BEFORE],'pinned Git revision committer timestamp');add('after-generator',base+AFTER+'/astro.config.ts',{'generator_present':False},load(root,'history-meta.json')['commit_times_utc'][AFTER],'pinned Git revision committer timestamp')
    entries.append(('stop','run_stopped',{'reason':'Scoped comparison complete; separate current MCP and broad gate unresolved; credit bound exceeded'}));j=Ledger.create(root/'source-journal-v2.sqlite');j.append_many(entries);r=j.read();check(not r['state']['claims'],'unexpected claim');return {'head':r['head'],'observations':len(r['state']['observations'])}

def request(excerpt):return {'model':MODEL,'messages':[{'role':'system','content':SYSTEM},{'role':'user','content':'Source source-1:\n'+excerpt+'\nQuestion: '+QUESTION}],'temperature':0,'seed':43132,'max_tokens':128,'stream':False,'cache_prompt':False,'response_format':{'type':'json_schema','schema':SCHEMA}}

def trial(root,arm,excerpt,endpoint):
    folder=root/arm;folder.mkdir();events=[];delivered=extract(excerpt)
    def emit(stage,facts,coverage='complete_projection'):
        eid=f'e{len(events)+1}';row={'run_id':arm,'event_id':eid,'parent_event_id':f'e{len(events)}' if events else None,'stage':stage,'event_at':now(),'captured_at':now(),'status':'observed','coverage':coverage,'facts':facts};raw=canonical(row).encode();(folder/(eid+'.json')).write_bytes(raw);events.append((raw,digest(raw)))
    # These are observed local import/selection steps. No model-directed retrieval or handoff.
    emit('origin',ORIGIN);emit('representation',delivered);emit('source_selection',delivered);payload=canonical(request(excerpt)).encode();(folder/'request.json').write_bytes(payload);(folder/'excerpt.txt').write_text(excerpt);emit('context',delivered)
    rc={'arm':arm,'request_sha256':digest(payload),'excerpt_sha256':digest(excerpt.encode()),'started_at':now()}
    try:
        raw=receive(endpoint+'/v1/chat/completions',request(excerpt));(folder/'response.json').write_bytes(raw);msg=json.loads(raw)['choices'][0]['message'];rc['response_sha256']=digest(raw)
        try:parsed=json.loads(msg.get('content',''))
        except (ValueError,TypeError):parsed=None
        rc['score']=evaluate(ORIGIN,delivered,parsed,status='refused' if msg.get('refusal') else 'observed',observed_source_ids=['source-1']);rc['model_response_observed']=True
        facts=parsed.get('facts',{}) if isinstance(parsed,dict) else {};valid=isinstance(facts,dict) and set(facts)<=set(FIELDS) and all(v is None or isinstance(v,str) and len(v)<=500 for v in facts.values());emit('output',facts if valid else {},'complete_projection' if valid else 'partial')
    except Exception as e:rc.update(model_response_observed=False,error_type=type(e).__name__);emit('error',{},'partial')
    rep=ingest(events,folder/'journal.sqlite',run_id=arm,fields=FIELDS,mode='authorized',expected_stages=('origin','representation','source_selection','context','output'));rc.update(events=len(events),event_manifest=rep['manifest'],ledger_head=rep['ledger_head'],ended_at=now(),unobserved=['agent-driven retrieval','agent handoff','model internals','downstream action','publisher MCP result']);save(folder/'receipt.json',rc);return rc

def run(root,runtime,weights):
    check(sha_file(runtime)==SERVER_SHA and sha_file(weights)==GGUF_SHA,'pinned model/runtime');result=compare(root);save(root/'result.json',result);save(root/'source-ledger.json',source_ledger(root,result));trace=root/'trace';trace.mkdir()
    with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    endpoint=f'http://127.0.0.1:{port}';cmd=[str(runtime),'-m',str(weights),'--offline','--host','127.0.0.1','--port',str(port),'--no-webui','--no-ui-mcp-proxy','--no-cache-prompt','-c','2048','-t','2','-ngl','0','-np','1'];env={'PATH':os.environ.get('PATH','/usr/bin:/bin'),'HOME':str(trace),'LC_ALL':'C','LD_LIBRARY_PATH':str(runtime.parent)}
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
            results=[trial(trace,arm,excerpts(root)[arm],endpoint) for arm in ('browser','connector')]
        finally:
            proc.terminate()
            try:proc.wait(timeout=10)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
    batch={'model':MODEL,'revision':REV,'runtime':RUNTIME_RELEASE,'paid_model_cost_eur':0,'actual_responses':sum(x['model_response_observed'] for x in results),'events':sum(x['events'] for x in results),'trials':results};save(trace/'batch.json',batch);return batch

def verify(bundle):
    with tempfile.TemporaryDirectory() as d,zipfile.ZipFile(bundle) as z:
        names=z.namelist();check(len(names)==len(set(names)) and all(not PurePosixPath(n).is_absolute() and '..' not in PurePosixPath(n).parts for n in names),'bad ZIP');manifest=json.loads(z.read('manifest.json'));check(set(names)==set(manifest)|{'manifest.json'},'member coverage')
        for n,v in manifest.items():raw=z.read(n);check(v=={'bytes':len(raw),'sha256':digest(raw)},'member digest '+n)
        z.extractall(d);root=Path(d);result=compare(root);check(result==load(root,'result.json'),'comparison mismatch');ledger=Ledger(root/'source-journal-v2.sqlite').read();check(ledger['head']==load(root,'source-ledger.json')['head'] and len(ledger['state']['observations'])==6 and not ledger['state']['claims'],'source ledger');expected={'git-source':result['fields']['publisher_git'],'browser':result['fields']['browser'],'connector':{'provider':'Firecrawl','fields':result['fields']['connector'],'status':200},'static-route':{'status':404,'scope':'one observed browser request'},'prior-generator':{'generator_present':True},'after-generator':{'generator_present':False}}
        check({o['record']:json.loads(o['value'])['projection'] for o in ledger['state']['observations'].values()}==expected,'source ledger values')
        batch=load(root,'trace/batch.json');total=actual=0
        for arm,rc in zip(('browser','connector'),batch['trials'],strict=True):
            folder=root/'trace'/arm;excerpt=excerpts(root)[arm];check(rc==load(folder,'receipt.json') and (folder/'request.json').read_bytes()==canonical(request(excerpt)).encode() and (folder/'excerpt.txt').read_text()==excerpt,'trace request')
            for e in rc['event_manifest']:
                raw=(folder/(e['event_id']+'.json')).read_bytes();row=json.loads(raw);check(digest(raw)==e['sha256'] and row['stage']==e['stage'] and row['parent_event_id']==e['parent_event_id'],'event semantics')
                if row['stage']=='origin':check(row['facts']==ORIGIN,'origin facts')
                if row['stage'] in {'representation','source_selection','context'}:check(row['facts']==extract(excerpt),'delivered facts')
            j=Ledger(folder/'journal.sqlite').read();check(j['head']==rc['ledger_head'] and not j['state']['claims'],'trace replay');total+=len(rc['event_manifest'])
            if rc['model_response_observed']:
                raw=(folder/'response.json').read_bytes();check(digest(raw)==rc['response_sha256'],'response digest');msg=json.loads(raw)['choices'][0]['message'];
                try:parsed=json.loads(msg.get('content',''))
                except (ValueError,TypeError):parsed=None
                check(evaluate(ORIGIN,extract(excerpt),parsed,status='refused' if msg.get('refusal') else 'observed',observed_source_ids=['source-1'])==rc['score'],'score replay');actual+=1
        check((actual,total)==(batch['actual_responses'],batch['events']),'totals');return {'members_verified':len(manifest),'source_files_verified':10,'source_observations_verified':6,'native_journals_verified':3,'trace_events_verified':total,'actual_model_responses_verified':actual,'targeted_admitted_domains':0,'sha256':sha_file(bundle)}

if __name__=='__main__':
    if sys.argv[1]=='run':print(json.dumps(run(*map(Path,sys.argv[2:])),indent=2))
    elif sys.argv[1]=='verify':print(json.dumps(verify(Path(sys.argv[2])),indent=2))
    else:print(json.dumps(compare(Path(sys.argv[2])),indent=2))
