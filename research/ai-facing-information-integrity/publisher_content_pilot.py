"""Validate a narrowly scoped live browser projection against pinned publisher bytes.

This is not a crawler. Observations are exact selected fields as displayed, not
raw origin HTTP responses or a claim that entire documents are byte-identical.
No content is executed. Explicit summary omissions are not loss claims.
"""
from __future__ import annotations
import hashlib, html, json, re, subprocess
from pathlib import Path
from ngbse.ledger import Ledger,canonical

KEYS=('mcp','a2a')
FIELDS=('status','firstReleased','judgement','judgementReason')
HOST='https://www.data-landscape.com/'
FILES=('LICENSE','robots.txt','standards.json','llms.txt','llms-full.txt',*(f'standards/{k}/index.html' for k in KEYS))

def sha(raw): return hashlib.sha256(raw).hexdigest()
def read_pinned(repo,revision):
    if not re.fullmatch('[a-f0-9]{40}',revision):raise ValueError('exact publisher revision required')
    return {f:subprocess.check_output(['git','-C',str(repo),'show',revision+':'+f],timeout=10) for f in FILES}

def ensure(x,msg):
    if not x:raise ValueError(msg)

def dst_fields(source):
    return {f:source[f] for f in FIELDS}

def fields_for_html(t):
    pairs={html.unescape(k):html.unescape(v) for k,v in re.findall(r'<dt[^>]*>([^<]+)</dt>\s*<dd[^>]*>([^<]+)</dd>',t)}
    callout=re.search(r'<p[^>]*>Judgement: ([^<]+)</p>\s*<p[^>]*>([^<]+)</p>',t)
    ensure(callout is not None,'missing human judgement')
    return {'status':pairs['Status'],'firstReleased':int(pairs['First released']),'judgement':html.unescape(callout[1]),'judgementReason':html.unescape(callout[2])}

def compare(plan,capture,raw):
    ensure(set(raw)==set(FILES),'pinned file coverage')
    ensure(plan['preselected_records']==list(KEYS) and plan['origin_host']=='www.data-landscape.com','frozen scope')
    ensure(b'MIT License' in raw['LICENSE'] and b'Copyright (c) 2026 Entropy Data' in raw['LICENSE'],'publisher license outside scope')
    ensure(hashlib.sha1(b'blob '+str(len(raw['LICENSE'])).encode()+b'\0'+raw['LICENSE']).hexdigest()==plan['license_git_blob'],'publisher license blob mismatch')
    texts={k:v.decode('utf-8') for k,v in raw.items()}
    ensure(capture['robots']['url']==HOST+'robots.txt' and capture['robots']['text']==texts['robots.txt'] and 'User-agent: *\nAllow: /' in texts['robots.txt'],'robots permission unverified')
    ensure(capture['json']['url']==HOST+'standards.json' and capture['short']['url']==HOST+'llms.txt' and capture['full']['url']==HOST+'llms-full.txt','unexpected origin address')
    for key,path in [('json','standards.json'),('short','llms.txt'),('full','llms-full.txt')]:
        ensure(capture[key]['visible_text_utf16_units']==len(texts[path].encode('utf-16-le'))//2,'live visible length differs from repository; revision unresolved')
    data=json.loads(texts['standards.json']);out=[]
    for key in KEYS:
        origin=dst_fields(data[key]);human=capture['html'][key];ensure(human['url']==HOST+f'standards/{key}/','unexpected human URL')
        ensure(dst_fields(human)==origin==capture['json']['records'][key]==fields_for_html(texts[f'standards/{key}/index.html']),'canonical and human projection differ')
        line=capture['short']['records'][key];lines=[l for l in texts['llms.txt'].splitlines() if l.startswith(f'- [{key.upper()}](')]
        ensure(lines==[line],'short line differs from pinned source')
        full_section=re.search(r'^## '+key.upper()+r' — .*?\n(.*?)(?=^#{1,2} |\Z)',texts['llms-full.txt'],re.M|re.S)
        ensure(full_section is not None,'missing full section')
        fulllines=[f"- Status: {origin['status']}",f"- First released: {origin['firstReleased']}",f"- Judgement: {origin['judgement']} — {origin['judgementReason']}"]
        ensure(fulllines==capture['full']['records'][key] and all(l in full_section[1].splitlines() for l in fulllines),'full fields differ from pinned source')
        ensure(f"**{origin['judgement']} — {origin['judgementReason']}**" in line,'short judgement differs')
        absent=['status','firstReleased'] if 'Status:' not in line and 'First released:' not in line else []
        ensure(len(absent)==2,'short scope differs from expected; review')
        out.append({'record':key,'origin':origin,'short_explicit_fields':['judgement','judgementReason'],'short_unlabelled_fields':absent,'full_explicit_fields':list(FIELDS),'short_line_sha256':sha(line.encode()),'full_projection_sha256':sha(canonical(fulllines).encode()),'human_projection_sha256':sha(canonical(dst_fields(human)).encode())})
    return {'publisher_revision':plan['pinned_commit'],'source_files':{k:{'bytes':len(v),'sha256':sha(v)} for k,v in raw.items()},'records':out,'matched_selected_comparisons':len(out)*3,'targeted_domains':1,'usable_ai_representations':2,'coverage':'two preselected record projections; full live body identity and raw transport unverified','classification':'intentional summary granularity; no harmful loss or production effect established','confirmed_findings':0}

def native_ledger(result,capture,path):
    entries=[('run','run_started',{'question':'Compare current public author-declared AI representations to canonical and human-visible fields','scope':'two preselected records, one targeted publisher','max_calls':6,'mode':'unverified'})]
    for label,rep in [('json',capture['json']),('short',capture['short']),('full',capture['full']),*((k,capture['html'][k]) for k in KEYS)]:
        sid='src:'+label;aid='attempt:'+label;entries.extend([(sid,'source_registered',{'publisher':'Entropy Data','reference':rep['url'],'origin':None,'kind':'unverified'}),(aid,'attempt_started',{'source_id':sid,'query':'Exact selected live browser projection','seed_id':None})])
        for k,value in (rep['records'].items() if 'records' in rep else [(label,dst_fields(rep))]):
            value=canonical(value);oid='obs:'+sha(canonical([aid,k,value]).encode())
            # Ledger requires a timestamp. This is the version of the captured
            # projection event, not the publisher's source revision timestamp.
            entries.append((oid,'observation_recorded',{'attempt_id':aid,'record':k,'field':'browser_projection','value':value,'version_at':rep['observed_at'],'locator':rep['url']+'#projection-sha256='+sha(value.encode())}))
        entries.append(('done:'+label,'attempt_finished',{'attempt_id':aid,'status':'observed'}))
    entries.append(('stop','run_stopped',{'reason':'Scoped comparison complete; no inference of causal loss'}))
    j=Ledger.create(path);j.append_many(entries);r=j.read();ensure(not r['state']['claims'],'unexpected claim');return {'head':r['head'],'observations':len(r['state']['observations']),'claims':0}

if __name__=='__main__':
    import sys
    p,c,repo,out=map(Path,sys.argv[1:]);plan=json.loads(p.read_bytes());capture=json.loads(c.read_bytes());result=compare(plan,capture,read_pinned(repo,plan['pinned_commit']));out.mkdir(mode=0o700,parents=True,exist_ok=False)
    (out/'browser-projection.json').write_bytes(c.read_bytes());(out/'plan.json').write_bytes(p.read_bytes());(out/'LICENSE').write_bytes(read_pinned(repo,plan['pinned_commit'])['LICENSE']);result['ledger']=native_ledger(result,capture,out/'journal.sqlite');(out/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
