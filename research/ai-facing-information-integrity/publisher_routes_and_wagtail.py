"""Replay Run 24 source-access boundaries and an independent publisher benchmark.
No network, no executing external tools. Anonymous CSRF values discarded before
durable storage, redacted human field projection is explicit.
"""
import csv,datetime,hashlib,json,re,sys,tomllib
from collections import Counter
from pathlib import Path
from urllib.parse import urljoin,urlsplit
from urllib.robotparser import RobotFileParser
from lxml import html
from ngbse.ledger import Ledger,canonical

def need(ok,msg):
    if not ok:raise ValueError(msg)
def read(p):return json.loads(p.read_text())
def sha(b):return hashlib.sha256(b).hexdigest()
def dt(s):return datetime.datetime.fromisoformat(s.strip().replace('Z','+00:00'))
def norm(s):return ' '.join(s.split())
def header(h,k):
    a=re.findall(r'(?im)^'+re.escape(k)+r':\s*([^\r\n]+)',h)
    return a[-1].strip() if a else None
def git_receipts(root,p,files):
    rows=read(root/'git-receipts.json')
    need(len(rows)==len(files) and {r['git_blob'] for r in rows}==set(files.values()),'git complete')
    for f,blob in files.items():
        u='https://raw.githubusercontent.com/'+p['repo']+'/'+p['revision']+'/'+f
        r=[x for x in rows if x['source']==u and x['git_blob']==blob]
        need(len(r)==1,'git locator')
        x=r[0];b=(root/x['filename']).read_bytes()
        need(x['status']==200 and len(b)==x['bytes'] and sha(b)==x['sha256'] and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==blob,'git bytes')
    return rows
def receipt(root,host,r):
    n=r['id'];b=(root/(n+'.body')).read_bytes();h=(root/(n+'.headers')).read_text();u='https://'+host+r['path']
    st=int(re.findall(r'(?m)^HTTP/[^ ]+ (\d+)',h)[-1]);start=(root/(n+'.start')).read_text().strip();end=(root/(n+'.end')).read_text().strip()
    need((root/(n+'.result')).read_text().split()==[str(st),u,str(len(b))] and (root/(n+'.exit')).read_text()=='0','receipt '+n)
    need(dt(start)<dt(end) and len(b)<=1500000 and not re.search(r'(?im)^(set-cookie|authorization):',h),'receipt bounds/privacy')
    o={'url':u,'status':st,'media':header(h,'content-type'),'start':start,'end':end,'accept':r['accept'],'body_bytes':len(b),'stored_body_sha256':sha(b),'location':header(h,'location'),'vary':header(h,'vary')}
    for k in ('headers','body'):
        q=root/(n+'.'+k+'-redaction.json')
        if q.exists():
            red=read(q);need(red['redacted_'+('header' if k=='headers' else 'body')+'_sha256']==sha((root/(n+'.'+k)).read_bytes()),'redacted bytes')
            o[k+'_redaction']=red
    return o
def route(root,host,requests,registered):
    rec={};last=None;rp=None
    for r in requests:
        n=r['id'];o=receipt(root,host,r)
        need(dt(registered)<dt(o['start']) and (last is None or (dt(o['start'])-dt(last)).total_seconds()>=5),'prereg/pacing')
        if n=='robots' and o['status']==200:
            rp=RobotFileParser();rp.parse((root/'robots.body').read_text().splitlines())
        if n!='robots':need(rp is not None and rp.can_fetch('NGBSE-Research/1.0',o['url']),'robots permission')
        rec[n]=o;last=o['end']
    return rec
def gov(root):
    p=read(root/'plan.json');a=read(root/'amendment1.json');rows=git_receipts(root,p,{**p['source_files'],**a['files']})
    for row in rows:
        cutoff=a['registered_utc'] if row['git_blob'] in a['files'].values() else p['registered_utc']
        need(dt(cutoff)<dt(row['started_utc'])<dt(row['observed_utc']),'source registration')
    reuse=tomllib.loads((root/'git-REUSE.toml').read_text())
    need(any(x['path']=='**' and x['SPDX-License-Identifier']=='EUPL-1.2' for x in reuse['annotations']),'explicit global rights')
    article='docs/ai/standaarden/llms-txt.md'
    need(all(not article.startswith(x['path'].split('*')[0]) for x in reuse['annotations'] if isinstance(x['path'],str) and x['path']!='**'),'no article matching rights exception')
    rec=route(root,p['host'],p['requests'][:1],p['registered_utc'])
    need(rec['robots']['status']==404 and rec['robots']['media'].startswith('text/html'),'expected access outcome')
    need(not any((root/(k+'.body')).exists() for k in ('index','human','markdown')),'no subsequent requests')
    return {'receipts':rec,'pinned_files':rows,'per_file_rights':'EUPL-1.2 via REUSE global path; proprietary fonts/images explicitly separate','article_origin_unobserved':True,'stop_reason':'404 robots under prospectively strict explicit-200 gate; not a robots denial or evidence of missing article'}
