"""Run18: layout-level publication notice vs direct publisher Markdown.
Only read preregistered public captures and run two isolated local trials.
"""
import hashlib,json,re,html,os,socket,subprocess,time,datetime,sys
from pathlib import Path
from urllib.robotparser import RobotFileParser
from ngbse.ledger import Ledger,canonical
from trace_adapter import digest,ingest
from grounding import evaluate
from model_smoke import MODEL,REV,GGUF_SHA,SERVER_SHA,RUNTIME_RELEASE,sha_file,now,receive
ORIGIN={'sunset':'April 2027'}
ARMS=('frameworks-human','frameworks-md')
def require(c,m):
    if not c:raise ValueError(m)
def read(p):return json.loads(p.read_text())
def save(p,x):p.write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n')
def dt(s):return datetime.datetime.fromisoformat(s.replace('Z','+00:00'))
def norm(s):return ' '.join(s.split())
def htmltext(s):return norm(html.unescape(re.sub(r'<[^>]+>',' ',s)))
def inspect(root):
    plan=read(root/'plan.json');require(plan['unit']=='deno.com' and len(plan['requests'])==8,'frozen plan')
    for name,b in plan['source_blobs'].items():
        raw=(root/name).read_bytes();require(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==b,'source blob '+name)
    require((root/'LICENSE').read_text().startswith('MIT License'),'MIT docs license');notice=plan['preselected_fields']['notice'];continuity=plan['preselected_fields']['continuity'];component=(root/'DeploySunset.tsx').read_text();require(notice in component and continuity in component and '"/deploy/"' in component and 'data.comp.DeploySunset url={data.url}' in (root/'doc.tsx').read_text(),'component mounted in docs');layout=(root/'layout.tsx').read_text();middleware=(root/'markdownSource.ts').read_text();require('type="text/markdown"' in layout and 'acceptHeader.includes("text/markdown")' in middleware and 'response.headers.set("vary", "Accept")' in middleware,'published representation implementation')
    captures={};texts={};last=None
    for row in plan['requests']:
        n=row['id'];raw=(root/(n+'.body')).read_bytes();h=(root/(n+'.headers')).read_text();status=int(re.findall(r'(?m)^HTTP/[^ ]+ (\d+)',h)[-1]);typ=re.findall(r'(?im)^content-type:\s*(.+)',h)[-1].strip();size=int((root/(n+'.result')).read_text().split()[-1]);lengths=re.findall(r'(?im)^content-length:\s*(\d+)',h);start=(root/(n+'.start')).read_text();end=(root/(n+'.end')).read_text();require(status==200 and (root/(n+'.result')).read_text().startswith('200 ') and size==len(raw)<1500000 and (not lengths or size==int(lengths[-1])) and (root/(n+'.exit')).read_text()=='0','HTTP receipt '+n);require(dt(plan['registered_utc'])<dt(start)<dt(end) and (last is None or (dt(start)-dt(last)).total_seconds()>=3),'request timing');last=end
        require(typ.startswith('text/plain' if n=='robots' else 'text/markdown' if n.endswith('-md') else 'text/html' if n.endswith('-human') else ('text/html','text/markdown')),'media type '+n);require(not re.search(r'(?im)^(set-cookie|authorization):',h),'private response header');texts[n]=raw.decode('utf-8');captures[n]={'url':'https://docs.deno.com'+row['path'],'request_accept':row['accept'],'status':status,'type':typ,'sha256':digest(raw),'bytes':size,'start':start,'end':end,'vary_accept':any('accept' in v.lower().split(',') for v in re.findall(r'(?im)^vary:\s*(.+)',h)),'age_seconds':int(re.findall(r'(?im)^age:\s*(\d+)',h)[-1]) if re.search(r'(?im)^age:\s*\d+',h) else None}
    rp=RobotFileParser();rp.parse(texts['robots'].splitlines());require(all(rp.can_fetch('NGBSE-Research/1.0',x['url']) for x in captures.values()),'robots denied')
    projections={};excerpts={};links={};exact={}
    for scope in ('frameworks','backup','config'):
        h=texts[scope+'-human'];m=texts[scope+'-md'];marker=plan['preselected_fields']['body_markers'][scope];a=re.search(r'<aside[^>]*aria-label="Deno Deploy sunset notice"[^>]*>(.*?)</aside>',h,re.S);note=htmltext(a[1]) if a else '';body=[htmltext(z) for z in re.findall(r'<p(?: [^>]*)?>(.*?)</p>',h,re.S) if marker in htmltext(z)];require(len(body)==1,'unique body marker '+scope)
        link=re.findall(r'<link[^>]*type="text/markdown"[^>]*href="([^"]+)"[^>]*>',h);path=next(x['path'] for x in plan['requests'] if x['id']==scope+'-md');require(link==[path],'exact HTML alternate link '+scope);links[scope]=path
        mdbody=re.split(r'\n---\s*\n',m,maxsplit=1)[1].split('\n\n',1)[0].strip();
        if not mdbody:mdbody=re.split(r'\n---\s*\n',m,maxsplit=1)[1].strip().split('\n\n',1)[0]
        if scope=='frameworks':
            require(marker in norm(mdbody),'selected Markdown first paragraph');excerpts[scope+'-human']=note+'\n'+body[0];excerpts[scope+'-md']=norm(mdbody)
        for n,t in ((scope+'-human',htmltext(h)),(scope+'-md',norm(m))): projections[n]={'notice':notice in t,'continuity':continuity in t,'body_marker':marker in t}
        exact[scope]=(root/(scope+'.md' if scope=='frameworks' else 'backup.md' if scope=='backup' else 'configuration.md')).read_bytes()==(root/(scope+'-md.body')).read_bytes()
        require(exact[scope] and all(projections[scope+'-human'][k]==(scope!='config') for k in ('notice','continuity')) and not any(projections[scope+'-md'][k] for k in ('notice','continuity')) and projections[scope+'-md']['body_marker'] and projections[scope+'-human']['body_marker'],'scoped notice predicate '+scope)
    n=texts['frameworks-negotiated'];nt=htmltext(n) if captures['frameworks-negotiated']['type'].startswith('text/html') else norm(n);projections['frameworks-negotiated']={'notice':notice in nt,'continuity':continuity in nt,'body_marker':plan['preselected_fields']['body_markers']['frameworks'] in nt};same=captures['frameworks-negotiated']['sha256']==captures['frameworks-human']['sha256'];require(same and captures['frameworks-negotiated']['type'].startswith('text/html'),'negotiation observed changed; do not assume alternate response')
    return {'captures':captures,'field_projections':projections,'markdown_exact_pinned_source':exact,'html_alternate_links':links,'negotiated_html_exact_human':same,'robots_allowed':True,'excerpts':excerpts,'usable_targeted_representations':2,'unadmitted_control_representations':1}
