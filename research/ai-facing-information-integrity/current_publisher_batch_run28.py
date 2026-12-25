"""Reproduce the two current publisher observations and incomplete repeat.
No network, no instruction execution, no model claims. Exact capture identity
and publisher/version declarations are separate. Raw bodies stay owner-only.
"""
import json,re,hashlib,base64,sys
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin,urlsplit
from collections import Counter
from neutral_artifact_observation import scan
from publisher_capture_identity import identity,verify,canonical
from ngbse.ledger import Ledger,canonical as ledger_canonical

def sha(b):return hashlib.sha256(b).hexdigest()
def need(x,msg):
    if not x:raise ValueError(msg)
def read_json(p):return json.loads(Path(p).read_text())
def blob(r):
    b=base64.b64decode(''.join(r['content'].split()),validate=True)
    need(hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==r['sha'],'Git blob identity')
    return b
class Visible(HTMLParser):
    def __init__(self):super().__init__();self.words=[];self.links=[];self.skip=0
    def handle_starttag(self,t,a):
        if t in ('style','script','noscript'):self.skip+=1
        if t in ('a','link'):self.links.append(dict(a).get('href',''))
    def handle_endtag(self,t):
        if t in ('style','script','noscript'):self.skip=max(0,self.skip-1)
    def handle_data(self,d):
        if not self.skip:self.words.append(d)
    def text(self):return ' '.join(' '.join(self.words).split())
def visible(t):
    p=Visible();p.feed(t);return p
def read_receipt(d):
    r=read_json(d/'receipt.json')
    if r['status']==200 and r['exit']==0:
        b=(d/'body').read_bytes();need(len(b)==r['bytes']==r['transport_bytes'] and sha(b)==r['sha256'] and r['effective_url']==r['url'],'receipt integrity')
        return r,b
    return r,None
def safe_body(b):
    t=b.decode('utf-8','strict')
    email=re.findall(r'([\w.+-]+)@([\w.-]+\.[A-Za-z]{2,})',t)
    need(not any(d.lower() not in ('example.com','example.org','example.net','test.com','localhost') for l,d in email),'email domain outside example scope')
    need(not re.search(r'(?i)\b(?:sk-[a-z0-9_-]{20,}|gh[pousr]_[a-z0-9]{20,}|AKIA[A-Z0-9]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----)\b',t),'key-like material')
    return t,len(email)