def nav(root):
    p=read(root/'plan.json');a=read(root/'amendment1.json');req=p['requests']+[a['request']]
    rec=route(root,p['host'],req,p['registered_utc'])
    need(all(rec[k]['status']==200 for k in ('robots','license','index','library')) and rec['category']['status']==307,'route receipt statuses')
    need(dt(rec['library']['end'])<dt(a['registered_utc'])<dt(rec['category']['start']) and a['source_body_sha256']==rec['library']['stored_body_sha256'],'amended observed source')
    need('https://defaultlibrary.org/library/' in (root/'index.body').read_text(),'observed index link')
    license=norm(html.fromstring((root/'license.body').read_bytes()).text_content());need('The text, quizzes and interactive pieces of The Default Library are licensed under Creative Commons Attribution 4.0 International (CC BY 4.0)' in license,'explicit license')
    d=html.fromstring((root/'library.body').read_bytes());links=d.xpath('//a[h3[normalize-space(.)="What Each Major Knows III"]]/@href')
    need(len(links)==1 and urljoin(rec['library']['url'],links[0])==rec['category']['url'],'unique link')
    dest=urljoin(rec['category']['url'],rec['category']['location']);need(urlsplit(dest).hostname==p['host'] and dest.endswith('/section/36-what-each-major-knows-iii/'),'same-origin observed redirect')
    need(rec['category']['body_bytes']==0 and not (root/'article.body').exists(),'do not follow redirect')
    return {'receipts':rec,'index_to_library_observed':True,'library_to_category_observed':True,'category_redirect_resolved':dest,'redirect_followed':False,'target_article_retrieved':False,'limit':'307 is route transition, not absence/content loss. Stop per no-redirect preregistration. No production agent activity.'}
MARKERS=('Every page of the guide has a Markdown version','without the site’s navigation, layout, and styling','Content negotiation:','Page URL:','best place for an agent to start','We host a public Model Context Protocol (MCP) server','same capabilities to search and read the site’s contents efficiently over WebMCP','The API is read-only and public','Agentic Resource Discovery Specification')
def mdtext(s):return norm(re.sub(r'\[([^\]]+)\]\([^\n)]*\)',r'\1',s).replace('**',''))
def benchmark(root):
    with (root/'6-benchmark.csv').open() as f:rows=list(csv.DictReader(f))
    need(len(rows)==66 and len({r['job'] for r in rows})==66 and all(int(r['expected'])==99 and 0<=int(r['passed'])<=int(r['graded'])<=int(r['finished'])<=int(r['expected']) for r in rows),'aggregate row bounds')
    arms={}; pairs={}
    for r in rows:
        k,arm=r['job'].rsplit('--',1);pairs.setdefault(k,{})[arm]=int(r['passed'])
        a=arms.setdefault(arm,{'job_rows':0,'expected':0,'finished':0,'graded':0,'passed':0})
        a['job_rows']+=1
        for f in ('expected','finished','graded','passed'):a[f]+=int(r[f])
    m=[v for v in pairs.values() if 'native' in v and 'native+mcp' in v]
    inventory=read(root/'7-inventory.json');need(sum(inventory['phases'].values())==inventory['attempts'] and inventory['traces_present']<=inventory['attempts'],'inventory bounds')
    return {'job_rows':len(rows),'expected':sum(a['expected'] for a in arms.values()),'finished':sum(a['finished'] for a in arms.values()),'graded':sum(a['graded'] for a in arms.values()),'passed':sum(a['passed'] for a in arms.values()),'arms':arms,'matched_native_mcp_pairs':len(m),'matched_expected_per_arm':len(m)*99,'matched_native_passed':sum(v['native'] for v in m),'matched_mcp_passed':sum(v['native+mcp'] for v in m),'matched_direction':dict(Counter('higher' if v['native+mcp']>v['native'] else 'lower' if v['native+mcp']<v['native'] else 'same' for v in m)),'reported_attempt_inventory':inventory['attempts'],'reported_saved_trajectories':inventory['traces_present'],'reported_missing_trajectories':inventory['attempts']-inventory['traces_present'],'reported_events':inventory['events'],'limits':'Recomputed published aggregate CSV and checked inventory arithmetic, not replayed independent grading, underlying trajectories or causal conclusion. Arms differ across harness/model batches and dates. Not NGBSE trial counts.'}
