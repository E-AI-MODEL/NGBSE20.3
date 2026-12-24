"""Scoped FastMCP index comparison and local deterministic source-choice control.
No publisher/model code executed. No URL retrieved during the control.
"""
import hashlib,json,re,sys
from datetime import datetime,timezone
from pathlib import Path
from ngbse.ledger import Ledger,canonical
from ngbse import seeds
from trace_adapter import ingest,digest
REV='658bbe6cf14aeb0e4f68da883a3fa78f725c09aa'
STAMP='2026-12-24T21:56:36Z'
BLOBS={'LICENSE':('f49a4e16e68b128803cc2dcea614603632b04eac','LICENSE'),'welcome.mdx':('a2922c07823626775d694a3b55759408b7fb76e5','docs/getting-started/welcome.mdx'),'welcome-v3.mdx':('4977b1c312fc6ac5cf46e42432fab421cca65529','docs/v3/getting-started/welcome.mdx'),'ai-assisted-development.mdx':('28485aaba74818b8d83f3d316ebd194db24f6523','docs/getting-started/ai-assisted-development.mdx')}
def check(x,m):
    if not x: raise ValueError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def norm(s):return s.replace('’',"'").replace('**','').replace('`','')
def assess(root):
    files={};t={}
    for name,(expected,path) in BLOBS.items():
        raw=(root/name).read_bytes();check(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==expected,'source blob '+name)
        t[name]=raw.decode();files[path]={'blob':expected,'sha256':sha(raw),'bytes':len(raw)}
    p=json.loads((root/'projections.json').read_text());a,b=p['indexes']
    check(a['url']!=b['url'] and a['type']==b['type']=='text/plain','distinct plain text routes')
    check(a['selected_welcome_entries']==b['selected_welcome_entries'] and a['selected_guidance']==b['selected_guidance'] and a['visible_utf16_units']==b['visible_utf16_units'],'selected route comparison')
    check(len(a['selected_welcome_entries'])==3,'three version paths')
    for line,name in zip(a['selected_welcome_entries'][:2],('welcome.mdx','welcome-v3.mdx')):
        title=re.search(r'^title: "(.+)"$',t[name],re.M).group(1)
        desc=re.search(r'^description: (.+)$',t[name],re.M).group(1)
        check(line.startswith('- ['+title+'](') and line.endswith(': '+desc),'index/frontmatter '+name)
    check(norm(p['human']['caveat']) in norm(t['welcome.mdx']),'human caveat')
    check(norm(p['guide_reader']['version_rule']) in norm(t['ai-assisted-development.mdx']),'version rule')
    check(p['linked_markdown']['status']=='client_error' and p['linked_markdown']['http_status'] is None and not p['linked_markdown']['retry'] and not p['external_queries_or_actions'],'access or external action boundary')
    check('Apache License' in t['LICENSE'],'license')
    return {'publisher_revision':REV,'source_files':files,'projection_sha256':sha((root/'projections.json').read_bytes()),'two_plain_text_routes_observed':True,'three_selected_entries_match':True,'two_selected_frontmatter_entries_match':True,'same_visible_length':True,'full_body_equality_proven':False,'current_human_warns_about_main_not_stable':True,'guide_distinguishes_v3_and_unversioned_v4':True,'linked_markdown_observed':False,'actual_model_runs':0,'new_domains_admitted':0,'new_representations_admitted':0}