def measure(root,plan,baseline,markers):
    cap=root/'capture';pinned=read_json(root/'pinned-source.json')
    rem_license=blob(read_json(root/'remult-license.json'));need(rem_license.startswith(b'MIT License'),'Remult license')
    rem_src=blob(pinned['remult_doc']);need(b'curated index of every Remult doc page' in rem_src,'source declaration')
    land_license=blob(pinned['land']);need(sha(land_license)==baseline['source_files']['LICENSE']['sha256'],'longitudinal MIT license')
    core_code={k:blob(v) for k,v in read_json(root/'coreui-source.json').items()}
    captures={};summary={};rights={}
    for unit,license,origin,expected in [('remult','MIT','https://remult.github.io',['entry','short','small']),('coreui','CC BY 3.0','https://coreui.io',['entry','short','human','md'])]:
        rr=read_json(cap/unit/'robots/receipt.json')
        if unit=='coreui':
            rb=(cap/unit/'robots/body').read_bytes();need(rr['status']==200 and sha(rb)==rr['sha256'],'CoreUI robots')
            # Frozen actual simple wildcard group; any changed rule needs review.
            from urllib.parse import urlsplit
            rules=[l.split(':',1)[1].strip() for l in rb.decode().splitlines() if l.lower().startswith('disallow:')]
            need(rb.decode().count('User-agent:')==1 and 'User-agent: *' in rb.decode() and rules==['/angular/demo','/angular/docs/*.component.html','/docs/4.6/','/react/docs/4.12/'],'CoreUI robots policy changed')
        else:need(rr['status']==404 and rr['exit']==0,'Remult unavailable robots')
        texts={}; cs={};m={}
        for key in expected:
            r,b=read_receipt(cap/unit/key);need(b is not None,'missing body')
            if unit=='coreui':
                path=urlsplit(r['url']).path
                need(not any(re.match('^'+re.escape(rule).replace(r'\*','.*'),path) for rule in rules),'robots restriction')
            t,examples=safe_body(b);texts[key]=t
            ci=identity(url=r['url'],media=r['media'].split(';')[0],observed_utc=r['ended_at'],raw=b,publisher_version=None);verify(ci,b);cs[key]=ci
            if key not in ('entry','human'):
                need(not t.lstrip().lower().startswith(('<!doctype html','<html')) and t.strip(),'actual text artifact')
                m[key]={'lines':len(t.splitlines()),'bytes':len(b),'markers':scan(t,markers),'example_email_like_count':examples}
        ent=visible(texts['entry']); et=ent.text()
        refs={urljoin(cs['entry']['url'],u) for u in ent.links}
        if unit=='remult':
            need('MIT Licensed' in et and 'available to large language models' in et and all(origin+'/'+q in refs for q in ['llms.txt','llms-small.txt','llms-full.txt']),'current publisher declaration')
            need(len(re.findall(r'\[[^]]+\]\([^)]+\)',texts['short']))==2 and '/llms-small.txt' in texts['short'] and '/llms-full.txt' in texts['short'],'two-scope index')
            need(len(re.findall(r'^#{1,6} ',texts['small'],re.M))>100,'substantive small body')
            facts={'current_index_document_links':2,'pinned_document_declares_page_per_entry':True,'current_entry_advertises_three_scopes':True,'small_headings':len(re.findall(r'^#{1,6} ',texts['small'],re.M)),'full_interrupted':True,'pinned_deployment_equality_not_established':True}
            chosen='small'
            rights[unit]={'publisher_attribution':'Remult contributors','license':'MIT','license_blob':read_json(root/'remult-license.json')['sha'],'source_entry':cs['entry'],'robots':rr,'explicit_advertised_ai_paths':3,'publisher_revision':None}
        else:
            need('CC BY 3.0' in et and 'Assistants can retrieve' in et and origin+'/angular/docs/llms.txt' in refs,'publisher invitation')
            h=visible(texts['human']);ht=h.text();hl={urljoin(cs['human']['url'],u) for u in h.links}
            md=texts['md'];index=[l for l in texts['short'].splitlines() if '/angular/docs/forms/date-picker.md' in l]
            need(len(index)==1 and '(PRO)' in index[0] and origin+'/angular/docs/forms/date-picker.md' in hl,'index and human advertise exact Markdown')
            need('CC BY 3.0' in ht and 'CoreUI PRO' in ht and 'commercial license' in ht,'human licence/PRO markers')
            phrase='This component is part of CoreUI PRO and requires a commercial license'
            directive='If you add it to a project on someone else\'s behalf, tell them it requires a license.'
            line=[l for l in md.splitlines() if phrase in l and directive in l];need(len(line)==1,'conditional license reminder')
            need(directive not in ht,'conditional wording in human projection')
            facts={'index_pro_marker':True,'human_component_pro_and_footer_commercial_license':True,'markdown_component_specific_license_statement':True,'markdown_conditional_reminder':True,'conditional_reminder_sha256':sha(line[0].encode()),'same_conditional_wording_in_human_projection':False,'neutral_regex_directive_same_line_count':m['md']['markers']['agent_directive_same_line'],'intermediary_source_pin':plan['targets'][1]['intermediary_source_revision'],'code_blob_sha256':{k:sha(b) for k,b in core_code.items()},'cache_default_minutes':360,'cache_provenance_note':'Pinned source returns body/status in cache routes, including caught retrieval error. Page response adds canonical Source URL; deployed use and actual freshness unknown.'}
            need(b'?? 360' in core_code['config'] and b'body: cached.body' in core_code['http'] and b'catch (error)' in core_code['http'] and b'Source: ${entry.url}' in core_code['server'],'pinned static observations')
            chosen='md'
            rights[unit]={'publisher_attribution':'CoreUI','license':'CC BY 3.0','license_url':'https://creativecommons.org/licenses/by/3.0/','source_entry':cs['entry'],'human_license_source':cs['human'],'robots':rr,'explicit_advertised_ai_paths':2,'publisher_revision':None}
        captures[unit]=cs;summary[unit]={'observed_ai_text_artifacts':2,'admitted_substantive_representation':chosen,'declared_licence':license,'text_metrics':m,'observations':facts,'capture_ids':{k:v['capture_id'] for k,v in cs.items()}}
    # Prior panel stops on the first timeout; full was erroneously initiated by an already
    # queued shell command. Preserve actual capture receipt, no full-content comparison.
    lr={k:read_json(cap/'land'/k/'receipt.json') for k in ('robots','canonical','short','full')}
    need(lr['robots']['status']==200 and lr['robots']['sha256']==baseline['source_files']['robots.txt']['sha256'],'baseline robots policy')
    need(lr['canonical']['status']==200 and lr['canonical']['sha256']==baseline['source_files']['standards.json']['sha256'],'baseline exact pinned canonical body digest')
    need(lr['short']['exit']==28 and lr['short']['status']==0,'partial repeat state')
    select=read_json(root/'land-selected.json');records=baseline['current_content_proof']['record_proof_digests']
    for key in ('mcp','a2a'):
        exp=next(r for r in records if r['record']==key)
        need(sha(ledger_canonical(select[key]).encode())==exp['human_projection_sha256'],'canonical selected field projection parity')
    panel={'unit':'data-landscape.com','status':'partial_repeat_not_completed','canonical_body_matches_pinned_baseline':True,'same_selected_fields':2,'selected_fields_sha256':{k:sha(ledger_canonical(v).encode()) for k,v in select.items()},'short_request':'transport timeout, no result','full_request':'HTTP200 initiated after stop condition by queued command; quarantined transport-only','human_mcp':'interrupted, receipt missing','human_a2a':'not requested','complete_repeat_increment':0,'limit':'Prior baseline human/AI projections are not current human/AI repeat. Only canonical body and selected fields verified.'}
    return {'protocol':plan['protocol'],'scope':'two rights-qualified current source units and one incomplete fixed repeat; no broad inference','current':summary,'repeat':panel,'new_targeted_domains':2,'observed_ai_artifacts':4,'admitted_substantive_ai_representations':2,'new_model_runs':0,'confirmed_findings':0},captures,rights
if __name__=='__main__':
    root,plan,base,markers,out=map(Path,sys.argv[1:]);a,c,r=measure(root,read_json(plan),read_json(base),read_json(markers))
    out.mkdir(mode=0o700,exist_ok=False)
    for name,val in [('aggregate.json',a),('capture-manifest.json',c),('rights-proof.json',r)]:
        (out/name).write_text(json.dumps(val,indent=2,sort_keys=True)+'\n')
    print(json.dumps(a,indent=2,sort_keys=True))