def wagtail(root):
    p=read(root/'plan.json'); rows=git_receipts(root,p,p['files'])
    need(all(dt(p['registered_utc'])<dt(r['started_utc'])<dt(r['observed_utc']) for r in rows),'git prereg')
    rec=route(root,p['origin_host'],p['requests'],p['registered_utc'])
    need(all(x['status']==200 for x in rec.values()) and rec['negotiated']['media'].startswith('text/markdown') and rec['human']['media'].startswith('text/html'),'document negotiation')
    need('ai-input=yes' in (root/'robots.body').read_text() and (root/'robots.body').read_bytes()==(root/'2-robots.txt').read_bytes(),'robots content')
    src=(root/'3-documentation-formats.md').read_text(); m=(root/'negotiated.body').read_text(); h=html.fromstring((root/'human.body').read_bytes())
    main=h.xpath('//main');need(len(main)==1,'human scope'); human=norm(main[0].text_content())
    need('CC0 1.0 Universal' in human and 'CC0 1.0 Universal' in src and 'CC0 1.0 Universal' in m,'content rights')
    need(rec['human']['body_redaction']['main_paragraph_and_list_projection_unchanged'] and len(h.xpath('//input[@name="csrfmiddlewaretoken" and not(translate(@value,"0",""))]'))==1,'human privacy redaction')
    need('Accept' in rec['negotiated']['vary'] and 'Accept' in rec['human']['vary'],'Vary support')
    article_url=rec['human']['url'];alt=h.xpath('//link[@rel="alternate" and starts-with(@type,"text/markdown")]/@href')
    need(alt==[article_url+'markdown/'] and article_url+'markdown/' in (root/'index.body').read_text(),'publisher direct alternate and index')
    flags={k:{'git':k in mdtext(src),'human':k in human,'markdown':k in mdtext(m.split('## Site Map',1)[0])} for k in MARKERS}
    need(all(all(x.values()) for x in flags.values()),'scope flags changed')
    need('llms-full.txt' not in src and 'llms-full.txt' not in human and 'llms-full.txt' not in m,'whole-guide explicit field')
    site=m.split('## Site Map',1);need(len(site)==2 and 'Here is a list of every page of this guide' in site[1] and 'Here is a list of every page of this guide' not in src and 'Here is a list of every page of this guide' not in human,'sitemap delivered')
    mapbytes=len(('## Site Map'+site[1]).encode());mdbytes=len(m.encode())
    need(mdbytes==rec['negotiated']['body_bytes'],'markdown bytes')
    need("last_modified: '2026-11-06'" in src and 'last_modified: "2026-12-22"' in m and 'Last updated: Dec. 22, 2026' in human,'version date distinction')
    return {'receipts':rec,'pinned_files':rows,'current_article_cc0':True,'selected_field_flags':flags,'current_human_and_markdown_declared_updated':'2026-12-22','pinned_source_declared_updated':'2026-11-06','current_markdown_byte_matches_pinned':False,'documented_whole_guide_full_text_mentioned':{'git':False,'human':False,'markdown':False},'site_map_bytes':mapbytes,'markdown_bytes':mdbytes,'site_map_fraction':mapbytes/mdbytes,'site_map_link_lines':len(re.findall(r'(?m)^\s*- \[[^\]]+\]\(https://',site[1])),'direct_alternate_not_retrieved':alt[0],'content_identity':'selected field preservation; distinct current document date vs pinned comparison; no deployment revision claim','benchmark':benchmark(root),'formal_finding_confirmed':False}
def led(root,rec,publisher):
    j=Ledger.create(root/'sources.sqlite');rows=[('run','run_started',{'question':'Compare prospectively bounded source representations and access outcomes','scope':publisher,'max_calls':len(rec),'mode':'unverified'})];sources={}
    for n,r in rec.items():
        u=r['url'];sid=sources.get(u)
        if sid is None:sid='src:'+n;sources[u]=sid;rows.append((sid,'source_registered',{'publisher':publisher,'reference':u,'origin':None,'kind':'unverified'}))
        aid='attempt:'+n;rows.append((aid,'attempt_started',{'source_id':sid,'query':'fixed publisher route, accept '+r['accept'],'seed_id':None}))
        if r['status']==200:rows.append(('obs:'+n,'observation_recorded',{'attempt_id':aid,'record':n,'field':'capture_projection','value':canonical(r),'version_at':r['end'],'locator':u+'#sha256='+r['stored_body_sha256']}))
        rows.append(('finish:'+n,'attempt_finished',{'attempt_id':aid,'status':'observed' if r['status']==200 else 'no_result'}))
    rows.append(('stop','run_stopped',{'reason':'bounded public-source comparison; no causal claims'}));j.append_many(rows);x=j.read();return {'head':x['head'],'observations':len(x['state']['observations']),'claims':len(x['state']['claims'])}
if __name__=='__main__':
    base=Path(sys.argv[2]);results={}
    for k,fn,pub in (('government',gov,'developer.overheid.nl'),('navigation',nav,'The Default Library'),('wagtail',wagtail,'Wagtail guide')):
        root=base/k;r=fn(root)
        if sys.argv[1]=='record':r['ledger']=led(root,r['receipts'],pub)
        else:
            x=Ledger(root/'sources.sqlite').read();r['ledger']={'head':x['head'],'observations':len(x['state']['observations']),'claims':len(x['state']['claims'])}
        results[k]=r
    print(json.dumps(results,indent=2))