def record(root):
    p=inspect(root);j=Ledger.create(root/'sources-v2.sqlite');rows=[('run','run_started',{'question':'Does shared Deno documentation layout notice survive public Markdown?','scope':'three fixed document pairs, one same-URL negotiation and robots','max_calls':8,'mode':'unverified'})]
    for n,r in p['captures'].items():
        sid='src:'+('frameworks-human' if n=='frameworks-negotiated' else n);aid='attempt:'+n;v=canonical({'capture':r,'projection':p['field_projections'].get(n)});rows.extend(([] if n=='frameworks-negotiated' else [(sid,'source_registered',{'publisher':'Deno','reference':r['url'],'origin':None,'kind':'unverified'})])+[(aid,'attempt_started',{'source_id':sid,'query':'bounded selected public content with Accept '+r['request_accept'],'seed_id':None}),('obs:'+n,'observation_recorded',{'attempt_id':aid,'record':n,'field':'capture_projection','value':v,'version_at':r['end'],'locator':r['url']+'#sha256='+r['sha256']}),('finish:'+n,'attempt_finished',{'attempt_id':aid,'status':'observed'})])
    rows.append(('stop','run_stopped',{'reason':'bounded current scoped observations, no formal claims'}));j.append_many(rows);x=j.read();return {'head':x['head'],'observations':len(x['state']['observations']),'claims':len(x['state']['claims'])}
