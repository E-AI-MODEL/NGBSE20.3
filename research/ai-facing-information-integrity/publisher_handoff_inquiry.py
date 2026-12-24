"""Verify same-route selected repeat and source-to-publication handoff.
Public publisher source bytes are MIT-licensed. No provider code or instructions executed.
"""
from __future__ import annotations
import ast,hashlib,json,sys
from pathlib import Path
from urllib.parse import urlsplit
from ngbse.ledger import Ledger,canonical
from ngbse import seeds
REV='ada07c597240e44caa934b00fb1670529f163edb'
REV_AT='2026-12-24T19:37:41Z'
BLOBS={'workflow.yml':('d629242e6460e0e90cf32dcd1eb719f2e4a4af47','.github/workflows/manually-deploy-docs.yml'),'authority.md':('a234acacdbb16bfd7feb83883612e87de3c31cd4','docs/authority.md'),'framing.py':('7f383686c0bb465719c1c1468d3b5e7359e9966e','pydantic_ai_slim/pydantic_ai/framing.py'),'_framing.py':('1403722de95feecc673d85fe2c1ddc38ba669b69','pydantic_ai_slim/pydantic_ai/_framing.py')}
def sha(b):return hashlib.sha256(b).hexdigest()
def check(x,m):
    if not x:raise ValueError(m)
def assess(root):
    sources={};ts={}
    for name,(blob,path) in BLOBS.items():
        raw=(root/name).read_bytes();check(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==blob,'source blob '+name)
        ts[name]=raw.decode();sources[path]={'git_blob':blob,'sha256':sha(raw),'bytes':len(raw)}
    a=json.loads((root/'prior-browser.json').read_text());b=json.loads((root/'repeat.json').read_text())
    check(sha((root/'prior-browser.json').read_bytes())=='620d01536ef5c5e0d6a6e439ea63130d997110aa2571b1e5e7f0a0e3ebb5308a','prior source projection')
    check(b['url']==a['index']['url'] and not urlsplit(b['url']).query and not b['explicit_query_sent'],'outbound query')
    check(b['type']==a['index']['type'] and b['visible_utf16_units']==a['index']['visible_utf16_units'] and b['header']==a['index']['header'] and b['installation_line']==a['index']['installation_line'],'selected repeat changed; preserve and reassess')
    w=ts['workflow.yml'];d=ts['authority.md'];core=ts['_framing.py']
    check(all(x in w for x in ('repos/pydantic/unified-docs/dispatches','event_type=docs-update','client_payload[source]=pydantic/pydantic-ai@','repositories: unified-docs')),'handoff markers')
    check('not a guarantee or a security boundary' in d and 'Only your own code raises an authority' in d and 'a peer message can still steer an agent' in d,'authority limitation markers')
    funcs={x.name:ast.unparse(x) for x in ast.parse(core).body if isinstance(x,ast.FunctionDef)}
    check("return f'{open_}{body}{close}'" in funcs['frame'] and 'neutralize_tags(body)' in funcs['wrap'],'distinct rendering paths')
    check(b['unified_repo']['connector_status']==404 and b['ci']['job_page_scope']=='first page only' and not b['ci']['deployment_receipt'],'access and workflow evidence')
    check(b['reported_alternate']['status']=='reported_not_reproduced','alternate not established')
    return {'publisher_revision':REV,'source_files':sources,'prior_projection_sha256':sha((root/'prior-browser.json').read_bytes()),'repeat_projection_sha256':sha((root/'repeat.json').read_bytes()),'same_route_selected_header_exact':True,'same_route_selected_installation_line_exact':True,'same_visible_length':True,'full_body_identity_proven':False,'separate_web_reader_parameters':b['web_repeat']['parameter_names'],'validation_product_reader_parameters':b['validation_web']['parameter_names'],'alternate_wording_status':'reported_not_reproduced','publisher_manual_workflow_declares_cross_repo_handoff':True,'handoff_destination_access_status':404,'deployed_revision_proven':False,'authority_docs_explicitly_best_effort':True,'core_frame_preserves_body_public_wrap_neutralizes_tags_static_review':True,'actual_model_runs':0,'explicit_query_sent':False,'new_domains_admitted':0,'new_representations_admitted':0,'limits':'Selected current reread and pinned workflow source do not demonstrate deployment, cache provenance, alternate wording, production runtime or effect.'}
def native(root,result):
    b=json.loads((root/'repeat.json').read_text());at=b['registration_utc']; j=Ledger.create(root/'journal.sqlite')
    rows=[('run','run_started',{'question':'Can we reproduce the selected AI-index wording and locate the source-to-publication handoff?','scope':'one same-URL repeat, separate product reader view, pinned source files and one inaccessible handoff destination','max_calls':7,'mode':'unverified'})]
    def add(label,url,value,stamp,basis,status='observed'):
        sid='src:'+label;aid='attempt:'+label;rows.extend([(sid,'source_registered',{'publisher':'Pydantic','reference':url,'origin':None,'kind':'unverified'}),(aid,'attempt_started',{'source_id':sid,'query':'selected public source projection','seed_id':None})])
        if value is not None:
            v=canonical({'projection':value,'time_basis':basis});rows.append(('obs:'+sha(canonical([aid,v]).encode()),'observation_recorded',{'attempt_id':aid,'record':label,'field':'selected_projection','value':v,'version_at':stamp,'locator':url+'#projection-sha256='+sha(v.encode())}))
        rows.append(('done:'+label,'attempt_finished',{'attempt_id':aid,'status':status}))
    p='https://github.com/pydantic/pydantic-ai/blob/'+REV+'/'
    add('repeat',b['url'],{'selected_header_exact_prior':True,'selected_installation_exact_prior':True,'visible_length':b['visible_utf16_units']},at,'selected browser reread registration time')
    add('validation-product',b['validation_web']['url'],b['validation_web'],at,'selected reader registration time, not crawl time')
    add('workflow',p+BLOBS['workflow.yml'][1],{'declared_handoff':'pydantic/unified-docs','source_commit_field':True},REV_AT,'repository revision time, not deployment')
    add('authority-doc',p+BLOBS['authority.md'][1],{'best_effort':True,'external_peer_not_authority':True,'approval_separate':True},REV_AT,'repository revision time, documented behavior')
    add('framing-core',p+BLOBS['_framing.py'][1],{'core_frame_preserves_body':True,'wrap_neutralizes_tags':True},REV_AT,'repository revision time, static code evidence')
    add('ci',b['ci']['url'],b['ci'],at,'first page of run jobs observed, incomplete')
    add('handoff-repo',b['unified_repo']['url'],None,at,'read status 404, destination not observable','error')
    j.append_many(rows);plan=seeds.plan(j,allowed_sources=(),max_new_calls=0);snap=j.read();check(any(g['type']=='source_access' for g in snap['state']['gaps'].values()),'failed route must remain open')
    j.append('stop','run_stopped',{'reason':'Repeat matched selected fields; publication handoff declared but destination inaccessible; reported alternate not reproduced. No parameters or real model runs.'});s=j.read();check(not s['state']['claims'],'unexpected claim')
    return {'head':s['head'],'observations':len(s['state']['observations']),'gaps':[{'id':k,'type':v['type'],'status':v['status']} for k,v in s['state']['gaps'].items()],'seed_candidates':list(s['state']['seed_candidates']),'plan_id':plan['plan_id'],'claims':0}
if __name__=='__main__':
    root=Path(sys.argv[1]);r=assess(root);r['native_ledger']=native(root,r);(root/'result.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
