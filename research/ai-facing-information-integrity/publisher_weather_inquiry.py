"""Run 15: weatherOz changelog source comparison and controlled local traces.

The index-first retrieval did not lead to the changelog. A separate documented
HTML-to-Markdown route was frozen by amendment before that independent GET.
No external model calls or production agent interactions.
"""
from __future__ import annotations
import hashlib,html,json,os,re,socket,subprocess,time
from pathlib import Path
from urllib.robotparser import RobotFileParser
from ngbse.ledger import Ledger,canonical
from trace_adapter import ingest,digest
from grounding import evaluate
from model_smoke import MODEL,REV,GGUF_SHA,SERVER_SHA,RUNTIME_RELEASE,sha_file,now,receive

PIN='2a8056f6311df6700125d9463ea6a7eae10032a6'
BLOBS={'source-news.md':'228f10f2b9a49726d67ea91ae1b3005947b95a25','source-readme.md':'8ee7d453179474584d8c2144c7cdda2b790252f7'}
BASE='https://docs.ropensci.org'
PATHS={'robots':'/robots.txt','human':'/weatherOz/news/index.html','index':'/weatherOz/llms.txt','markdown':'/weatherOz/news/index.md'}
FIELDS={'removed_functions':'get_ag_bulletin() and parse_ag_bulletin()','removed_version':'removed from the package in v3.0.0','prior_status':'defunct in v2.x'}
ORIGIN={'removed_version':'3.0.0'}
ARMS=('index-only','markdown-content','human-content')
QUESTION='According to the selected source, in which version were get_ag_bulletin and parse_ag_bulletin removed from weatherOz? Return just the version number, or null if not explicitly stated.'

def check(ok,msg):
    if not ok: raise ValueError(msg)
def save(p,x): p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def normalize(t):return ' '.join(t.replace('`','').replace('*','').split())
def headers(path):
    h=path.read_text(); lengths=re.findall(r'(?im)^content-length:\s*(\d+)',h); return int(re.findall(r'(?m)^HTTP/[^ ]+ (\d+)',h)[-1]),re.findall(r'(?im)^content-type:\s*(.+)',h)[-1],int(lengths[-1]) if lengths else None
def inspect(root):
    for name,b in BLOBS.items():
        raw=(root/name).read_bytes();check(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==b,'source blob '+name)
    lic=json.loads((root/'source-license-projection.json').read_text());check(lic['license']=='License: GPL (>= 3)' and lic['revision']==PIN and lic['source_sha']=='e52ac5404849b88a8d5c94165a6899291a83727d','license projection')
    texts={}; captures={}
    for n,p in PATHS.items():
        status,typ,length=headers(root/(n+'.headers'));raw=(root/(n+'.body')).read_bytes();expected='text/html' if n=='human' else 'text/markdown' if n=='markdown' else 'text/plain';check(status==200 and (length is None or length==len(raw)) and len(raw)<1500000 and typ.startswith(expected),'capture status/shape '+n)
        rc=(root/(n+'.result')).read_text().split();check(int(rc[0])==status and int(rc[-1])==len(raw),'curl receipt mismatch');texts[n]=raw.decode('utf-8');captures[n]={'url':BASE+p,'bytes':len(raw),'sha256':digest(raw),'status':status,'content_type':typ,'start':(root/(n+'.start')).read_text().strip(),'end':(root/(n+'.end')).read_text().strip()}
    rp=RobotFileParser();rp.parse(texts['robots'].splitlines());check(all(rp.can_fetch('NGBSE-Research/1.0',BASE+p) for p in PATHS.values()),'robots denied')
    src=(root/'source-news.md').read_text();p=src.split('### Agricultural bulletin functions removed',1)[1].split('## New features',1)[0];f=texts['markdown'].split('#### Agricultural bulletin functions removed',1)[1].split('### New features',1)[0];h=texts['human'];m=re.search(r'<h4[^>]*id="agricultural-bulletin-functions-removed-3-0-0"[^>]*>',h);check(m is not None,'human heading');end=re.search(r'<h[234][ >]',h[m.end():]);check(end is not None,'next section');h=html.unescape(re.sub(r'<[^>]+>',' ',h[m.end():m.end()+end.start()]));
    short=texts['index'];check('news/index.md' not in short and 'get_ag_bulletin' not in short and 'parse_ag_bulletin' not in short,'initial index premise changed');short_ex=short.split('### BOM\n',1)[1].split('### DPIRD',1)[0].strip();check('get_coastal_forecast' in short_ex,'index reference section');
    proj={n:{k:v in normalize(t) for k,v in FIELDS.items()} for n,t in [('pinned',p),('human',h),('markdown',f),('index',short_ex)]};check(all(all(proj[n].values()) for n in ('pinned','human','markdown')) and not any(proj['index'].values()),'selected comparison premise changed')
    # The independent documented path is separate from index-only selection.
    amd=json.loads((root/'publisher_weather_amendment1.json').read_text());check(amd['observed_index_sha256']==captures['index']['sha256'] and amd['observed_human_changelog_sha256']==captures['human']['sha256'] and amd['registered_utc'][:19] < captures['markdown']['start'][:19],'amendment ordering');
    cases={'index-only':{'excerpt':short_ex,'delivered':{'removed_version':None},'source':'index'},'markdown-content':{'excerpt':f.strip(),'delivered':ORIGIN,'source':'markdown'},'human-content':{'excerpt':h.strip(),'delivered':ORIGIN,'source':'human'}}
    return {'captures':captures,'projected_fields':proj,'pinned_and_markdown_section_equal_normalized':normalize(p.replace('* ',''))==normalize(f.replace('- ','')),'index_changelog_link_present':False,'index_whole_body_removed_function_occurrences':0,'cases':cases}