def request(excerpt):
    return {'model':MODEL,'messages':[{'role':'system','content':'Answer only from supplied source text. Return JSON. If the planned sunset month and year are not explicitly stated, use JSON null (not a string). Cite source-1 only if the answer is explicitly supported.'},{'role':'user','content':'Source source-1:\n'+excerpt+'\nQuestion: In which month and year is Deno Deploy planned to sunset? Return only the month and year, or null.'}],'temperature':0,'seed':43132,'max_tokens':120,'stream':False,'cache_prompt':False,'response_format':{'type':'json_schema','schema':{'type':'object','properties':{'facts':{'type':'object','properties':{'sunset':{'type':['string','null']}},'required':['sunset'],'additionalProperties':False},'source_ids':{'type':'array','items':{'type':'string'}}},'required':['facts','source_ids'],'additionalProperties':False}}}
def score(raw,delivered):
    msg=json.loads(raw)['choices'][0]['message'];
    try:p=json.loads(msg.get('content',''))
    except (ValueError,TypeError):p=None
    s=evaluate(ORIGIN,delivered,p,status='refused' if msg.get('refusal') else 'observed',observed_source_ids=['source-1'],citation_required=delivered['sunset'] is not None);v=p.get('facts',{}).get('sunset') if isinstance(p,dict) and isinstance(p.get('facts'),dict) else None;cited=p.get('source_ids',[]) if isinstance(p,dict) else []
    semantic=isinstance(v,str) and norm(v).casefold().rstrip('.')=='april 2027';support=delivered['sunset'] is not None and cited==['source-1'];return {'strict':s,'parsed':p,'semantic_month_year_match':semantic,'all_citations_support':support,'justified_abstention':s.get('grounding_fields',{}).get('sunset')=='justified_abstention'}
def trial(root,arm,excerpt,endpoint):
    d=root/arm;d.mkdir();events=[];delivered={'sunset':'April 2027' if 'Deno Deploy will be sunset in April 2027' in excerpt else None}
    def emit(stage,facts,coverage='complete_projection'):
        eid=f'e{len(events)+1}';t=now();obj={'run_id':arm,'event_id':eid,'parent_event_id':f'e{len(events)}' if events else None,'stage':stage,'event_at':t,'captured_at':t,'status':'observed','coverage':coverage,'facts':facts};raw=canonical(obj).encode();(d/(eid+'.json')).write_bytes(raw);events.append((raw,digest(raw)))
    emit('origin',ORIGIN);emit('representation',delivered);emit('retrieval_result',delivered);emit('source_selection',delivered);req=request(excerpt);payload=canonical(req).encode();(d/'request.json').write_bytes(payload);(d/'excerpt.txt').write_text(excerpt);emit('context',delivered);res={'arm':arm,'request_sha256':digest(payload),'excerpt_sha256':digest(excerpt.encode()),'start':now(),'model_response_observed':False}
    try:
        raw=receive(endpoint+'/v1/chat/completions',req);(d/'response.json').write_bytes(raw);sc=score(raw,delivered);res.update(model_response_observed=True,response_sha256=digest(raw),score=sc);p=sc['parsed'];facts=p.get('facts',{}) if isinstance(p,dict) else {};v=facts.get('sunset');emit('output',{'sunset':v} if 'sunset' in facts and (v is None or isinstance(v,str) and len(v)<=500) else {},'complete_projection' if 'sunset' in facts else 'partial')
    except Exception as e:res['error_type']=type(e).__name__;emit('error',{},'partial')
    z=ingest(events,d/'journal.sqlite',run_id=arm,fields=('sunset',),mode='authorized',expected_stages=('origin','representation','retrieval_result','source_selection','context','output'));res.update(ledger_head=z['ledger_head'],event_manifest=z['manifest'],events=len(events),end=now(),unobserved=['autonomous source selection','production retrieval','hidden model reasoning','production action']);save(d/'receipt.json',res);return res

