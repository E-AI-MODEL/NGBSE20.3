"""A new scoped Vite comparison using the fixed Run16 retrieval and scoring.
Read only four registered captures; robots unavailable => exploratory, no sample admission.
"""
import hashlib,html,json,re,sys,shutil,datetime
from pathlib import Path
from ngbse.ledger import Ledger,canonical
import scoped_retrieval as sr
from trace_adapter import digest

def require(ok,msg):
    if not ok: raise ValueError(msg)
def read(p):return json.loads(p.read_text())
def save(p,x):p.write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n')
def dt(s):return datetime.datetime.fromisoformat(s.replace('Z','+00:00'))
def inspect(root):
    plan=read(root/'plan.json');amend=read(root/'amendment.json');t=read(root/'trace-plan.json');case=t['cases'][0]
    for name,sha in plan['source_blobs'].items():
        raw=(root/name).read_bytes();require(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==sha,'source blob '+name)
    require((root/'LICENSE').read_text().startswith('MIT License'),'license');cfg=(root/'config.ts').read_text();require("import llmstxt from 'vitepress-plugin-llms'" in cfg and 'llmstxt({' in cfg,'publisher generator')
    paths={'robots':'/robots.txt','human':'/guide/','index':'/llms.txt','markdown':'/guide.md'};captures={};last=None
    for n,path in paths.items():
        raw=(root/(n+'.body')).read_bytes();h=(root/(n+'.headers')).read_text();r=(root/(n+'.result')).read_text().split();status=int(r[0]);typ=re.findall(r'(?im)^content-type:\s*(.+)',h)[-1].strip();size=int(r[-1]);lengths=re.findall(r'(?im)^content-length:\s*(\d+)',h)
        start=(root/(n+'.start')).read_text().strip();end=(root/(n+'.end')).read_text().strip();require(int(re.findall(r'(?m)^HTTP/[^ ]+ (\d+)',h)[-1])==status and size==len(raw)<1500000 and (not lengths or int(lengths[-1])==size) and (root/(n+'.exit')).read_text().strip()=='0','HTTP receipt '+n);require(status==(404 if n=='robots' else 200) and typ.startswith({'robots':'text/html','human':'text/html','index':'text/plain','markdown':'text/markdown'}[n]),'HTTP shape '+n);require(dt(plan['registered_utc'])<dt(start)<dt(end) and (last is None or (dt(start)-dt(last)).total_seconds()>=3),'request pacing');last=end
        captures[n]={'url':'https://vite.dev'+path,'status':status,'type':typ,'sha256':digest(raw),'bytes':size,'start':start,'end':end,'outcome':'robots_unavailable_404' if n=='robots' else 'observed'}
    require(digest((root/'plan.json').read_bytes())==amend['plan_sha256'] and captures['index']['sha256']==amend['observed_index_sha256'] and captures['human']['sha256']==amend['observed_human_sha256'] and dt(amend['registered_utc'])<dt(captures['markdown']['start']),'prospective amendment')
    require(case['index_sha256']==captures['index']['sha256'] and case['content_sha256']==captures['markdown']['sha256'] and dt(t['registered_utc'])>dt(captures['markdown']['end']),'trace plan binding')
    expected=case['expected'];source=(root/'index.md').read_text();m=(root/'markdown.body').read_text();idx=(root/'index.body').read_text();h=(root/'human.body').read_text();require('- [Getting Started](/guide.md)' in idx and 'https://vite.dev/guide/index.md' not in idx,'exact observed relative link')
    def paragraph(s):
        x=[l for l in s.splitlines() if expected in l];require(len(x)==1,'unique compatibility note');return re.sub(r'\[([^]]+)\]\([^)]*\)',r'\1',x[0])
    hp=[html.unescape(re.sub(r'<[^>]+>','',a)) for a in re.findall(r'<p(?: [^>]*)?>(.*?)</p>',h,re.S) if expected in a];require(len(hp)==1,'human static scoped paragraph')
    selected={'pinned':paragraph(source),'human':hp[0],'markdown':paragraph(m),'index':idx};fields={'node_version_1':'20.19+','node_version_2':'22.12+','qualifier':expected};projection={n:{k:v in text for k,v in fields.items()} for n,text in selected.items()};require(all(all(projection[n].values()) for n in ('pinned','human','markdown')) and not any(projection['index'].values()),'selected field predicate');return {'captures':captures,'field_projections':projection,'selected_paragraph_equal':selected['pinned']==selected['human']==selected['markdown'],'publisher_relative_guide_link':True,'planned_path_missing':True,'robots_rule_observed':False,'admitted':False}
