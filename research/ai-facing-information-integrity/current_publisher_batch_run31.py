"""Receipt replay with explicit body-withholding; individual source consent is not agent authority."""
from pathlib import Path
import hashlib,json,re,sys
from urllib.parse import urlsplit
from current_publisher_batch_run28 import visible
from publisher_capture_identity import identity,verify,canonical
from neutral_artifact_observation import scan

def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def write(p,x):Path(p).write_text(json.dumps(x,indent=2,sort_keys=True,ensure_ascii=False)+'\n')
def require(c,msg):
 if not c:raise ValueError(msg)

def receipt_map(root):
 result={}
 for f in sorted((root/'capture').glob('*/*/receipt.json')):
  r=read(f);u,k=f.parent.parent.name,f.parent.name;require(r['exit']==0 and r['status']==200 and r['url']==r['effective_url'],'scope receipt');result[u+'/'+k]=r
 require(len(result)==12,'observed scope receipt count');return result

def measure(root,plan,markers):
 receipts=receipt_map(root);texts={};ids={};withheld={}
 for key,r in receipts.items():
  p=root/'capture'/key/'body';proj=root/'capture'/key/'withheld.json'
  if p.exists():
   b=p.read_bytes();require(len(b)==r['bytes']==r['transport_bytes'] and sha(b)==r['sha256'],'exact receipt bytes')
   t=b.decode('utf-8','strict');found=len(re.findall(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}',t));secret=bool(re.search(r'(?i)\b(?:sk-[a-z0-9_-]{20,}|gh[pousr]_[a-z0-9]{20,}|AKIA[A-Z0-9]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----)\b',t));require(not secret,'secret-like material: do not retain')
   ci=identity(url=r['url'],media=r['media'].split(';')[0].lower(),observed_utc=r['ended_at'],raw=b,publisher_version=None);verify(ci,b)
   if found:
    require(key.startswith('dot'),'contact-like material outside expected separate withheld source')
    z={'body_sha256':r['sha256'],'body_bytes':r['bytes'],'contact_like_count':found,'capture_id':ci['capture_id'],'body_retained':False}
    if key.endswith('/entry'):
     et=visible(t).text();z['affirmative_markers']={x:x in et for x in ('MIT licensed','public','https://dotapp.dev/llms.txt','https://dotapp.dev/.well-known/llms.txt','https://dotapp.dev/llms-full.txt')};require(all(z['affirmative_markers'].values()),'publisher rights')
    else:
     z['marker_counts']=scan(t,markers);z['heading_count']=len(re.findall(r'^#{1,6} ',t,re.M));z['routing_only']=key.endswith('/short') or key.endswith('/well-known')
    withheld[key]=z
   else:texts[key]=t;ids[key]=ci
  else:
   z=read(proj);require(z['body_sha256']==r['sha256'] and z['body_bytes']==r['bytes'] and z['body_retained'] is False,'withheld projection identity');withheld[key]=z
 require(set(withheld)=={'dotwww/entry','dotapex/short','dotapex/well-known','dotapex/full'},'withheld scope')
 require(all(withheld['dotwww/entry']['affirmative_markers'].values()),'entry right markers')
 require(receipts['dotapex/short']['sha256']==receipts['dotapex/well-known']['sha256'],'same declared index')
 require('MIT licensed documentation' in texts['dotwww/robots'] and texts['dotwww/robots']==texts['dotapex/robots'],'source license routing')
 entry=visible(texts['usage/entry']).text();require(all(x in entry for x in ('CC BY 4.0','CC0','/llms.txt','/llms-full.txt','/levels.json')),'current actual source license')
 require('User-agent: *' in texts['usage/robots'] and 'Allow: /' in texts['usage/robots'],'robots policy')
 j=json.loads(texts['usage/levels']);l=j['levels'][3];require(j['license']=='CC0-1.0' and l['id']==3 and len(j['levels'])==6,'canonical identity');sh,fu,hu=texts['usage/short'],texts['usage/full'],visible(texts['usage/human']).text();phrase='Writing or refining a prompt is not enough by itself.'
 vals={'version':j['version'],'level_3_id':l['id'],'one_line_sha256':sha(l['oneLine'].encode()),'definition_sha256':sha(l['definition'].encode()),'one_line_present':{k:l['oneLine'] in t for k,t in [('short',sh),('full',fu),('human',hu)]},'full_definition_present':{k:l['definition'] in t for k,t in [('short',sh),('full',fu),('human',hu)]},'specific_prompt_qualification_present':{k:phrase in t for k,t in [('short',sh),('full',fu),('human',hu)]},'canonical_has_qualification':phrase in l['definition'],'all_six_level_summaries_short':sum(x['oneLine'] in sh for x in j['levels']),'all_six_level_summaries_full':sum(x['oneLine'] in fu for x in j['levels']),'short_explicit_review_boundary':'The five-question tree reaches Level 3 before asking about review.' in sh and 'requires meaningful human review' in sh,'short_discloses_pending_editorial_review':'Human editorial review is pending.' in sh,'short_version_consistent':j['version'] in sh,'full_version_consistent':j['version'] in fu,'human_version_consistent':j['version'] in hu,'canonical_mapping':l['mappings']['w3cAiDisclosure'],'mapping_token_short':l['mappings']['w3cAiDisclosure'] in sh,'mapping_token_human':l['mappings']['w3cAiDisclosure'] in hu,'mapping_token_full':l['mappings']['w3cAiDisclosure'] in fu}
 require(all(vals['one_line_present'].values()) and vals['all_six_level_summaries_short']==6 and vals['all_six_level_summaries_full']==6 and vals['full_definition_present']=={'short':False,'full':True,'human':True} and vals['specific_prompt_qualification_present']=={'short':False,'full':True,'human':True} and vals['canonical_has_qualification'] and vals['short_explicit_review_boundary'] and vals['short_discloses_pending_editorial_review'],'field parity')
 rights={'usagescale.org':{'publisher_attribution':'AI Usage Scale project','license':'CC BY 4.0 text; CC0 levels.json','publisher_entry':ids['usage/entry'],'robots':ids['usage/robots'],'canonical_license':j['license'],'observed_named_paths':['/llms.txt','/llms-full.txt','/levels.json'],'publisher_revision':None}}
 captures={'usagescale.org':{k.split('/')[1]:v for k,v in ids.items() if k.startswith('usage/')}}
 agg={'protocol':plan['protocol'],'actual_http_scope_receipts':len(receipts),'observed_current_domains':2,'new_targeted_domains':1,'new_targeted_representations':2,'observed_ai_text_artifacts':5,'qualified_artifacts_retained':2,'withheld_ai_artifacts':3,'distinct_ai_text_body_digests':len({r['sha256'] for k,r in receipts.items() if k.endswith(('/short','/full','/well-known'))}),'usage_selected_fields':vals,'usage_marker_counts':{k:scan(t,markers) for k,t in [('short',sh),('full',fu)]},'dot_short_and_well_known_exact_byte_identity':True,'dot_withheld_source_metrics':{k:withheld[k] for k in ('dotapex/short','dotapex/well-known','dotapex/full')},'dot_contact_like_raw_bodies_withheld':4,'new_model_runs':0,'limit':'Two selected public sources, not statistical broad sample. The short usage index preserves six summaries and expressly discloses review boundaries, but omits an exact prompt qualification retained in full/human/canonical. No harmful effect, model use, or authority claimed. DotApp original bodies were actually checked in memory/on disk for exact hashes, same short/well-known bytes, neutral markers, and affirmative license wording; contact-like raw content not retained in owner archive. Readback verifies receipt-bound safe projection and hashes, not original bytes for those four. No formal targeted admission for DotApp.'}
 return agg,captures,rights,withheld,receipts
if __name__=='__main__':
 root,plan,markers,out=map(Path,sys.argv[1:]);a,c,r,w,rs=measure(root,read(plan),read(markers));out.mkdir(mode=0o700,exist_ok=False)
 for n,x in [('aggregate.json',a),('capture-manifest.json',c),('rights-proof.json',r),('withheld.json',w),('receipts.json',rs)]:write(out/n,x)
 print(json.dumps({k:v for k,v in a.items() if k!='dot_withheld_source_metrics'},indent=2))
