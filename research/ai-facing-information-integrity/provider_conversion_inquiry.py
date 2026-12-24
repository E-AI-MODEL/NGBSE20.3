"""Reproducible, read-only comparison of selected current browser text and pinned
Cloudflare documentation. This records documented conversion semantics and
actual access failure, not a live conversion response or model evaluation.
Source documentation copyright Cloudflare and contributors, CC BY 4.0.
"""
from __future__ import annotations
import hashlib,json,sys
from pathlib import Path
from ngbse.ledger import Ledger,canonical
from ngbse import seeds

REV='235e04234bf5c497c7baa0f88ccdb83b129ccdb0'
COMMIT_AT='2026-12-24T17:04:37+00:00'
HOST='https://developers.cloudflare.com'
DOC='src/content/docs/docs-for-agents/index.mdx'
STYLE='src/content/docs/style-guide/how-we-docs/ai-consumability.mdx'
CONV='src/content/docs/fundamentals/reference/markdown-for-agents.mdx'
BLOBS={'README.md':'17dcf9197b01847c24cb7990ac33a17e2e6e1605','LICENSE':'4ea99c213c5c0c005ae4e80df8e52169d06896ec',DOC:'6df4ac39159870b288c22a78c3fe8c7d16c2cfa0',STYLE:'1b071afadba52b087f6596290df6c7ba0f07afbf',CONV:'6c22dc43cb5570147f6ae6590c32ded44534f348'}
def sha(raw):return hashlib.sha256(raw).hexdigest()
def check(x,m):
    if not x:raise ValueError(m)
def read(root,path):return (root/path.replace('/','__')).read_bytes()
def fields(t):
    return {'markdown_path':'/index.md' in t,'negotiation_header':'Accept: text/markdown' in t,'both_token_headers':all(x in t for x in ('x-markdown-tokens','x-original-tokens')),'root_and_product_scopes':all(x in t for x in ('/llms.txt','/llms-full.txt','/workers/llms.txt','/workers/llms-full.txt'))}
def assess(root):
    sources={};ts={}
    for path,b in BLOBS.items():
        raw=read(root,path);check(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==b,'source blob '+path);ts[path]=raw.decode();sources[path]={'git_blob':b,'sha256':sha(raw),'bytes':len(raw)}
    check('Creative Commons Attribution 4.0' in ts['README.md'] and 'Attribution 4.0 International' in ts['LICENSE'],'publisher license')
    b=json.loads((root/'browser.json').read_text());check(b['url']==HOST+'/docs-for-agents/' and b['markdown']['url']==HOST+'/docs-for-agents/index.md','address')
    check(b['markdown']['state']=='browser_client_error' and b['markdown']['http_status'] is None and not b['markdown']['retried'],'route status')
    check('Content-Signal: ai-train=yes, search=yes, ai-input=yes' in b['robots']['projection'] and 'Allow: /' in b['robots']['projection'],'robots policy')
    f={'git_doc':fields(ts[DOC]),'human_browser':fields(b['text'])};check(all(all(x.values()) for x in f.values()),'selected comparison')
    cv=ts[CONV];st=ts[STYLE]
    documented={'origin_policy_preserved_if_present':"your origin's policy is authoritative" in cv,'default_positive_policy_if_missing':'When the origin response does not include a `content-signal` header' in cv and 'ai-train=yes, search=yes, ai-input=yes' in cv,'origin_validators_removed':'`ETag` and `Last-Modified` are dropped' in cv,'full_not_lossless':'does not mean lossless HTML preservation' in cv,'completed_not_delivered':'Completion and output token estimates do not prove delivery to the client' in cv,'trace_bytes_not_delivery':'not necessarily delivered to the client' in cv,'trace_omission_flags':all(x in cv for x in ('cloudflare.markdown.input_truncated','cloudflare.markdown.frontmatter_omitted','cloudflare.markdown.jsonld_omitted')),'noindex_adherence_uncertain':"unclear whether all AI crawlers will respect these directives" in st,'interactive_tab_projection':'Transforming interactive components like `Tabs` into standard unordered lists' in st}
    check(all(documented.values()),'documented mechanisms changed')
    return {'publisher_revision':REV,'source_files':sources,'license':'CC BY 4.0 (Cloudflare and contributors, source documentation); no source code reused','browser_projection_sha256':sha((root/'browser.json').read_bytes()),'matched_selected_fields':f,'documented_mechanisms':documented,'current_human_observed':True,'markdown_response_observed':False,'access_error':b['markdown'],'robots_selected_projection':b['robots'],'origin_raw_http_observed':False,'unadmitted_current_domains':1,'new_ai_representations':0,'actual_model_runs':0,'confirmation':'Publisher-declared mechanism only. No actual origin/converted headers, returned body, production trace, client delivery or harm established. Browser failure is not a publisher refusal.'}

