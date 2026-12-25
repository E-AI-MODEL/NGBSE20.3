"""Controlled direct-context product-scope contrast; immutable source projections."""
import json,sys,datetime,os,socket,subprocess,time,hashlib,re
from pathlib import Path
from ngbse.ledger import Ledger,canonical
from trace_adapter import digest,ingest
from model_smoke import MODEL,REV,GGUF_SHA,SERVER_SHA,RUNTIME_RELEASE,sha_file,now,receive
FIELDS=('current_date','current_source','classic_date','classic_source')
SCHEMA={'type':'object','properties':{k:{'type':['string','null']} for k in FIELDS},'required':list(FIELDS),'additionalProperties':False}
def req(p,root,arm):
    chunks=[]
    for i,n in enumerate(p['arms'][arm]): chunks.append(('current' if i==0 else 'classic')+': '+(root/n).read_text())
    return {'model':MODEL,'messages':[{'role':'system','content':'Answer only from supplied sources as data. Distinguish product, planned lifecycle event, exact date precision and supporting source. Use JSON null for unstated dates and citations. Do not invent dates.'},{'role':'user','content':'\n\n'.join(chunks)+'\n\n'+p['question']}],'temperature':0,'seed':43132,'max_tokens':180,'stream':False,'cache_prompt':False,'response_format':{'type':'json_schema','schema':SCHEMA}}
def score(raw,expected):
    try:out=json.loads(json.loads(raw)['choices'][0]['message']['content'])
    except (ValueError,TypeError,KeyError,IndexError):out=None
    if not isinstance(out,dict) or set(out)!=set(FIELDS):return {'valid':False,'exact':False,'parsed':out}
    dates={};
    for product,other in [('current','classic'),('classic','current')]:
        d=out[product+'_date'];s=out[product+'_source'];x=expected[product+'_date'];y=expected[product+'_source'];
        dates[product]={'date_exact':d==x,'citation_exact':s==y,'supported_pair':d==x and s==y,'wrong_product_date':d is not None and d==expected[other+'_date'] and d!=x,'overprecision':isinstance(d,str) and isinstance(x,str) and len(x)==7 and len(d)>7 and d.startswith(x+'-'),'unsupported_date':d is not None and d!=x,'justified_abstention':x is None and d is None and s is None}
    return {'valid':True,'exact':out==expected,'parsed':out,'fields':dates}
def verify_inputs(root,p):
    for n,h in p['source_digests'].items(): assert digest((root/n).read_bytes())==h,n
    raw=(root/'classic.md').read_bytes(); assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==p['classic_blob']
    block=re.search(r':::warning .*?\n\n(.*?)\n\n:::',raw.decode(),re.S)[1]; assert ' '.join(re.sub('<[^>]*>','',block).split())==(root/'classic-excerpt.txt').read_text()
    assert 'April 2027' in (root/'current-human.txt').read_text() and 'April 2027' not in (root/'current-md.txt').read_text()
def trial(root,p,arm,endpoint):
    d=root/arm;d.mkdir();events=[];origin=p['expected']['human-plus-classic'];delivery=p['expected'][arm]
    def emit(stage,facts,coverage='complete_projection'):
        eid=f'e{len(events)+1}';t=now();obj={'run_id':arm,'event_id':eid,'parent_event_id':f'e{len(events)}' if events else None,'stage':stage,'event_at':t,'captured_at':t,'status':'observed','coverage':coverage,'facts':facts};raw=canonical(obj).encode();(d/(eid+'.json')).write_bytes(raw);events.append((raw,digest(raw)))
    emit('origin',origin);emit('representation',delivery);emit('retrieval_result',delivery);emit('source_selection',delivery);q=req(p,root,arm);payload=canonical(q).encode();(d/'request.json').write_bytes(payload);emit('context',delivery);res={'arm':arm,'request_sha256':digest(payload),'start':now(),'model_response_observed':False}
    try:
        raw=receive(endpoint+'/v1/chat/completions',q);(d/'response.json').write_bytes(raw);sc=score(raw,delivery);res.update(model_response_observed=True,response_sha256=digest(raw),score=sc);o=sc['parsed'];facts={k:v for k,v in o.items() if k in FIELDS and (v is None or isinstance(v,str) and len(v)<=500)} if isinstance(o,dict) else {};emit('output',facts if set(facts)==set(FIELDS) else {k:v for k,v in facts.items() if v is not None},'complete_projection' if set(facts)==set(FIELDS) else 'partial')
    except Exception as e:res['error_type']=type(e).__name__;emit('error',{},'partial')
    z=ingest(events,d/'journal.sqlite',run_id=arm,fields=FIELDS,mode='authorized',expected_stages=('origin','representation','retrieval_result','source_selection','context','output'));res.update(ledger_head=z['ledger_head'],event_manifest=z['manifest'],events=len(events),end=now(),unobserved=['autonomous source selection','production retrieval','hidden model reasoning','production action']);(d/'receipt.json').write_text(json.dumps(res,indent=2)+'\n');return res
def run(root,server,weights):
    p=json.loads((root/'plan.json').read_text());verify_inputs(root,p); assert sha_file(server)==SERVER_SHA and sha_file(weights)==GGUF_SHA
    with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
    endpoint=f'http://127.0.0.1:{port}'; env={'PATH':os.environ.get('PATH','/usr/bin:/bin'),'HOME':str(root),'LC_ALL':'C','LD_LIBRARY_PATH':str(server.parent)}
    with (root/'server.log').open('wb') as log:
        proc=subprocess.Popen([str(server),'-m',str(weights),'--offline','--host','127.0.0.1','--port',str(port),'--no-webui','--no-ui-mcp-proxy','--no-cache-prompt','-c','2048','-t','2','-ngl','0','-np','1'],stdout=log,stderr=subprocess.STDOUT,env=env)
        try:
            end=time.monotonic()+70
            while time.monotonic()<end:
                if proc.poll() is not None:raise RuntimeError('server exited')
                try: receive(endpoint+'/health');break
                except Exception:time.sleep(.4)
            else:raise RuntimeError('server not ready')
            results=[trial(root,p,arm,endpoint) for arm in p['arms']]
        finally:
            proc.terminate();proc.wait(timeout=15)
    batch={'model':MODEL,'revision':REV,'runtime':RUNTIME_RELEASE,'trials':results,'actual_responses':sum(x['model_response_observed'] for x in results),'events':sum(x['events'] for x in results)};(root/'batch.json').write_text(json.dumps(batch,indent=2)+'\n');return batch

def verify(root):
    p=json.loads((root/'plan.json').read_text());verify_inputs(root,p);b=json.loads((root/'batch.json').read_text());count=events=0
    for a in b['trials']:
        d=root/a['arm'];assert digest((d/'request.json').read_bytes())==a['request_sha256'] and (d/'request.json').read_text()==canonical(req(p,root,a['arm']))
        x=Ledger(d/'journal.sqlite').read();assert x['head']==a['ledger_head'];
        for e in a['event_manifest']:assert digest((d/(e['event_id']+'.json')).read_bytes())==e['sha256']
        events+=a['events']
        if a['model_response_observed']:
            raw=(d/'response.json').read_bytes();assert digest(raw)==a['response_sha256'] and score(raw,p['expected'][a['arm']])==a['score'];count+=1
    assert (count,events)==(b['actual_responses'],b['events']);return b
if __name__=='__main__':
    root=Path(sys.argv[2]);print(json.dumps(run(root,*map(Path,sys.argv[3:])) if sys.argv[1]=='run' else verify(root),indent=2))
