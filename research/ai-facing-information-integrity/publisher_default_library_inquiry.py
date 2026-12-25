"""Replay a publisher-licensed non-Git navigation source. No network."""
import datetime, json, re, sys
from pathlib import Path
from urllib.robotparser import RobotFileParser
from urllib.parse import urljoin,urlsplit
from lxml import html
from ngbse.ledger import Ledger,canonical
from publisher_capture_identity import identity,verify,sha

def ensure(ok,why):
    if not ok: raise ValueError(why)
def norm(s): return ' '.join(s.split())
def dt(s):return datetime.datetime.fromisoformat(s.replace('Z','+00:00'))
def headers(s,key):
    vals=re.findall(r'(?im)^'+re.escape(key)+r':\s*([^\r\n]+)',s)
    return vals[-1].strip() if vals else None
def inspect(root):
    p=json.loads((root/'plan.json').read_text()); out={}; last=None; raw={}; pace=p['pace_seconds']
    for spec in p['requests']:
        n=spec['id'];b=(root/(n+'.body')).read_bytes();raw[n]=b; h=(root/(n+'.headers')).read_text();start=(root/(n+'.start')).read_text().strip();end=(root/(n+'.end')).read_text().strip()
        url='https://'+p['host']+spec['path']; status=re.findall(r'(?m)^HTTP/[^ ]+ (\d+)',h)
        ensure(status[-1]=='200' and (root/(n+'.result')).read_text().split()==['200',url,str(len(b))] and 0<len(b)<=p['max_bytes'] and (root/(n+'.exit')).read_text()=='0','transfer receipt '+n)
        ensure(dt(p['registered_utc'])<dt(start)<dt(end) and (last is None or (dt(start)-dt(last)).total_seconds()>=pace),'paced observation '+n)
        ensure(not re.search(r'(?im)^(set-cookie|authorization):',h),'private response header'); last=end
        media=headers(h,'content-type').split(';')[0]
        ensure(media==('text/plain' if n in ('robots','index') else 'text/html'),'representation type '+n)
        out[n]=identity(url=url,media=media,observed_utc=end,raw=b,etag=headers(h,'etag'),last_modified=headers(h,'last-modified'))
        ensure(verify(out[n],b),'capture readback')
        if n=='robots':
            rules=RobotFileParser();rules.parse(b.decode().splitlines());ensure('Allow: /' in b.decode() and all(rules.can_fetch(p['user_agent'],'https://'+p['host']+r['path']) for r in p['requests']),'robots allow')
            pace=max(pace,rules.crawl_delay(p['user_agent']) or 0,rules.crawl_delay('*') or 0)
    l=html.fromstring(raw['license']); text=norm(l.text_content());ensure('The text, quizzes and interactive pieces of The Default Library are licensed under Creative Commons Attribution 4.0 International (CC BY 4.0)' in text,'text license');ensure('Images and quotations' in text and 'remain their authors' in text,'third-party exclusions')
    index=raw['index'].decode('utf-8');ensure(index.startswith('# The Default Library') and 'CC BY 4.0' in index,'publisher index')
    direct=re.findall(r'^- \[[^\]]+\]\((https://[^\s)]+)\)',index,re.M)
    d=html.fromstring(raw['human']); canonical_urls=d.xpath('//link[@rel="canonical"]/@href')
    ensure(canonical_urls==[out['human']['url']],'article canonical')
    alternates=d.xpath('//link[@rel="alternate"]/@href')
    meta=d.xpath('//time[@datetime]/@datetime|//meta[contains(@property,"published_time") or contains(@property,"modified_time")]/@content')
    ensure(not meta,'unexpected typed publisher version metadata; review')
    para=d.xpath('//p[contains(.,"what was measured")]');ensure(len(para)==1,'unique article paragraph')
    fields=['what was measured','at what pixel size','in which projection','with what error']
    passage=norm(para[0].text_content()); human={k:k in passage for k in fields}; idx={k:k in index for k in fields}
    ensure(all(human.values()) and not any(idx.values()),'selected comparison differs; review')
    ensure(out['human']['url'] not in direct and not alternates,'conditional exact article representation now available: new prospective plan required')
    return {'receipts':out,'rights':{'licence':'CC BY 4.0 publisher-authored text only','attribution':'The Default Library, '+out['human']['url'],'third_party_images_quotations_excluded':True},'source_type':'publisher-declared AI navigation index plus canonical human article','index_links_count':len(direct),'article_directly_linked':False,'advertised_article_alternate':False,'article_field_flags':human,'index_field_flags':idx,'human_paragraph_sha256':sha(passage.encode()),'article_version':None,'index_has_opaque_etag':out['index']['etag'] is not None,'fifth_request_condition_met':False,'observed_ai_navigation_artifacts':1,'admitted_content_representations':0,'loss_claimed':False,'limit':'Index is navigation, not a complete content representation; further linked categories or article Markdown were not fetched. Capture identity is not a publisher revision. No independent review or model/provider usage.'}
def record(root):
    q=inspect(root);j=Ledger.create(root/'sources.sqlite');rows=[('run','run_started',{'question':'What does an explicit non-Git publisher AI navigation artifact preserve and identify?','scope':'one licensed educational article, publisher root index and access/license evidence','max_calls':5,'mode':'unverified'})]
    for n,r in q['receipts'].items():
        rows.extend([('src:'+n,'source_registered',{'publisher':'The Default Library','reference':r['url'],'origin':None,'kind':'unverified'}),('attempt:'+n,'attempt_started',{'source_id':'src:'+n,'query':'fixed publisher public source','seed_id':None}),('obs:'+n,'observation_recorded',{'attempt_id':'attempt:'+n,'record':n,'field':'capture_identity','value':canonical(r),'version_at':r['observed_utc'],'locator':r['url']+'#sha256='+r['body_sha256']}),('finish:'+n,'attempt_finished',{'attempt_id':'attempt:'+n,'status':'observed'})])
    rows.append(('stop','run_stopped',{'reason':'conditional fifth request not authorized by observed source link; no content loss claim'}));j.append_many(rows); x=j.read();return {'head':x['head'],'observations':len(x['state']['observations']),'claims':len(x['state']['claims'])}
if __name__=='__main__':
    root=Path(sys.argv[2]); r=inspect(root)
    if sys.argv[1]=='record':r['ledger']=record(root)
    else:
        x=Ledger(root/'sources.sqlite').read();r['ledger']={'head':x['head'],'observations':len(x['state']['observations']),'claims':len(x['state']['claims'])}
    print(json.dumps(r,indent=2))