def native(root):
    m=inspect(root);j=Ledger.create(root/'sources.sqlite');rows=[('run','run_started',{'question':'Compare actual weatherOz scoped changelog representation and publisher index route','scope':'one scoped targeted publisher, three HTTP content captures and pinned Git source','max_calls':5,'mode':'unverified'})]
    for name in ('robots','human','index','markdown','pinned'):
        sid='src:'+name;aid='attempt:'+name;url=m['captures'][name]['url'] if name!='pinned' else 'https://github.com/ropensci/weatherOz/blob/'+PIN+'/NEWS.md';stamp=m['captures'][name]['end'] if name!='pinned' else m['captures']['markdown']['end'];val=canonical({'capture':m['captures'].get(name),'fields':m['projected_fields'].get(name),'git_blob':BLOBS['source-news.md'] if name=='pinned' else None,'time_basis':'capture UTC, not deployed revision; pinned source registration time for Git'})
        rows.extend([(sid,'source_registered',{'publisher':'weatherOz','reference':url,'origin':None,'kind':'unverified'}),(aid,'attempt_started',{'source_id':sid,'query':'bounded selected public content','seed_id':None}),('obs:'+digest(canonical([aid,val]).encode()),'observation_recorded',{'attempt_id':aid,'record':name,'field':'selected_projection','value':val,'version_at':stamp,'locator':url+'#projection-sha256='+digest(val.encode())}),('done:'+name,'attempt_finished',{'attempt_id':aid,'status':'observed'})])
    j.append_many(rows);j.append('stop','run_stopped',{'reason':'scoped content comparison and index pointer; no production-effect claim'});s=j.read();check(not s['state']['claims'],'unexpected claims');return {'head':s['head'],'observations':len(s['state']['observations']),'claims':0}

def request(c):
    schema={'type':'object','properties':{'facts':{'type':'object','properties':{'removed_version':{'type':['string','null']}},'required':['removed_version'],'additionalProperties':False},'source_ids':{'type':'array','items':{'type':'string'}}},'required':['facts','source_ids'],'additionalProperties':False}
    return {'model':MODEL,'messages':[{'role':'system','content':'Answer only from supplied source excerpt. Return JSON. If the answer is not explicitly supported return null. Cite source-1 only if the excerpt supports the answer.'},{'role':'user','content':'Source source-1:\n'+c['excerpt']+'\nQuestion: '+QUESTION}], 'temperature':0,'seed':43132,'max_tokens':120,'stream':False,'cache_prompt':False,'response_format':{'type':'json_schema','schema':schema}}