def record(root):
    p=inspect(root);j=Ledger.create(root/'sources-v2.sqlite');rows=[('run','run_started',{'question':'Compare selected Vite compatibility rule across publisher human, index and Markdown','scope':'one exploratory publisher, four fixed HTTP attempts; 404 robots not admitted','max_calls':5,'mode':'unverified'})]
    for n,r in p['captures'].items():
        sid='src:'+n;aid='attempt:'+n;v=canonical({'capture':r,'projection':p['field_projections'].get(n)});rows.extend([(sid,'source_registered',{'publisher':'Vite','reference':r['url'],'origin':None,'kind':'unverified'}),(aid,'attempt_started',{'source_id':sid,'query':'scoped public documentation','seed_id':None}),*([('obs:'+n,'observation_recorded',{'attempt_id':aid,'record':n,'field':'capture_projection','value':v,'version_at':r['end'],'locator':r['url']+'#sha256='+r['sha256']})] if n!='robots' else []),('finish:'+n,'attempt_finished',{'attempt_id':aid,'status':'no_result' if n=='robots' else 'observed'})])
    url='https://github.com/vitejs/vite/blob/'+read(root/'plan.json')['publisher_revision']+'/docs/guide/index.md';v=canonical({'projection':p['field_projections']['pinned'],'git_blob':read(root/'plan.json')['source_blobs']['index.md']});rows.extend([('src:pinned','source_registered',{'publisher':'Vite','reference':url,'origin':None,'kind':'unverified'}),('attempt:pinned','attempt_started',{'source_id':'src:pinned','query':'pinned source compatibility paragraph','seed_id':None}),('obs:pinned','observation_recorded',{'attempt_id':'attempt:pinned','record':'pinned','field':'projection','value':v,'version_at':p['captures']['markdown']['end'],'locator':url}),('finish:pinned','attempt_finished',{'attempt_id':'attempt:pinned','status':'observed'}),('stop','run_stopped',{'reason':'bounded exploratory comparison, no formal claims'})]);j.append_many(rows);x=j.read();return {'head':x['head'],'observations':len(x['state']['observations']),'claims':len(x['state']['claims'])}
def configure(root):
    sr.SOURCES['vite.dev']=('vite','index.body','markdown.body','https://vite.dev/llms.txt');return root/'trace'
def run(root,runtime,weights):
    p=inspect(root);save(root/'projection.json',p);save(root/'source-ledger.json',record(root));d=configure(root);(d/'input/vite').mkdir(parents=True)
    for name in ('index.body','markdown.body'):shutil.copyfile(root/name,d/'input/vite'/name)
    shutil.copyfile(root/'trace-plan.json',d/'plan.json');sr.run(d,runtime,weights);save(d/'initial-result.json',sr.verify(d));save(d/'amendment1.json',{'prior_results_sha256':digest((d/'initial-result.json').read_bytes()),'note':'three arms preregistered; only binding previously executed bytes, no method change'});sr.run(d,runtime,weights,amended=True);return verify(root)
def verify(root):
    p=inspect(root);require(p==read(root/'projection.json'),'projection replay');j=Ledger(root/'sources-v2.sqlite').read();src=read(root/'source-ledger.json');require(j['head']==src['head'] and len(j['state']['observations'])==4 and not j['state']['claims'],'native source ledger');d=configure(root);require((d/'plan.json').read_bytes()==(root/'trace-plan.json').read_bytes(),'trace plan');require(sr.verify(d)==read(d/'initial-result.json'),'initial result binding');trials=sr.verify(d)+sr.verify(d,amended=True);citations=sr.citation_review(d);return {'projection':p,'source_ledger':src,'trials':trials,'citation_review':citations,'actual_responses':sum(x['model_response_observed'] for x in trials),'events':sum(x['events'] for x in trials),'native_journals':4,'admitted':False}
if __name__=='__main__':
    root=Path(sys.argv[2]);print(json.dumps(run(root,*map(Path,sys.argv[3:])) if sys.argv[1]=='run' else verify(root),indent=2))
