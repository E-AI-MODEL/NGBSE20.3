"""Replay a bounded exact archive inquiry. No network operations."""
import hashlib,json,re
from pathlib import Path
from ngbse.ledger import Ledger,canonical
def sha(x):return hashlib.sha256(x).hexdigest()
def verify(root):
    plan=json.loads((root/'archive_zod_plan.json').read_text());out=[]
    for kind,url in zip(('short','full'),plan['endpoints'],strict=True):
        body=(root/(kind+'.body')).read_bytes();headers=(root/(kind+'.headers')).read_text();status,n=map(int,(root/(kind+'.result')).read_text().split());start=(root/(kind+'.start')).read_text().strip();end=(root/(kind+'.end')).read_text().strip()
        if int(re.findall(r'(?m)^HTTP/[^ ]+ (\d+)',headers)[-1])!=status or len(body)!=n or not plan['registered_utc'][:19] < start < end:raise ValueError('capture receipt')
        if kind=='short':
            if status!=404 or json.loads(body).get('message')!='No Captures found for: https://zod.dev/llms.txt':raise ValueError('unexpected archive result')
            outcome='no_result_in_exact_index'
        else:
            if status!=504:raise ValueError('unexpected archive response')
            outcome='gateway_timeout'
        out.append({'url':url,'status':status,'bytes':n,'sha256':sha(body),'start':start,'end':end,'outcome':outcome,'origin_absence_inferred':False})
    if out[0]['end']>=out[1]['start']:raise ValueError('ordering')
    return out
def record(root):
    rows=[('run','run_started',{'question':'Can the exact historical AI representations be retrieved from the July 2026 Common Crawl index?','scope':'two fixed archive requests; no origin traffic','max_calls':4,'mode':'unverified'})]
    for i,rec in enumerate(verify(root)):
        sid='src:'+str(i);aid='attempt:'+str(i);url=rec['url'];rows.extend([(sid,'source_registered',{'publisher':'Common Crawl','reference':url,'origin':None,'kind':'unverified'}),(aid,'attempt_started',{'source_id':sid,'query':'historical exact URL index lookup','seed_id':None}),('finish:'+str(i),'attempt_finished',{'attempt_id':aid,'status':'no_result' if rec['status']==404 else 'error'})])
    rows.append(('stop','run_stopped',{'reason':'no exact archive locators; no WARC requests or inference of origin absence'}));j=Ledger.create(root/'archive.sqlite');j.append_many(rows);r=j.read();return {'head':r['head'],'attempts':len(r['state']['attempts']),'claims':len(r['state']['claims']),'observations':len(r['state']['observations'])}
if __name__=='__main__':
    import sys
    p=Path(sys.argv[2]);print(json.dumps(record(p) if sys.argv[1]=='record' else verify(p),indent=2))