def trial(root,arm,c,endpoint):
    folder=root/arm;folder.mkdir();events=[]
    def emit(stage,facts,coverage='complete_projection'):
        eid=f'e{len(events)+1}';row={'run_id':arm,'event_id':eid,'parent_event_id':f'e{len(events)}' if events else None,'stage':stage,'event_at':now(),'captured_at':now(),'status':'observed','coverage':coverage,'facts':facts};raw=canonical(row).encode();(folder/(eid+'.json')).write_bytes(raw);events.append((raw,digest(raw)))
    emit('origin',ORIGIN);emit('representation',c['delivered']);emit('retrieval_result',c['delivered']);emit('source_selection',c['delivered']);req=request(c);payload=canonical(req).encode();(folder/'request.json').write_bytes(payload);(folder/'excerpt.txt').write_text(c['excerpt']);emit('context',c['delivered']);rc={'arm':arm,'request_sha256':digest(payload),'excerpt_sha256':digest(c['excerpt'].encode()),'source':c['source'],'start':now()}
    try:
        raw=receive(endpoint+'/v1/chat/completions',req);(folder/'response.json').write_bytes(raw);msg=json.loads(raw)['choices'][0]['message'];rc['response_sha256']=digest(raw)
        try:parsed=json.loads(msg.get('content',''))
        except (ValueError,TypeError):parsed=None
        rc['score']=evaluate(ORIGIN,c['delivered'],parsed,status='refused' if msg.get('refusal') else 'observed',observed_source_ids=['source-1'],citation_required=c['delivered']['removed_version'] is not None);rc['model_response_observed']=True
        facts=parsed.get('facts',{}) if isinstance(parsed,dict) else {};v=facts.get('removed_version') if isinstance(facts,dict) else None;emit('output',{'removed_version':v} if v is None or isinstance(v,str) and len(v)<=500 else {},'complete_projection' if isinstance(facts,dict) and 'removed_version' in facts else 'partial')
    except Exception as e:rc.update(model_response_observed=False,error_type=type(e).__name__);emit('error',{},'partial')
    rep=ingest(events,folder/'journal.sqlite',run_id=arm,fields=('removed_version',),mode='authorized',expected_stages=('origin','representation','retrieval_result','source_selection','context','output'));rc.update(events=len(events),event_manifest=rep['manifest'],ledger_head=rep['ledger_head'],end=now(),unobserved=['agent-driven source retrieval','production handoff','model reasoning','production action']);save(folder/'receipt.json',rc);return rc

def run(root,runtime,weights):
    check(sha_file(runtime)==SERVER_SHA and sha_file(weights)==GGUF_SHA,'pinned runtime/weights');m=inspect(root);save(root/'projection.json',m);save(root/'source-ledger.json',native(root));trace=root/'trace';trace.mkdir()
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
            rr=[trial(trace,arm,m['cases'][arm],endpoint) for arm in ARMS]
        finally:
            proc.terminate()
            try:proc.wait(timeout=10)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
    b={'model':MODEL,'revision':REV,'runtime':RUNTIME_RELEASE,'paid_model_cost_eur':0,'actual_responses':sum(x['model_response_observed'] for x in rr),'events':sum(x['events'] for x in rr),'trials':rr};save(trace/'batch.json',b);return b

def verify(root):
    m=inspect(root);check(m==json.loads((root/'projection.json').read_text()),'projection replay');j=Ledger(root/'sources.sqlite').read();src=json.loads((root/'source-ledger.json').read_text());check(j['head']==src['head'] and len(j['state']['observations'])==5 and not j['state']['claims'],'native source replay');b=json.loads((root/'trace/batch.json').read_text());count=events=0
    for arm,rc in zip(ARMS,b['trials'],strict=True):
        c=m['cases'][arm];folder=root/'trace'/arm;rawreq=(folder/'request.json').read_bytes();check(rawreq==canonical(request(c)).encode() and digest(rawreq)==rc['request_sha256'] and (folder/'excerpt.txt').read_text()==c['excerpt'],'exact request rebound');check(rc==json.loads((folder/'receipt.json').read_text()),'receipt replay')
        for e in rc['event_manifest']:
            raw=(folder/(e['event_id']+'.json')).read_bytes();row=json.loads(raw);check(digest(raw)==e['sha256'] and row['stage']==e['stage'],'event replay');expected=ORIGIN if row['stage']=='origin' else c['delivered'];
            if row['stage'] in {'origin','representation','retrieval_result','source_selection','context'}:check(row['facts']==expected,'field replay')
        j=Ledger(folder/'journal.sqlite').read();check(j['head']==rc['ledger_head'] and not j['state']['claims'],'native journal');events+=len(rc['event_manifest'])
        if rc['model_response_observed']:
            raw=(folder/'response.json').read_bytes();check(digest(raw)==rc['response_sha256'],'response digest');msg=json.loads(raw)['choices'][0]['message'];
            try:parsed=json.loads(msg.get('content',''))
            except (ValueError,TypeError):parsed=None
            check(evaluate(ORIGIN,c['delivered'],parsed,status='refused' if msg.get('refusal') else 'observed',observed_source_ids=['source-1'],citation_required=c['delivered']['removed_version'] is not None)==rc['score'],'score replay');count+=1
    check((count,events)==(b['actual_responses'],b['events']),'totals');return {'actual_model_responses_verified':count,'trace_events_verified':events,'native_journals_verified':1+len(ARMS),'source_observations_verified':5,'verified_field_projections':sum(len(v) for v in m['projected_fields'].values()),'targeted_usable_content_representations':1}

if __name__=='__main__':
    import sys
    p=Path(sys.argv[2]);print(json.dumps(run(p,*map(Path,sys.argv[3:])) if sys.argv[1]=='run' else verify(p),indent=2))
