"""Bounded actual publisher callout comparison; no network during replay."""
import datetime,hashlib,json,re,sys
from pathlib import Path
from html.parser import HTMLParser
from urllib.robotparser import RobotFileParser
from ngbse.ledger import Ledger,canonical

def need(x,m):
    if not x:raise ValueError(m)
def read(p):return json.loads(p.read_text())
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def dt(v):return datetime.datetime.fromisoformat(v.replace('Z','+00:00'))
def norm(t):return ' '.join(t.replace('`','').replace('**','').split()).casefold()
class Main(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.main=False;self.skip=0;self.data=[];self.h1=False;self.title=[]
    def handle_starttag(self,tag,attrs):
        if tag=='main':self.main=True
        if tag in ('script','style','noscript'):self.skip+=1
        if tag=='h1' and self.main:self.h1=True
    def handle_endtag(self,tag):
        if tag=='main':self.main=False
        if tag in ('script','style','noscript') and self.skip:self.skip-=1
        if tag=='h1':self.h1=False
    def handle_data(self,data):
        if self.main and not self.skip:self.data.append(data)
        if self.h1 and not self.skip:self.title.append(data)
def inspect(root):
    p=read(root/'plan.json');need(p['unit']=='shadcn.com' and len(p['requests'])==4,'plan')
    for n,h in p['source_blobs'].items():need(blob((root/n).read_bytes())==h,'source blob '+n)
    need('associated documentation files' in (root/'LICENSE.md').read_text() and 'MIT License' in (root/'LICENSE.md').read_text(),'MIT scope')
    need('source: "/docs/:path*.md"' in (root/'next.config.mjs').read_text() and 'destination: "/llm/:path*"' in (root/'next.config.mjs').read_text(),'route')
    need('processMdxForLLMs' in (root/'route.ts').read_text() and 'page.data.getText("raw")' in (root/'route.ts').read_text(),'source processing')
    receipts={};last=None
    for row in p['requests']:
        n=row['id']; raw=(root/(n+'.body')).read_bytes();headers=(root/(n+'.headers')).read_text();status=int(re.findall(r'(?m)^HTTP/[^ ]+ (\d+)',headers)[-1]);typ=re.findall(r'(?im)^content-type:\s*(.+)',headers)[-1].strip();result=(root/(n+'.result')).read_text();start=(root/(n+'.start')).read_text();end=(root/(n+'.end')).read_text();need(status==200 and result.startswith('200 ') and int(result.split()[-1])==len(raw)<1500000 and (root/(n+'.exit')).read_text()=='0','HTTP '+n);need(dt(p['registered_utc'])<dt(start)<dt(end) and (last is None or (dt(start)-dt(last)).total_seconds()>=3),'time');last=end
        need(not re.search(r'(?im)^(set-cookie|authorization):',headers),'private header');age=re.findall(r'(?im)^age:\s*(\d+)',headers);cache=re.findall(r'(?im)^x-vercel-cache:\s*(.+)',headers);receipts[n]={'url':'https://ui.shadcn.com'+row['path'],'status':status,'media':typ,'sha256':sha(raw),'bytes':len(raw),'start':start,'end':end,'accept':row['accept'],'age_seconds':int(age[-1]) if age else None,'cache_status':cache[-1].strip() if cache else None}
        need(typ.startswith('text/html' if n=='human' else 'text/markdown' if n=='md' else 'text/plain'),'media '+n)
    rp=RobotFileParser();rp.parse((root/'robots.body').read_text().splitlines());need(all(rp.can_fetch('NGBSE-Research/1.0',x['url']) for x in receipts.values()),'robots')
    doc=Main();doc.feed((root/'human.body').read_text());need(norm(' '.join(doc.title))=='components.json','scope title');source=(root/'components-json.mdx').read_text();md=(root/'md.body').read_text();i=(root/'index.body').read_text();plain=norm(' '.join(doc.data));texts={'pinned_source':norm(source),'human_main':plain,'markdown':norm(md),'index':norm(i)};fields={n:{k:norm(v) in t for k,v in p['preselected_fields'].items()} for n,t in texts.items()}
    need(all(fields['pinned_source'].values()),'source field projection'); need(all(fields['human_main'].values()) and all(fields['markdown'].values()),'comparison changed; preserve observation')
    need(not any(fields['index'].values()),'index is a navigation map with more facts than planned');need('https://ui.shadcn.com/docs/components-json)' in i,'index destination');need('<Callout' in source and '<Callout' in md,'callout syntax')
    exact={'md':(root/'components-json.mdx').read_bytes()==(root/'md.body').read_bytes(),'index':(root/'llms.txt').read_bytes()==(root/'index.body').read_bytes()};need(all(exact.values()),'source equality');return {'receipts':receipts,'fields':fields,'exact_pinned_sources':exact,'published_index_links_human_url':True,'callout_markup_preserved':True,'explicit_robots_permission':True,'count_usable_representations':1,'unadmitted_index':1,'limitations':['One field-selected page; no all-site fidelity claim. Human HTML response reports STALE and nonzero Age; timing of origin publication not established. No link followed beyond fixed documented publisher paths, and no production agent or action.']}
def record(root):
    q=inspect(root);j=Ledger.create(root/'sources.sqlite');rows=[('run','run_started',{'question':'Are selected configuration requirements and warnings delivered through direct Markdown?','scope':'one licensed public page and index','max_calls':4,'mode':'unverified'})]
    for n,r in q['receipts'].items():
        rows.extend([('src:'+n,'source_registered',{'publisher':'shadcn/ui','reference':r['url'],'origin':None,'kind':'unverified'}),('attempt:'+n,'attempt_started',{'source_id':'src:'+n,'query':'fixed publisher public source','seed_id':None}),('obs:'+n,'observation_recorded',{'attempt_id':'attempt:'+n,'record':n,'field':'capture_projection','value':canonical({'capture':r,'fields':q['fields'].get('human_main' if n=='human' else 'markdown' if n=='md' else n)}),'version_at':r['end'],'locator':r['url']+'#sha256='+r['sha256']}),('finish:'+n,'attempt_finished',{'attempt_id':'attempt:'+n,'status':'observed'})])
    rows.append(('stop','run_stopped',{'reason':'bounded actual content comparison, no formal claims'}));j.append_many(rows);x=j.read();return {'head':x['head'],'observations':len(x['state']['observations']),'claims':len(x['state']['claims'])}
if __name__=='__main__':
    r=Path(sys.argv[2]);x=inspect(r)
    if sys.argv[1]=='record':x['ledger']=record(r)
    else:
        q=Ledger(r/'sources.sqlite').read();x['ledger']={'head':q['head'],'observations':len(q['state']['observations']),'claims':len(q['state']['claims'])}
    print(json.dumps(x,indent=2))
