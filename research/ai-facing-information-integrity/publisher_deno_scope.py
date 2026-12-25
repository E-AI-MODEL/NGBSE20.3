"""Read-only verified observations from a frozen narrow publisher scope.
No external request or model execution during replay. URL resolution is not access.
"""
import datetime,hashlib,json,re,sys
from pathlib import Path
from urllib.parse import urljoin,urlsplit
from urllib.robotparser import RobotFileParser
from html.parser import HTMLParser
from ngbse.ledger import Ledger,canonical

def need(ok,msg):
    if not ok: raise ValueError(msg)
def read(p): return json.loads(p.read_text())
def sha(b): return hashlib.sha256(b).hexdigest()
def blob(b): return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def dt(v): return datetime.datetime.fromisoformat(v.replace('Z','+00:00'))
class Doc(HTMLParser):
    def __init__(self): super().__init__(convert_charrefs=True); self.links=[];self.bases=[];self.text=[];self.note=[];self.in_note=False
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='link' and a.get('rel')=='alternate' and a.get('type')=='text/markdown': self.links.append(a.get('href'))
        if tag=='base': self.bases.append(a.get('href'))
        if tag=='aside' and a.get('aria-label')=='Deno Deploy sunset notice': self.in_note=True
    def handle_endtag(self,tag):
        if tag=='aside': self.in_note=False
    def handle_data(self,data):
        self.text.append(data)
        if self.in_note:self.note.append(data)

def inspect(root):
    p=read(root/'plan.json'); h=read(root/'history-projection.json'); trees=h['trees']; prev=trees[p['historical_parent']]['paths']; intro=trees[p['history_revision']]['paths']; curr=trees[p['publisher_revision']]['paths'];
    need(all(t['complete'] for t in trees.values()),'tree coverage'); need(prev['_components/DeploySunset.tsx'] is None and intro['_components/DeploySunset.tsx'] is not None,'introduction');
    files={'intro-DeploySunset.tsx':intro['_components/DeploySunset.tsx'],'intro-doc.tsx':intro['_includes/doc.tsx'],'previous-doc.tsx':prev['_includes/doc.tsx'],'DeploySunset.tsx':curr['_components/DeploySunset.tsx'],'doc.tsx':curr['_includes/doc.tsx'],'layout.tsx':curr['_includes/layout.tsx'],'markdownSource.ts':curr['middleware/markdownSource.ts'],'subhosting-index.md':curr['subhosting/index.md'],'current-config.ts':curr['_config.ts'],'frameworks.md':curr['deploy/reference/frameworks.md'],'backup.md':curr['deploy/kv/backup.md'],'LICENSE':'3b1931854b5dfb874b6386435794c78dade72aa2'}
    for name,b in files.items(): need(blob((root/name).read_bytes())==b,'source blob '+name)
    need((root/'LICENSE').read_text().startswith('MIT License'),'license'); need('data.comp.DeploySunset' not in (root/'previous-doc.tsx').read_text() and 'data.comp.DeploySunset' in (root/'intro-doc.tsx').read_text(),'layout delta');
    intro_changes=next(c for c in h['commits'] if c['sha']==p['history_revision']);need(intro_changes['parent']==p['historical_parent'] and {x['path'] for x in intro_changes['changed_paths']}=={'_components/DeploySunset.tsx','_includes/doc.tsx','deploy_sunset_test.ts'},'introduced paths')
    # The source record did not need to change. Actual historical served pages are unobserved.
    for path in ('deploy/reference/frameworks.md','deploy/kv/backup.md','middleware/markdownSource.ts'): need(prev[path]==intro[path]==curr[path],'stable blob '+path)
    need('"/subhosting/"' in (root/'DeploySunset.tsx').read_text(),'current scope');need('`/${data.page.sourcePath}`' in (root/'layout.tsx').read_text(),'index URL expression');need('Deno.copyFile(entry.path, destPath)' in (root/'current-config.ts').read_text(),'source-copy code');
    receipts={};last=None
    for row in p['requests'][:2]:
        n=row['id']; raw=(root/(n+'.body')).read_bytes();headers=(root/(n+'.headers')).read_text();status=int(re.findall(r'(?m)^HTTP/[^ ]+ (\d+)',headers)[-1]);typ=re.findall(r'(?im)^content-type:\s*(.+)',headers)[-1].strip();result=(root/(n+'.result')).read_text();start=(root/(n+'.start')).read_text();end=(root/(n+'.end')).read_text();need(status==200 and result.startswith('200 ') and int(result.split()[-1])==len(raw)<1500000 and (root/(n+'.exit')).read_text()=='0','HTTP '+n); need(dt(p['registered_utc'])<dt(start)<dt(end) and (last is None or (dt(start)-dt(last)).total_seconds()>=3),'time');last=end
        need(not re.search(r'(?im)^(set-cookie|authorization):',headers),'private header');receipts[n]={'url':'https://docs.deno.com'+row['path'],'status':status,'media':typ,'sha256':sha(raw),'bytes':len(raw),'start':start,'end':end,'accept':row['accept']}
    rp=RobotFileParser();rp.parse((root/'robots.body').read_text().splitlines());need(all(rp.can_fetch('NGBSE-Research/1.0','https://docs.deno.com'+x['path']) for x in p['requests']),'robots'); need(receipts['robots']['media'].startswith('text/plain') and receipts['subhosting-human']['media'].startswith('text/html'),'media')
    doc=Doc();doc.feed((root/'subhosting-human.body').read_text());need(not doc.bases and len(doc.links)==1,'base and link'); link=doc.links[0];resolved=urljoin(receipts['subhosting-human']['url'],link);need(link=='//subhosting/index.md' and urlsplit(resolved).hostname=='subhosting','wrong authority');need(not (root/'subhosting-md.body').exists(),'conditional request must not execute');
    n=' '.join(' '.join(doc.note).split());body=' '.join(' '.join(doc.text).split()); fields=p['preselected_fields'];need(fields['notice'] in n and fields['continuity'] in n and fields['body_marker'] in body,'human notice + body');
    comparison={}
    for scope in ('frameworks','backup'):
        d=Doc(); raw=(root/(scope+'-human.body')).read_bytes(); d.feed(raw.decode()); md=(root/(scope+'-md.body')).read_bytes(); note=' '.join(' '.join(d.note).split());need(fields['notice'] in note and fields['continuity'] in note and fields['notice'] not in md.decode() and fields['continuity'] not in md.decode(),'earlier scope '+scope);need(md==(root/(scope+'.md')).read_bytes(),'previous md matches source');need(len(d.links)==1 and urlsplit(urljoin('https://docs.deno.com/',d.links[0])).hostname=='docs.deno.com','prior alternate');comparison[scope]={'html_sha256':sha(raw),'markdown_sha256':sha(md),'alternate':d.links[0]}
    a=dt(h['announcement']['publication_date']+'T00:00:00Z').date();t=dt(intro_changes['time']).date();obs=dt(receipts['subhosting-human']['end']).date()
    return {'receipts':receipts,'source_blobs':files,'history':{'announcement':h['announcement'],'intro_commit':intro_changes,'unchanged_paths':['deploy/reference/frameworks.md','deploy/kv/backup.md','middleware/markdownSource.ts'],'calendar_days_announcement_to_commit':(t-a).days,'calendar_days_commit_to_observation':(obs-t).days,'historical_live_delivery_observed':False},'scope':{'raw_href':link,'resolved_authority':urlsplit(resolved).hostname,'resolved_is_same_origin':False,'base_elements':0,'alternate_attempted':False,'planned_same_origin_markdown_attempted':False,'human_selected_fields_present':3,'pinned_subhosting_source_notice_present':fields['notice'] in (root/'subhosting-index.md').read_text(),'route_reason':'literal alternate is network-path reference; no request to it or substitute after mismatch','prior_pairs':comparison},'no_production_agent_or_action':True}
