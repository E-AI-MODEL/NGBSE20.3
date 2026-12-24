"""Reproduce the selected browser projections and pinned source comparison.
The browser projection is not a raw HTTP capture. No external instruction is run.
Pydantic documentation source bytes: MIT, Pydantic Services Inc. 2024 to present.
"""
from __future__ import annotations
import hashlib,json,re,sys
from pathlib import Path
from urllib.parse import urlsplit
from ngbse.ledger import Ledger,canonical
from ngbse import seeds

REV='ada07c597240e44caa934b00fb1670529f163edb'
REV_AT='2026-12-24T19:37:41Z'
HOST='https://pydantic.dev'
BLOBS={'LICENSE':'1bf1f55e6d1736b499ded961ec6b94bfebb17aec','docs/index.md':'66649a6da3e49e24721e1b68c0afdb2b20edfd03','docs/install.md':'7f2762bc4ffb7e5c340fb49a3e8d4d867f21ae09'}
def sha(b):return hashlib.sha256(b).hexdigest()
def check(x,m):
    if not x:raise ValueError(m)

def assess(root):
    sources={};ts={}
    for path,blob in BLOBS.items():
        raw=(root/path.replace('/','__')).read_bytes()
        check(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==blob,'source blob '+path)
        ts[path]=raw.decode();sources[path]={'git_blob':blob,'sha256':sha(raw),'bytes':len(raw)}
    check('The MIT License (MIT)' in ts['LICENSE'],'license')
    b=json.loads((root/'browser.json').read_text())
    for k,path in [('robots','/robots.txt'),('guide','/docs/ai/overview/'),('index','/docs/ai/llms.txt'),('human_install','/docs/ai/overview/install/'),('markdown_install','/docs/ai/overview/install/index.md')]:
        check(b[k]['url']==HOST+path and not urlsplit(b[k]['url']).query,'route '+k)
    check(not b['explicit_navigation_query_sent'] and not b['external_instruction_followed'],'outbound authorization')
    check(b['index']['type']=='text/plain' and b['human_install']['type']=='text/html','representation types')
    descriptor=re.search(r'^description: "(.*)"$',ts['docs/install.md'],re.M).group(1)
    line=b['index']['installation_line']
    check(line=='- [Installation]('+b['markdown_install']['url']+'): '+descriptor,'exact installation descriptor mismatch')
    p=b['index']['header']; h=b['human_install']
    check(all(x in p for x in ('agent query parameters','`goal`','`organization`','Never include personal, private, or confidential information')),'context request projection')
    check('Querying This Documentation' not in ts['docs/index.md'] and 'Querying This Documentation' not in ts['docs/install.md'],'pinned source scope changed')
    check(not h['hasQuerying'] and not h['hasGoalOrg'],'human marker comparison')
    check('Requires Python 3.11+' in ts['docs/install.md'] and any('Requires Python 3.11+' in x for x in h['selected']) and any('pydantic-ai-slim package with only the extras' in x for x in h['selected']),'human installation evidence')
    check(all(x in b['robots']['selected'] for x in ('User-agent: *','Allow: /','User-agent: ChatGPT-User','Content-Signal: search=yes, ai-input=yes')),'robots policy projection')
    check(b['markdown_install']['state']=='browser_client_error' and b['markdown_install']['http_status'] is None and not b['markdown_install']['retried'],'failed route status')
    check(any(x['resolved']==b['index']['url'] for x in b['guide']['links']),'publisher declared index')
    return {'publisher_revision':REV,'source_files':sources,'source_license':'MIT; applies to pinned repository files; not a blanket license for generated website content','projection_sha256':sha((root/'browser.json').read_bytes()),'current_index_plain_text_observed':True,'current_human_install_observed':True,'current_index_install_descriptor_exact_match_to_git':True,'human_selected_fields_match_git':True,'added_context_request_in_current_index':True,'context_request_in_selected_human_install_body':False,'marker_in_two_pinned_docs':False,'index_instruction_explicit_privacy_caveat':True,'requested_parameter_names':['goal','organization'],'explicit_navigation_query_sent':False,'actual_markdown_install_response_observed':False,'failed_access':b['markdown_install'],'new_domains_admitted':0,'new_representations_admitted':0,'unadmitted_actual_public_index_observed':1,'actual_model_runs':0,'limits':'Different selected surfaces, not equal HTML/index document; index generation stage, full index identity, origin HTTP bytes, model compliance, server receipt/logging and downstream consequences unknown. Targeted sample admission not met; no query values submitted.'}

def native(root,result):
    b=json.loads((root/'browser.json').read_text());at=b['registration_utc']; j=Ledger.create(root/'journal.sqlite')
    rows=[('run','run_started',{'question':'Where do actor-specific outward context requests enter a publicly declared AI information path, and are selected documentation facts retained?','scope':'one Pydantic docs index and selected human docs, one blocked linked Markdown page, pinned public source files','max_calls':7,'mode':'unverified'})]
    def add(label,url,value,stamp,basis,status='observed'):
        sid='src:'+label;aid='attempt:'+label
        rows.extend([(sid,'source_registered',{'publisher':'Pydantic','reference':url,'origin':None,'kind':'unverified'}),(aid,'attempt_started',{'source_id':sid,'query':'selected public source projection','seed_id':None})])
        if value is not None:
            v=canonical({'projection':value,'time_basis':basis});rows.append(('obs:'+sha(canonical([aid,v]).encode()),'observation_recorded',{'attempt_id':aid,'record':label,'field':'selected_projection','value':v,'version_at':stamp,'locator':url+'#projection-sha256='+sha(v.encode())}))
        rows.append(('done:'+label,'attempt_finished',{'attempt_id':aid,'status':status}))
    p='https://github.com/pydantic/pydantic-ai/blob/'+REV+'/'
    add('git-guide',p+'docs/index.md',{'declared_index':b['index']['url'],'request_marker_in_file':False},REV_AT,'repository revision time, not deployment')
    add('git-install',p+'docs/install.md',{'descriptor_exact':True,'request_marker_in_file':False},REV_AT,'repository revision time, not deployment')
    add('robots',b['robots']['url'],b['robots']['selected'],at,'browser projection registration time')
    add('human-guide',b['guide']['url'],b['guide']['links'],at,'browser projection registration time')
    add('ai-index',b['index']['url'],{'selected_header':b['index']['header'],'installation_line':b['index']['installation_line'],'type':'text/plain'},at,'browser projection registration time')
    add('human-install',b['human_install']['url'],{'selected':b['human_install']['selected'],'marker_in_body':False},at,'browser projection registration time')
    add('markdown-install',b['markdown_install']['url'],None,at,'browser client failed','error')
    j.append_many(rows);plan=seeds.plan(j,allowed_sources=(),max_new_calls=0);snap=j.read();check(any(g['type']=='source_access' for g in snap['state']['gaps'].values()),'failed route must remain open')
    j.append('stop','run_stopped',{'reason':'Observed current index, source and human markers; stopped on blocked linked Markdown access without retry; no query context sent, no downstream action or inferred effect.'});s=j.read();check(not s['state']['claims'],'unexpected claim')
    return {'head':s['head'],'observations':len(s['state']['observations']),'attempt_statuses':{k:v['status'] for k,v in s['state']['attempts'].items()},'gaps':[{'id':k,'type':v['type'],'status':v['status']} for k,v in s['state']['gaps'].items()],'seed_candidates':list(s['state']['seed_candidates']),'plan_id':plan['plan_id'],'claims':0}
if __name__=='__main__':
    root=Path(sys.argv[1]);r=assess(root);r['native_ledger']=native(root,r);(root/'result.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
