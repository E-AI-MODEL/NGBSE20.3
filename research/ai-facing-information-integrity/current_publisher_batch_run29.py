"""Verify one first completed fixed repeat and two partially accessible publisher entries.
No external calls. Capture receipts are made before comparison. Two incidental
contact-like source bodies are not redistributed; exact same bytes are pinned in
public upstream Git and selected non-sensitive projections are retained separately.
"""
from pathlib import Path
import json,hashlib,re,sys
from urllib.parse import urljoin
from current_publisher_batch_run28 import visible,safe_body
from publisher_content_pilot import fields_for_html,dst_fields
from publisher_capture_identity import identity,verify,canonical
from ngbse.ledger import Ledger,canonical as lc

def sha(b):return hashlib.sha256(b).hexdigest()
def need(x,msg):
    if not x:raise ValueError(msg)
def read(p):return json.loads(Path(p).read_text())
def write(p,x):Path(p).write_text(json.dumps(x,indent=2,sort_keys=True,ensure_ascii=False)+'\n')
LAND={'robots':'robots.txt','canonical':'standards.json','short':'llms.txt','full':'llms-full.txt','mcp':'standards/mcp/index.html','a2a':'standards/a2a/index.html'}
FAILS={('aio','robots'),('svelte','human'),('data','short'),('reliability','short')}
WITHHELD={('land','canonical'),('land','full')}
def select_land(raw):
    v=json.loads(raw['canonical']);text=raw['full'].decode();short=raw['short'].decode();out={}
    for key in ('mcp','a2a'):
        fields=dst_fields(v[key]);human=fields_for_html(raw[key].decode());need(human==fields,'human vs JSON')
        section=re.search(r'^## '+key.upper()+r' — .*?\n(.*?)(?=^#{1,2} |\Z)',text,re.M|re.S);need(section is not None,'full section')
        lines=[f"- Status: {fields['status']}",f"- First released: {fields['firstReleased']}",f"- Judgement: {fields['judgement']} — {fields['judgementReason']}"]
        need(all(l in section[1].splitlines() for l in lines),'full fields');line=[l for l in short.splitlines() if l.startswith(f'- [{key.upper()}](')];need(len(line)==1 and f"**{fields['judgement']} — {fields['judgementReason']}**" in line[0],'short judgement')
        need('Status:' not in line[0] and 'First released:' not in line[0],'short scope');out[key]={'canonical':fields,'full':lines,'short':line[0]}
    return out