def native(root):
    p=json.loads((root/'projections.json').read_text());at=p['registration_utc'];j=Ledger.create(root/'sources.sqlite')
    rows=[('run','run_started',{'question':'Compare selected source-version labels across current documentation entry routes','scope':'one human page two text indexes and independently pinned source files; reader guidance and blocked Markdown','max_calls':6,'mode':'unverified'})]
    def add(key,url,v,stamp,basis,status='observed'):
        sid='src:'+key;aid='attempt:'+key
        rows.extend([(sid,'source_registered',{'publisher':'FastMCP','reference':url,'origin':None,'kind':'unverified'}),(aid,'attempt_started',{'source_id':sid,'query':'selected public representation','seed_id':None})])
        if v is not None:
            value=canonical({'projection':v,'time_basis':basis});rows.append(('obs:'+sha(canonical([aid,value]).encode()),'observation_recorded',{'attempt_id':aid,'record':key,'field':'selected_projection','value':value,'version_at':stamp,'locator':url+'#projection-sha256='+sha(value.encode())}))
        rows.append(('done:'+key,'attempt_finished',{'attempt_id':aid,'status':status}))
    for n,i in enumerate(p['indexes']):add('index'+str(n),i['url'],i,at,'browser projection registration, not server version')
    add('human',p['human']['url'],p['human'],at,'browser projection registration')
    add('guidance',p['guide_reader']['url'],p['guide_reader'],at,'reader registration, not crawl date')
    add('origin','https://github.com/PrefectHQ/fastmcp/blob/'+REV+'/docs/getting-started/ai-assisted-development.mdx',{'version_rule':p['guide_reader']['version_rule']},STAMP,'Git revision timestamp')
    add('markdown',p['linked_markdown']['url'],None,at,'navigation stopped at client, no HTTP status','error')
    j.append_many(rows);seed=seeds.plan(j,allowed_sources=(),max_new_calls=0);j.append('stop','run_stopped',{'reason':'Selected index entries agree; linked Markdown unavailable; no publisher agent or model called.'});s=j.read();check(not s['state']['claims'],'unexpected claims')
    return {'head':s['head'],'observations':len(s['state']['observations']),'gaps':[{'id':k,'type':v['type'],'status':v['status']} for k,v in s['state']['gaps'].items()],'seed_candidates':list(s['state']['seed_candidates']),'claims':0}
def control(root):
    # Frozen question: an authorized local caller states installed major 3.
    # Compare first-entry-only with version-matched selector, not LLM behavior.
    p=json.loads((root/'projections.json').read_text())
    urls=[re.search(r'\]\((https://[^)]+)\)',x).group(1) for x in p['indexes'][0]['selected_welcome_entries']]
    expected=next(u for u in urls if '/v3/' in u);results=[]
    for arm in ('first-entry','version-matched'):
        run='fastmcp-'+arm; folder=root/arm;folder.mkdir()
        captures=[]
        def emit(stage,facts):
            n=len(captures)+1;at=datetime.now(timezone.utc).isoformat()
            row={'run_id':run,'event_id':'e'+str(n),'parent_event_id':'e'+str(n-1) if n>1 else None,'stage':stage,'event_at':at,'captured_at':at,'status':'observed','coverage':'complete_projection','facts':facts}
            raw=canonical(row).encode();(folder/('e'+str(n)+'.json')).write_bytes(raw);captures.append((raw,digest(raw)))
        emit('origin',{'installed_major':'3','expected_url':expected})
        emit('representation',{'installed_major':'3','candidates':json.dumps(urls)})
        chosen=urls[0] if arm=='first-entry' else next(u for u in urls if '/v3/' in u)
        emit('source_selection',{'installed_major':'3','selected_url':chosen})
        emit('output',{'installed_major':'3','selected_url':chosen})
        report=ingest(captures,folder/'journal.sqlite',run_id=run,fields=('installed_major','expected_url','candidates','selected_url'),mode='authorized',expected_stages=('origin','representation','source_selection','output','retrieval_result','context','action'))
        results.append({'arm':arm,'selected_matches_version':chosen==expected,'events':len(captures),'head':report['ledger_head'],'unreported_stages':report['unreported_expected_stages'],'manifest':report['manifest']})
    check([x['selected_matches_version'] for x in results]==[False,True],'unexpected control response')
    return results
if __name__=='__main__':
    root=Path(sys.argv[1]);r=assess(root);r['native_ledger']=native(root);r['deterministic_source_selection_controls']=control(root);(root/'result.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