def record(root):
    q=inspect(root);j=Ledger.create(root/'sources.sqlite');rows=[('run','run_started',{'question':'When did the notice enter the chain, and does the Subhosting alternate resolve to its publisher?','scope':'two authorized fixed public requests, prior captures, pinned public Git source','max_calls':3,'mode':'unverified'})]
    for n,r in q['receipts'].items():
        rows.extend([('src:'+n,'source_registered',{'publisher':'Deno','reference':r['url'],'origin':None,'kind':'unverified'}),('attempt:'+n,'attempt_started',{'source_id':'src:'+n,'query':'fixed publisher public source','seed_id':None}),('obs:'+n,'observation_recorded',{'attempt_id':'attempt:'+n,'record':n,'field':'capture_projection','value':canonical({'capture':r,'scope':q['scope'] if n=='subhosting-human' else None}),'version_at':r['end'],'locator':r['url']+'#sha256='+r['sha256']}),('finish:'+n,'attempt_finished',{'attempt_id':'attempt:'+n,'status':'observed'})])
    rows.append(('stop','run_stopped',{'reason':'conditional alternate mismatch; no additional request'}));j.append_many(rows);x=j.read();return {'head':x['head'],'observations':len(x['state']['observations']),'claims':len(x['state']['claims'])}
if __name__=='__main__':
    p=Path(sys.argv[2]); r=inspect(p)
    if sys.argv[1]=='record': r['ledger']=record(p)
    else:
        x=Ledger(p/'sources.sqlite').read();r['ledger']={'head':x['head'],'observations':len(x['state']['observations']),'claims':len(x['state']['claims'])}
    print(json.dumps(r,indent=2))