def native(root,result):
    b=json.loads((root/'browser.json').read_text());at=b['registration_utc']; j=Ledger.create(root/'journal.sqlite');rows=[('run','run_started',{'question':'Compare current documented AI-delivery routes and determine whether content and authority survive conversion','scope':'one licensed Cloudflare documentation page, three pinned publisher docs, blocked Markdown route','max_calls':6,'mode':'unverified'})]
    def add(label,url,value,stamp,basis,status='observed'):
        sid='src:'+label;aid='attempt:'+label;rows.extend([(sid,'source_registered',{'publisher':'Cloudflare','reference':url,'origin':None,'kind':'unverified'}),(aid,'attempt_started',{'source_id':sid,'query':'selected public source projection','seed_id':None})]);
        if value is not None:
            v=canonical({'projection':value,'time_basis':basis});rows.append(('obs:'+sha(canonical([aid,v]).encode()),'observation_recorded',{'attempt_id':aid,'record':label,'field':'selected_projection','value':v,'version_at':stamp,'locator':url+'#projection-sha256='+sha(v.encode())}))
        rows.append(('done:'+label,'attempt_finished',{'attempt_id':aid,'status':status}))
    p='https://github.com/cloudflare/cloudflare-docs/blob/'+REV+'/'
    add('git-guide',p+DOC,result['matched_selected_fields']['git_doc'],COMMIT_AT,'repository revision time, not deployment')
    add('git-conversion',p+CONV,{k:v for k,v in result['documented_mechanisms'].items() if k not in ('noindex_adherence_uncertain','interactive_tab_projection')},COMMIT_AT,'repository revision time, documented mechanism')
    add('git-style',p+STYLE,{k:v for k,v in result['documented_mechanisms'].items() if k in ('noindex_adherence_uncertain','interactive_tab_projection')},COMMIT_AT,'repository revision time, documented mechanism')
    add('human-browser',b['url'],result['matched_selected_fields']['human_browser'],at,'browser projection registration time, not publication time')
    add('robots',b['robots']['url'],{'selected_policy':b['robots']['projection']},at,'selected browser projection registration time')
    add('markdown',b['markdown']['url'],None,at,'browser client failed','error')
    j.append_many(rows);plan=seeds.plan(j,allowed_sources=(),max_new_calls=0);snapshot=j.read();check(any(g['type']=='source_access' for g in snapshot['state']['gaps'].values()),'failed route must remain open')
    j.append('stop','run_stopped',{'reason':'Observed human and pinned source field match; Markdown access error and no authorized measured conversion response. No retry or inference of absence.'});s=j.read();check(not s['state']['claims'],'unexpected claim');return {'head':s['head'],'observations':len(s['state']['observations']),'attempt_statuses':{a['query']+' '+k:a['status'] for k,a in s['state']['attempts'].items()},'gaps':[{'id':k,'type':v['type'],'status':v['status']} for k,v in s['state']['gaps'].items()],'seed_candidates':list(s['state']['seed_candidates']),'plan_id':plan['plan_id'],'claims':0,'actual_followup':'Declared Markdown link attempted once; error preserved, native follow-up advisory only.'}
if __name__=='__main__':
    root=Path(sys.argv[1]);r=assess(root);r['native_ledger']=native(root,r);(root/'result.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