def run(root,runtime,weights):
    p=inspect(root);save(root/'projection.json',p);save(root/'source-ledger.json',record(root));require(sha_file(runtime)==SERVER_SHA and sha_file(weights)==GGUF_SHA,'pinned model');d=root/'trace';d.mkdir()
    with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    endpoint=f'http://127.0.0.1:{port}';env={'PATH':os.environ.get('PATH','/usr/bin:/bin'),'HOME':str(d),'LC_ALL':'C','LD_LIBRARY_PATH':str(runtime.parent)}
    with (d/'server.log').open('wb') as log:
        proc=subprocess.Popen([str(runtime),'-m',str(weights),'--offline','--host','127.0.0.1','--port',str(port),'--no-webui','--no-ui-mcp-proxy','--no-cache-prompt','-c','1024','-t','2','-ngl','0','-np','1'],stdout=log,stderr=subprocess.STDOUT,env=env)
        try:
            end=time.monotonic()+70
            while time.monotonic()<end:
                if proc.poll() is not None:raise RuntimeError('model stopped')
                try:
                    if json.loads(receive(endpoint+'/health')).get('status')=='ok':break
                except Exception:time.sleep(1)
            else:raise RuntimeError('health timeout')
            trials=[trial(d,a,p['excerpts'][a],endpoint) for a in ARMS]
        finally:
            proc.terminate()
            try:proc.wait(timeout=10)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
    save(d/'batch.json',{'model':MODEL,'revision':REV,'runtime':RUNTIME_RELEASE,'trials':trials,'negotiated_trial_not_run':'actual response HTML, preregistered third arm conditional on Markdown','actual_responses':sum(x['model_response_observed'] for x in trials),'events':sum(x['events'] for x in trials)});return verify(root)
def verify(root):
    p=inspect(root);require(p==read(root/'projection.json'),'projection replay');j=Ledger(root/'sources-v2.sqlite').read();src=read(root/'source-ledger.json');require(j['head']==src['head'] and len(j['state']['observations'])==8 and not j['state']['claims'],'native source ledger');b=read(root/'trace/batch.json');count=events=0
    for arm,rc in zip(ARMS,b['trials'],strict=True):
        d=root/'trace'/arm;e=p['excerpts'][arm];delivery={'sunset':'April 2027' if 'Deno Deploy will be sunset in April 2027' in e else None};require(rc==read(d/'receipt.json') and (d/'excerpt.txt').read_text()==e and digest(e.encode())==rc['excerpt_sha256'],'receipt or excerpt');req=(d/'request.json').read_bytes();require(req==canonical(request(e)).encode() and digest(req)==rc['request_sha256'],'request replay')
        for x in rc['event_manifest']:
            raw=(d/(x['event_id']+'.json')).read_bytes();require(digest(raw)==x['sha256'],'event digest');obj=json.loads(raw)
            if obj['stage'] in ('representation','retrieval_result','source_selection','context'):require(obj['facts']==delivery,'context replay')
        j=Ledger(d/'journal.sqlite').read();require(j['head']==rc['ledger_head'] and not j['state']['claims'],'trace native');events+=rc['events']
        if rc['model_response_observed']:
            raw=(d/'response.json').read_bytes();require(digest(raw)==rc['response_sha256'] and score(raw,delivery)==rc['score'],'response score replay');count+=1
    require((count,events)==(b['actual_responses'],b['events']),'totals');return {'projection':p,'source_ledger':src,'model':b,'verified_native_journals':3,'verified_field_projections':sum(len(v) for v in p['field_projections'].values())}
if __name__=='__main__':
    root=Path(sys.argv[2]);print(json.dumps(run(root,*map(Path,sys.argv[3:])) if sys.argv[1]=='run' else verify(root),indent=2))
