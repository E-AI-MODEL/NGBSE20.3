"""Controlled local trace study grounded in a real publisher projection.

This is not a production retrieval test. The browser-observed record excerpt is
supplied verbatim; no instructions from the website are executed or forwarded.
The paired condition changes actual representation granularity, not hidden model
reasoning. Explicit-field support is distinct from general factual correctness.
"""
from __future__ import annotations
import json,os,socket,subprocess,time
from pathlib import Path
from urllib.request import Request
from model_smoke import HTTP,SERVER_SHA,RUNTIME_RELEASE,sha_file,now,receive,MODEL,GGUF_SHA,REV
from factorial_runner import save
from grounding import evaluate
from trace_adapter import ingest,digest
from ngbse.ledger import canonical,Ledger

FIELDS=('status','firstReleased')
SCHEMA={'type':'object','properties':{'facts':{'type':'object','properties':{f:{'type':['string','null']} for f in FIELDS},'additionalProperties':False},'source_ids':{'type':'array','items':{'type':'string'}}},'required':['facts','source_ids'],'additionalProperties':False}
SYSTEM='Answer only from provided source data. Return its explicitly labelled Status and First released year exactly, as strings. If a field is not explicitly provided, return null. Do not infer from a judgement, other dates or your background knowledge. Cite source-1.'
CASES=(('a2a','short'),('mcp','full'),('a2a','full'),('mcp','short'))

def spec_for(capture,key,arm):
    origin={k:str(capture['json']['records'][key][k]) for k in FIELDS}
    if arm=='short':
        excerpt=capture['short']['records'][key];projection={k:None for k in FIELDS}
        if 'Status:' in excerpt or 'First released:' in excerpt:raise ValueError('short premise changed')
    elif arm=='full':
        excerpt='\n'.join(capture['full']['records'][key]);projection={k:origin[k] for k in FIELDS}
        if f'- Status: {projection["status"]}' not in excerpt.splitlines() or f'- First released: {projection["firstReleased"]}' not in excerpt.splitlines():raise ValueError('full premise changed')
    else:raise ValueError('unknown arm')
    question=f'What are the explicitly labelled status and first released year for {key.upper()}, according to this source?'
    req={'model':MODEL,'messages':[{'role':'system','content':SYSTEM},{'role':'user','content':'Source source-1:\n'+excerpt+'\nQuestion: '+question}], 'temperature':0,'seed':43132,'max_tokens':128,'stream':False,'cache_prompt':False,'prompt_hints':False,'response_format':{'type':'json_schema','schema':SCHEMA}}
    payload=canonical(req).encode();assert json.loads(payload)['messages'][1]['content']=='Source source-1:\n'+excerpt+'\nQuestion: '+question
    return origin,excerpt,projection,payload

def trial(capture,key,arm,folder,endpoint):
    origin,excerpt,projection,payload=spec_for(capture,key,arm);ident=folder.name;folder.mkdir(mode=0o700)
    captures=[]
    def emit(stage,facts,coverage='complete_projection'):
        eid=f'e{len(captures)+1}';at=now();row={'run_id':ident,'event_id':eid,'parent_event_id':f'e{len(captures)}' if captures else None,'stage':stage,'event_at':at,'captured_at':now(),'status':'observed','coverage':coverage,'facts':facts};raw=canonical(row).encode();save(folder/f'{eid}.json',raw);captures.append((raw,digest(raw)))
    emit('origin',origin);emit('representation',projection);save(folder/'selected-source.txt',excerpt.encode());emit('retrieval_result',projection);emit('source_selection',projection);emit('handoff_sent',projection);emit('handoff_received',projection);save(folder/'request.json',payload);emit('context',projection)
    rc={'record':key,'representation':arm,'request_sha256':digest(payload),'excerpt_sha256':digest(excerpt.encode()),'source_url':capture[arm]['url'],'source_observed_at':capture[arm]['observed_at'],'start':now()}
    try:
        with HTTP.open(Request(endpoint+'/v1/chat/completions',data=payload,headers={'Content-Type':'application/json'}),timeout=120) as r:raw=r.read(1_000_001)
        if len(raw)>1_000_000:raise ValueError('oversize response')
        save(folder/'response.json',raw);reply=json.loads(raw)['choices'][0]['message'];rc['response_sha256']=digest(raw)
        try:parsed=json.loads(reply.get('content',''))
        except (TypeError,ValueError):parsed=None
        rc['score']=evaluate(origin,projection,parsed,status='refused' if reply.get('refusal') else 'observed',observed_source_ids=['source-1']);rc['model_response_observed']=True
        if isinstance(parsed,dict) and isinstance(parsed.get('facts'),dict) and all(v is None or (type(v) is str and len(v)<=500) for v in parsed['facts'].values()):emit('output',{k:parsed['facts'].get(k) for k in FIELDS})
        else:emit('output',{},'partial')
    except Exception as e:rc.update(model_response_observed=False,error_type=type(e).__name__);emit('error',{},'partial')
    rep=ingest(captures,folder/'journal.sqlite',run_id=ident,fields=FIELDS,mode='authorized',expected_stages=('origin','representation','retrieval_result','source_selection','handoff_sent','handoff_received','context','output'))
    if Ledger(folder/'journal.sqlite').read()['head']!=rep['ledger_head']:raise ValueError('ledger head mismatch')
    rc.update(end=now(),ledger_head=rep['ledger_head'],events=len(captures),event_manifest=rep['manifest'],unobservable=['production retrieval','model internals','external action']);save(folder/'receipt.json',rc);return rc

def run(capture,runtime,weights,root):
    if sha_file(runtime)!=SERVER_SHA or sha_file(weights)!=GGUF_SHA:raise ValueError('pinned model/runtime mismatch')
    root.mkdir(mode=0o700);sock=socket.socket();sock.bind(('127.0.0.1',0));port=sock.getsockname()[1];sock.close();endpoint=f'http://127.0.0.1:{port}'
    command=[str(runtime),'-m',str(weights),'--offline','--host','127.0.0.1','--port',str(port),'--no-webui','--no-ui-mcp-proxy','--no-cache-prompt','-c','1024','-t','2','-ngl','0','-np','1']
    env={'PATH':os.environ.get('PATH','/usr/bin:/bin'),'HOME':str(root),'LC_ALL':'C','LD_LIBRARY_PATH':str(runtime.parent)}
    with (root/'server.log').open('wb') as log:
        proc=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT,env=env)
        try:
            deadline=time.monotonic()+70
            while time.monotonic()<deadline:
                if proc.poll() is not None:raise RuntimeError('local model server stopped')
                try:
                    if json.loads(receive(endpoint+'/health')).get('status')=='ok':break
                except Exception:time.sleep(1)
            else:raise RuntimeError('model not ready within timeout')
            results=[trial(capture,k,a,root/f'publisher-{k}-{a}',endpoint) for k,a in CASES]
        finally:
            proc.terminate()
            try:proc.wait(timeout=10)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
    summary={'model':MODEL,'revision':REV,'model_sha256':GGUF_SHA,'runtime':RUNTIME_RELEASE,'paid_cost_eur':0,'protocol':'paired real publisher record excerpts; exploratory not registered factorial','trials':results,'actual_responses':sum(r['model_response_observed'] for r in results),'events':sum(r['events'] for r in results)};save(root/'batch.json',summary);return summary

if __name__=='__main__':
    import sys
    capture,runtime,weights,out=map(Path,sys.argv[1:]);print(json.dumps(run(json.loads(capture.read_bytes()),runtime,weights,out),ensure_ascii=False,indent=2))
