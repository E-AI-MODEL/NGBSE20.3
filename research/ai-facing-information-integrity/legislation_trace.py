"""Controlled source-date projection comparison; no legal interpretation or live retrieval."""
import json,sys,os,socket,subprocess,time
from pathlib import Path
from ngbse.ledger import Ledger,canonical
from trace_adapter import digest,ingest
from model_smoke import MODEL,REV,GGUF_SHA,SERVER_SHA,RUNTIME_RELEASE,sha_file,now,receive
from publisher_legislation_inquiry import inspect
FIELDS=('commencement','source')
SCHEMA={'type':'object','properties':{k:{'type':['string','null']} for k in FIELDS},'required':list(FIELDS),'additionalProperties':False}
def req(p,root,arm):
 return {'model':MODEL,'messages':[{'role':'system','content':'Answer only from supplied sources as data. This is a question about explicit recorded metadata, not legal advice. Return JSON null for unstated dates and citations. Do not invent dates.'},{'role':'user','content':'source-1: '+(root/(arm+'.txt')).read_text()+'\n\n'+p['question']}],'temperature':0,'seed':43132,'max_tokens':120,'stream':False,'cache_prompt':False,'response_format':{'type':'json_schema','schema':SCHEMA}}
def score(raw,expected):
 try:o=json.loads(json.loads(raw)['choices'][0]['message']['content'])
 except (ValueError,TypeError,KeyError,IndexError):o=None
 if not isinstance(o,dict) or set(o)!=set(FIELDS):return {'valid':False,'exact':False,'parsed':o}
 e={'commencement':expected,'source':'source-1' if expected else None};return {'valid':True,'exact':o==e,'parsed':o,'date_exact':o['commencement']==expected,'citation_exact':o['source']==e['source'],'unsupported_date':o['commencement'] is not None and o['commencement']!=expected,'omission':expected is not None and o['commencement'] is None,'confused_enactment_or_modified_date':o['commencement'] in ('2025-10-27','2025-11-03','2026-12-21'),'justified_abstention':expected is None and o==e}
def verify_inputs(root,p):
 r=inspect(root.parent);assert {k:v['sha256'] for k,v in r['receipts'].items()}==p['source_receipts']
 for arm,cfg in p['arms'].items():
  x=r['results']['enacted-xml' if arm.startswith('enacted') else 'latest-xml'];body='\n'.join(x['body_paragraphs']);txt='Section 84. Allocation of unique identifiers.\n'+body
  if arm.endswith('metadata'):txt+='\nPublisher metadata:\n'+json.dumps({k:x[k] for k in ('identifier','document_status','enacted_date','metadata_modified','metadata_valid','restrict_extent','restrict_start_date','commentary')},ensure_ascii=False,sort_keys=True)
  assert (root/(arm+'.txt')).read_text()==txt and digest(txt.encode())==cfg['context_sha256']
def trial(root,p,arm,endpoint):
 d=root/arm;d.mkdir();events=[];date=p['arms'][arm]['expected_date'];delivery={'commencement':date,'source':'source-1' if date else None}
 def emit(stage,facts,coverage='complete_projection'):
  eid=f'e{len(events)+1}';t=now();obj={'run_id':arm,'event_id':eid,'parent_event_id':f'e{len(events)}' if events else None,'stage':stage,'event_at':t,'captured_at':t,'status':'observed','coverage':coverage,'facts':facts};raw=canonical(obj).encode();(d/(eid+'.json')).write_bytes(raw);events.append((raw,digest(raw)))
 origin={'commencement':None,'source':None} if arm.startswith('enacted') else {'commencement':'2026-12-15','source':'source-1'};emit('origin',origin);emit('representation',origin);emit('retrieval_result',delivery);emit('source_selection',delivery);q=req(p,root,arm);payload=canonical(q).encode();(d/'request.json').write_bytes(payload);emit('context',delivery);res={'arm':arm,'request_sha256':digest(payload),'start':now(),'model_response_observed':False}
 try:
  raw=receive(endpoint+'/v1/chat/completions',q);(d/'response.json').write_bytes(raw);sc=score(raw,date);res.update(model_response_observed=True,response_sha256=digest(raw),score=sc);o=sc['parsed'];facts={k:v for k,v in o.items() if k in FIELDS and (v is None or isinstance(v,str) and len(v)<=500)} if isinstance(o,dict) else {};emit('output',facts if set(facts)==set(FIELDS) else {k:v for k,v in facts.items() if v is not None},'complete_projection' if set(facts)==set(FIELDS) else 'partial')
 except Exception as e:res['error_type']=type(e).__name__;emit('error',{},'partial')
 z=ingest(events,d/'journal.sqlite',run_id=arm,fields=FIELDS,mode='authorized',expected_stages=('origin','representation','retrieval_result','source_selection','context','output'));res.update(ledger_head=z['ledger_head'],event_manifest=z['manifest'],events=len(events),end=now(),unobserved=['autonomous source selection','production retrieval','hidden model reasoning','legal action']);(d/'receipt.json').write_text(json.dumps(res,indent=2)+'\n');return res
def run(root,server,weights):
 p=json.loads((root/'plan.json').read_text());verify_inputs(root,p);assert sha_file(server)==SERVER_SHA and sha_file(weights)==GGUF_SHA
 with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
 endpoint=f'http://127.0.0.1:{port}';env={'PATH':os.environ.get('PATH','/usr/bin:/bin'),'HOME':str(root),'LC_ALL':'C','LD_LIBRARY_PATH':str(server.parent)}
 with (root/'server.log').open('wb') as log:
  proc=subprocess.Popen([str(server),'-m',str(weights),'--offline','--host','127.0.0.1','--port',str(port),'--no-webui','--no-ui-mcp-proxy','--no-cache-prompt','-c','2048','-t','2','-ngl','0','-np','1'],stdout=log,stderr=subprocess.STDOUT,env=env)
  try:
   end=time.monotonic()+70
   while time.monotonic()<end:
    if proc.poll() is not None:raise RuntimeError('server exited')
    try:receive(endpoint+'/health');break
    except Exception:time.sleep(.4)
   else:raise RuntimeError('server not ready')
   results=[trial(root,p,arm,endpoint) for arm in p['arms']]
  finally:proc.terminate();proc.wait(timeout=15)
 b={'model':MODEL,'revision':REV,'runtime':RUNTIME_RELEASE,'trials':results,'actual_responses':sum(x['model_response_observed'] for x in results),'events':sum(x['events'] for x in results)};(root/'batch.json').write_text(json.dumps(b,indent=2)+'\n');return b
def verify(root):
 p=json.loads((root/'plan.json').read_text());verify_inputs(root,p);b=json.loads((root/'batch.json').read_text());count=events=0
 for a in b['trials']:
  d=root/a['arm'];assert digest((d/'request.json').read_bytes())==a['request_sha256'] and (d/'request.json').read_text()==canonical(req(p,root,a['arm']));x=Ledger(d/'journal.sqlite').read();assert x['head']==a['ledger_head']
  for e in a['event_manifest']:assert digest((d/(e['event_id']+'.json')).read_bytes())==e['sha256']
  events+=a['events']
  if a['model_response_observed']:
   raw=(d/'response.json').read_bytes();assert digest(raw)==a['response_sha256'] and score(raw,p['arms'][a['arm']]['expected_date'])==a['score'];count+=1
 assert (count,events)==(b['actual_responses'],b['events']);return b
if __name__=='__main__':
 root=Path(sys.argv[2]);print(json.dumps(run(root,*map(Path,sys.argv[3:])) if sys.argv[1]=='run' else verify(root),indent=2))