def measure(root,baseline,svelte,*,original=False):
    root=Path(root);cap=root/'capture';allreceipts={};bodies={};ids={}
    for p in sorted(cap.glob('*/*/receipt.json')):
        key=(p.parent.parent.name,p.parent.name);r=read(p);allreceipts[key]=r
        if key in FAILS:need(r['exit']==28 and r['status']==0 and r['bytes']==0,'timeout receipt');continue
        need(r['exit']==0 and r['status']==200 and r['url']==r['effective_url'] and r['bytes']==r['transport_bytes'] and r['sha256'],'receipt status')
        bp=p.parent/'body'
        if key in WITHHELD and not original:
            need(not bp.exists(),'contact-like raw body retained');continue
        b=bp.read_bytes();need(len(b)==r['bytes'] and sha(b)==r['sha256'],'body digest');bodies[key]=b
        i=identity(url=r['url'],media=r['media'].split(';')[0],observed_utc=r['ended_at'],raw=b,publisher_version=None);verify(i,b);ids[key]=i
        if key not in WITHHELD:safe_body(b)
    expected={('land',x) for x in LAND}|{('svelte','robots'),('data','robots'),('data','entry'),('reliability','robots'),('reliability','entry')}|FAILS
    need(set(allreceipts)==expected,'fixed receipt coverage')
    for u in set(k[0] for k in expected):
        seq=sorted((r for k,r in allreceipts.items() if k[0]==u),key=lambda r:r['started_at'])
        for a,b in zip(seq,seq[1:]):need(a['exit']==0 and a['status']==200 and a['ended_at']<b['started_at'],'followed failure or parallel same-source call')
    need(sha((root/'land-license.txt').read_bytes())==baseline['source_files']['LICENSE']['sha256'],'land license')
    expect_s=next(x['sha256'] for x in svelte['source_files'] if x['path']=='LICENSE.md');expect_robots=next(x['sha256'] for x in svelte['source_files'] if x['path'].endswith('/robots.txt'))
    need(sha((root/'svelte-license.txt').read_bytes())==expect_s and sha(bodies[('svelte','robots')])==expect_robots,'svelte source rights/robots')
    for key,name in LAND.items():
        r=allreceipts[('land',key)];f=baseline['source_files'][name];need(r['sha256']==f['sha256'] and r['bytes']==f['bytes'],'current body differs from pinned baseline')
    if original:
        sels=select_land({k:bodies['land',k] for k in LAND});write(root/'land-selected.json',sels)
    else:sels=read(root/'land-selected.json')
    for k in ('mcp','a2a'):
        d=sels[k];bp=next(x for x in baseline['current_content_proof']['record_proof_digests'] if x['record']==k)
        need(sha(lc(d['canonical']).encode())==bp['human_projection_sha256'] and sha(lc(d['full']).encode())==bp['full_projection_sha256'] and sha(d['short'].encode())==bp['short_line_sha256'],'baseline selected projections')
        need(fields_for_html(bodies['land',k].decode())==d['canonical'],'human projection replay');need(d['short'] in bodies['land','short'].decode().splitlines(),'short projection replay')
    # Actual public declarations only. We do not make a follow-up request after timeout.
    dv=visible(bodies['data','entry'].decode());dt=dv.text();dl={urljoin(allreceipts['data','entry']['url'],x) for x in dv.links}
    need('Text CC BY 4.0' in dt and 'Model files CC0' in dt and all('https://datamodels.jp/'+p in dl for p in ['llms.txt','catalog.json']),'data license and advertised resources')
    need('published versions never change' in dt and 'pre-release' in dt and 'may still be corrected in place' in dt,'version exception')
    rv=visible(bodies['reliability','entry'].decode());rt=rv.text();rl={urljoin(allreceipts['reliability','entry']['url'],x) for x in rv.links}
    need('CC-BY-4.0' in rt and all('https://www.agentreliability.dev/'+p in rl for p in ['llms.txt','llms-full.txt','ai-index.json']),'reliability licence and advertised resources')
    need('16 surfaces' in rt and 'manifest this build writes' in rt and 'The page cannot announce one that does not exist' in rt,'manifest-generation claim')
    need('Each claim names its sources and its confidence' in rt,'source/confidence claim')
    out={'protocol':'run29-current-publisher-batch-and-fixed-panel-v1','repeat':{'unit':'data-landscape.com','status':'complete_selected_field_repeat','baseline_reference':'fixtures/publisher-content-run5.json','current_end_utc':allreceipts[('land','a2a')]['ended_at'],'exact_current_bodies_matching_prior_pinned_source':6,'same_selected_records':2,'same_field_projections_per_record':3,'previous_live_measurement_scope':'selected rendered fields, not whole-body identity','short_unlabelled_fields':['status','firstReleased'],'full_explicit_fields':['status','firstReleased','judgement','judgementReason'],'raw_contact_like_bodies_withheld':['canonical','full'],'withheld_pinned_source_reference':baseline['source_url'],'complete_repeat_increment':1},'partial_repeat':{'unit':'svelte.dev','status':'partial_repeat_not_completed','robots_matches_pinned_baseline':True,'human':'transport timeout, no result','medium':'not requested after first transport failure','complete_repeat_increment':0},'current_candidates':{'data':{'unit':'datamodels.jp','licence_declaration':'CC BY 4.0 text; CC0 model files','publisher_version_immutability_claim_has_explicit_pre_release_exception':True,'entry_advertises_exact_index_and_catalog':True,'index':'transport timeout','catalog':'not requested','actual_ai_artifact_observed':False},'reliability':{'unit':'agentreliability.dev','licence_declaration':'CC BY 4.0 content','publisher_declares_manifest_generated_16_surfaces':True,'publisher_claims_per_claim_provenance_and_confidence':True,'index':'transport timeout','full_and_manifest':'not requested','actual_ai_artifact_observed':False},'aio':{'unit':'aioq.org','robots':'transport timeout','entry_and_artifacts':'not requested','actual_ai_artifact_observed':False}},'attempts':len(allreceipts),'successful_http_receipts':len(allreceipts)-len(FAILS),'transport_timeouts':len(FAILS),'new_targeted_domains':0,'new_usable_ai_representations':0,'repeat_ai_text_artifacts_observed':2,'confirmed_findings':0,'new_model_runs':0,'limitations':'No new publisher AI text obtained. Source policy declarations are not implementation or agent-behavior proof. Current six exact hashes match only the prior pinned upstream source; baseline visible projections also match. No inference of continuous equality or production effect.'}
    # Reconstruct the capture ID from observed byte identity for withheld files without exposing body.
    # Their IDs are not needed for any new targeted admission. Preserve raw receipts separately.
    return out,{f'{u}/{k}':v for (u,k),v in ids.items()},{f'{u}/{k}':v for (u,k),v in allreceipts.items()}

def native(out,receipts,path):
    events=[('run','run_started',{'question':'Repeat fixed licensed source projections and test accessibility of three named current publisher AI paths','scope':'two fixed panels and three independent targeted entries; no broad inference','max_calls':len(receipts),'mode':'unverified'})]
    for k,r in sorted(receipts.items()):
        sid='src:'+k.replace('/','-');aid='attempt:'+k.replace('/','-');events.extend([(sid,'source_registered',{'publisher':k.split('/')[0],'reference':r['url'],'origin':None,'kind':'unverified'}),(aid,'attempt_started',{'source_id':sid,'query':'Exact preregistered passive public resource','seed_id':None})])
        if r['exit']==0 and r['status']==200:
            val=lc({'body_sha256':r['sha256'],'bytes':r['bytes'],'status':r['status']})
            events.append(('obs:'+k.replace('/','-'),'observation_recorded',{'attempt_id':aid,'record':k,'field':'http_receipt_identity','value':val,'version_at':r['ended_at'],'locator':r['url']+'#sha256='+r['sha256']}))
        events.append(('done:'+k.replace('/','-'),'attempt_finished',{'attempt_id':aid,'status':'observed' if r['status']==200 else 'unreachable'}))
    events.append(('stop','run_stopped',{'reason':'One complete fixed repeat; other origins stopped after first transport failure; no current new-domain admission'}))
    j=Ledger.create(path);j.append_many(events);r=j.read();need(not r['state']['claims'],'unexpected claims');return {'head':r['head'],'observations':len(r['state']['observations']),'claims':0}

if __name__=='__main__':
    root,base,svelte,out=map(Path,sys.argv[1:5]);original='--original' in sys.argv[5:];a,c,r=measure(root,read(base),read(svelte),original=original);out.mkdir(mode=0o700,exist_ok=False)
    # The withheld identities can be derived independently from the pinned original bytes, so keep no raw body in the bundle.
    c={k:v for k,v in c.items() if tuple(k.split('/')) not in WITHHELD}
    for n,v in [('aggregate.json',a),('capture-manifest.json',c),('receipts.json',r)]:write(out/n,v)
    print(json.dumps(a,indent=2))
