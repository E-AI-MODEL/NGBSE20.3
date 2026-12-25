"""Run 33 bounded current source and stopped dataset receipt projection/replay.
Only fixed public publisher documents; no network, no instruction execution, no target lists.
"""
import json,re,hashlib,sys
from pathlib import Path
from current_publisher_batch_run28 import visible
from publisher_capture_identity import identity,verify,canonical
from ngbse.ledger import Ledger,canonical as lc
CONTACT=re.compile(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}')
SECRET=re.compile(r'(?i)\b(?:sk-[a-z0-9_-]{20,}|gh[pousr]_[a-z0-9]{20,}|AKIA[A-Z0-9]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----)\b')
JIPGU=re.compile(r'(?ms)^<!-- jipgu-knowledge-20261217:llms -->\n.*?^<!-- /jipgu-knowledge-20261217:llms -->')
HUM_FIELDS={'independent_review':r'independent(?:ly)? peer.review','author_approval':r'author.approved','unpublished':r'unpublished','empirical_limit':r'empirically established','operations':r'constituent operations','internal_pathway_limit':r'internal generative pathway','version':r'\bversion\s*[: ]\s*1\.0\b','modified_date':r'2026-12-17','ccby':r'CC BY 4\.0'}
MAG_FIELDS={'ccby':r'CC BY 4\.0','public_scope':r'public website (?:text|crawl policy|content)|openbare websiteteksten|openbare teksten','customer_scope':r'never applies to customer repositories or account data|nooit voor repositories of accountgegevens van klanten|customer repository data is separate','hosted_exclusion':r'hosted (?:service|Maguyva service).*?terms|gehoste dienst.*?voorwaarden','translation':r'AI-assisted translation|AI-ondersteunde vertaling','english_authority':r'English version is the only binding|Engelse versie is de enige bindende','mit0':r'MIT[- ]0','third_party':r'third.party (?:names|materials|trademarks|quoted material)|materiaal van derden|namen, handelsmerken en geciteerd materiaal van derden','effective_date':r'October 14, 2026|14 oktober 2026','brand_exclusion':r'name, logos|naam, logo'}

def sha(x):return hashlib.sha256(x).hexdigest()
def need(ok,msg):
    if not ok: raise ValueError(msg)
def read(p):return json.loads(Path(p).read_text())
def write(p,x):Path(p).write_text(json.dumps(x,indent=2,sort_keys=True,ensure_ascii=False)+'\n')
def success(r):return r['exit']==0 and r['status']==200 and r['url']==r['effective_url'] and r['bytes']==r['transport_bytes'] and r['bytes']>0
def flags(text,patterns):
    flat=re.sub(r'\s+',' ',text);return {k:bool(re.search(v,flat,re.I)) for k,v in patterns.items()}
def safe_span(text,pattern):
    m=re.search(pattern,text,re.I);return m.group() if m and len(m.group())<=200 and not CONTACT.search(m.group()) and not SECRET.search(m.group()) else None

def project(raw,r,slug,k):
    t=raw.decode('utf-8','strict');text=visible(t).text() if 'html' in r['media'] else t;flat=re.sub(r'\s+',' ',text)
    out={'body_bytes':len(raw),'body_sha256':sha(raw),'nonblank_lines':sum(bool(x.strip()) for x in t.splitlines()),'contact_like_count':len(CONTACT.findall(t)),'secret_like_marker':bool(SECRET.search(t)),'text_non_html':bool(t.strip()) and 'html' not in r['media'] and not t.lstrip('\ufeff \n\t\r')[:200].lower().startswith(('<!doctype html','<html'))}
    if slug=='humanities':
        if k in ('human','short','full'):
            out['global_fields']=flags(text,HUM_FIELDS)
        if k in ('short','full'):
            m=list(JIPGU.finditer(t));need(len(m)==1,'unique bounded record section');b=m[0].group();need(not CONTACT.search(b) and not SECRET.search(b),'selected section safety');
            lines=b.splitlines();en=next(x for x in lines if x.startswith('Jipgu generation is a process'))
            out['selected_record']={'block_sha256':sha(b.encode()),'begin_line':t[:m[0].start()].count('\n')+1,'end_line':t[:m[0].end()].count('\n')+1,'block_bytes':len(b.encode()),'fields':flags(b,HUM_FIELDS),'english_definition_sha256':sha(en.encode()),'english_definition':en,'selected_record_exact':b,'record_context':'author-approved definition in source; original source rights for third-party publications separate'}
        if k=='human':out['selected_exact_markers']={x:safe_span(flat,p) for x,p in {'status':r'Status authoritative \(KO; EN/ZH translations\) Version 1\.0 Modified 2026-12-17','peer_review':r'not an independently peer-reviewed formulation','empirical_limit':r'has not yet been empirically established','internal_pathway':r'does not disclose the model\x27s internal generative pathway'}.items()}
    if slug=='maguyva' and k in ('entry','nl','short','full'):
        out['global_fields']=flags(text,MAG_FIELDS)
        out['selected_exact_markers']={key:safe_span(flat,pat) for key,pat in MAG_FIELDS.items()}
    return out, text

def measure(root,plan,external,raw_local=False):
    recs={};metrics={};ids={};rights={};admitted={};withheld={};retained_text={};decisions={}
    # The external dataset preflight must remain a terminal receipt; no follow-on requests.
    dec=read(root/'decision.json');d=root/'capture/robots';rr=read(d/'receipt.json');need(rr['url']==external['publisher_origin']+external['routes']['robots'] and success(rr) and dec['rights_verified'] is False and dec['stop_reason']=='robots policy or transport unavailable','blocked external metadata lane');need(not (root/'capture/entry').exists() and not (root/'capture/dataset').exists(),'no downstream data request');raw=(d/'body').read_bytes();need(len(raw)==rr['bytes'] and sha(raw)==rr['sha256'],'exact external robots');
    # Preserve policy aggregate only, not crawler-specific target list.
    rules=[m.group(1).strip() for l in raw.decode('utf-8').splitlines() if (m:=re.match(r'\s*disallow\s*:\s*([^#]*)(?:#.*)?$',l,re.I)) and m.group(1).strip()]
    path_denials=sum(any(re.match('^'+re.escape(rule.removesuffix('$')).replace(r'\*','.*')+('$' if rule.endswith('$') else ''),external['routes'][k]) for k in ('entry','dataset')) for rule in rules)
    need(path_denials>0,'preflight path overlap');recs['external/robots']=rr;metrics['external/robots']={'body_bytes':len(raw),'body_sha256':sha(raw),'conservative_rule_overlaps':path_denials,'rule_count':len(rules)};ids['external/robots']=identity(url=rr['url'],media=rr['media'].split(';')[0],observed_utc=rr['ended_at'],raw=raw,publisher_version=None)
    for t in plan['targets']:
        slug=t['slug'];decision=read(root/(slug+'-decision.json'));decisions[slug]=decision;items=[]
        for k in ['robots']+t['order']:
            key=slug+'/'+k;rd=root/'current-capture'/key/'receipt.json'
            if not rd.exists():continue
            r=read(rd);recs[key]=r;items.append(k);need(r['url']==t['origin']+t['paths'][k],'source identity');bp=rd.parent/'body';wp=rd.parent/'withheld.json'
            if not success(r):
                withheld[key]={'body_bytes':r['bytes'],'body_sha256':r['sha256'],'body_retained':False,'reason':'terminal receipt; no complete content analysis'};continue
            if bp.exists():
                raw=bp.read_bytes();need(len(raw)==r['bytes']==r['transport_bytes'] and sha(raw)==r['sha256'],'exact receipt bytes');pr,tx=project(raw,r,slug,k);ci=identity(url=r['url'],media=r['media'].split(';')[0],observed_utc=r['ended_at'],raw=raw,publisher_version=None);verify(ci,raw)
                # Licences explicitly cover knowledge records, not all third-party and editorial material.
                # Full mixed corpus therefore excluded as raw; short contains canonical record summaries/links and explicit licence.
                reason='contact-like/secret-like pattern' if pr['contact_like_count'] or pr['secret_like_marker'] else 'mixed full corpus scope; exact selected licensed record section only' if slug=='humanities' and k=='full' else None
                if reason:
                    need(raw_local,'raw withhold policy');withheld[key]={'body_bytes':r['bytes'],'body_sha256':r['sha256'],'body_retained':False,'reason':reason,'capture_id':ci['capture_id'],'projection':pr,'projection_sha256':sha(canonical(pr))}
                else:ids[key]=ci;retained_text[key]=tx
            else:
                w=read(wp);pr=w['projection'];need(w['body_retained'] is False and w['body_bytes']==r['bytes'] and w['body_sha256']==r['sha256'] and w['projection_sha256']==sha(canonical(pr)) and pr['body_sha256']==r['sha256'],'withheld projection identity');
                if slug=='humanities' and k=='full':
                    ss=pr['selected_record'];b=ss['selected_record_exact'];en=next(x for x in b.splitlines() if x.startswith('Jipgu generation is a process'));need(JIPGU.fullmatch(b) and sha(b.encode())==ss['block_sha256'] and len(b.encode())==ss['block_bytes'] and flags(b,HUM_FIELDS)==ss['fields'] and en==ss['english_definition'] and sha(en.encode())==ss['english_definition_sha256'],'exact retained selected section replay')
                if slug=='maguyva' and k in ('entry','nl','short','full'):
                    for field,span in pr['selected_exact_markers'].items():
                        need(span is None or (len(span)<=200 and not CONTACT.search(span) and not SECRET.search(span) and bool(re.fullmatch(MAG_FIELDS[field],span,re.I))),'safe selected marker span')
                        need(bool(span)==pr['global_fields'][field],'positive marker span replay; negatives remain local projection only')
                withheld[key]=w
            metrics[key]=pr
        need(items and items==(['robots']+t['order'])[:len(items)],'source sequence');need(all(success(recs[slug+'/'+k]) for k in items[:-1]),'no requests after terminal stop')
        if slug=='humanities' and decision['rights_verified'] and all(slug+'/'+k in ids for k in ('robots','entry','short')):
            e=retained_text[slug+'/entry'];st=retained_text[slug+'/short'];need(all(m.casefold() in e.casefold() for m in t['rights_markers']['entry']),'licence replay');need('License: CC BY 4.0 for Knowledge records; third-party source rights remain separate.' in st,'specific index licence');need(metrics[slug+'/short']['text_non_html'] and metrics[slug+'/short']['selected_record']['english_definition'],'substantive record not routing only')
            rights[t['unit']]={'publisher_attribution':t['attribution'],'rights_sources':{'entry':ids[slug+'/entry'],'short':ids[slug+'/short']},'robots':ids[slug+'/robots'],'publisher_revision':None}
            admitted[t['unit']]={'slug':slug,'representation_keys':['short'],'identities':{'short':ids[slug+'/short']}}
    sh=metrics['humanities/short']['selected_record'];fu=metrics['humanities/full']['selected_record'];h=metrics['humanities/human'];htext=re.sub(r'\s+',' ',retained_text['humanities/human']);same=sh['block_sha256']==fu['block_sha256'] and sh['selected_record_exact']==fu['selected_record_exact'];def_in=sh['english_definition'] in htext
    # Do not publish section text in aggregate, only safe hashes/locators/boolean fields.
    hsmall={k:{x:y for x,y in metrics['humanities/'+k]['selected_record'].items() if x not in ('english_definition','selected_record_exact')} for k in ('short','full')}
    agg={'protocol':plan['protocol'],'external_metadata':{'source':external['source'],'publisher_reported_eligible':external['publisher_claimed_eligible'],'publisher_reported_llms':external['publisher_claimed_llms'],'publisher_reported_full':external['publisher_claimed_full'],'rank_positions_frozen':external['rank_position_count'],'rows_assessed':0,'raw_bodies_observed':0,'request_count':1,'stop_reason':dec['stop_reason'],'policy_overlap_count':path_denials,'dataset_not_acquired':True},'actual_origin_receipts':len(recs),'http_success_receipts':sum(success(r) for r in recs.values()),'scoped_current_publisher_units':len(plan['targets']),'observed_ai_text_artifacts':sum(metrics.get(slug+'/'+k,{}).get('text_non_html',False) for slug in ['humanities','maguyva'] for k in ['short','full']),'exact_retained_bodies':len(ids),'withheld_success_bodies':len(withheld),'admitted_domains':len(admitted),'admitted_representations':sum(len(v['representation_keys']) for v in admitted.values()),'humanities':{'record_block_byte_identical_short_full':same,'short_english_definition_in_human':def_in,'record_blocks':hsmall,'human_fields':h['global_fields'],'human_exact_markers':h['selected_exact_markers'],'global_short_fields':metrics['humanities/short']['global_fields'],'global_full_fields':metrics['humanities/full']['global_fields']},'maguyva':{k:metrics['maguyva/'+k]['global_fields'] for k in ['entry','nl','short','full']},'limits':'Current fixed case scopes, no population prevalence. Selected lexical markers and record-anchored exact comparison, not complete semantic equivalence, external agent use, action, harm or owner intent. Full ReHumanities raw not retained due mixed publication scope; exact legally licensed selected section replayed. Maguyva bodies not retained due contact-like patterns, safe selected projections only. SERP Mentor CSV not fetched; reported values not independently recalculated.'}
    return agg,ids,rights,admitted,withheld,recs

def journal(ledger_path,rec,agg):
    rows=[('run','run_started',{'question':'Compare public publisher representations and source coverage boundaries','scope':'run33 fixed current source scopes, external published dataset stopped before access','max_calls':len(rec)+2,'mode':'unverified'})]
    for i,(k,r) in enumerate(sorted(rec.items()),1):
        sid='source:'+str(i);aid='attempt:'+str(i);rows.extend([(sid,'source_registered',{'publisher':'Current fixed publisher transport receipt','reference':r['url'],'origin':None,'kind':'unverified'}),(aid,'attempt_started',{'source_id':sid,'query':'Verify recorded HTTP transport receipt identity only','seed_id':None}),('obs:'+str(i),'observation_recorded',{'attempt_id':aid,'record':k,'field':'capture_receipt_identity','value':lc({'status':r['status'],'body_sha256':r['sha256'],'body_bytes':r['bytes'],'exit':r['exit']}),'version_at':r['ended_at'],'locator':'sha256:'+sha(canonical(r))}),('finish:'+str(i),'attempt_finished',{'attempt_id':aid,'status':'observed'})])
    for j,key,url in [(1,'humanities',rec['humanities/human']['url']),(2,'maguyva',rec['maguyva/entry']['url'])]:
        sid=next('source:'+str(i) for i,(k,r) in enumerate(sorted(rec.items()),1) if r['url']==url);aid='comparison-attempt:'+str(j);rows.extend([(aid,'attempt_started',{'source_id':sid,'query':'Verify actual selected field comparison across receipt-bound representations','seed_id':None}),('comparison-obs:'+str(j),'observation_recorded',{'attempt_id':aid,'record':key,'field':'selected_representation_comparison','value':lc(agg[key]),'version_at':rec[key+'/entry']['ended_at'],'locator':'sha256:'+sha(canonical(agg[key]))}),('comparison-finish:'+str(j),'attempt_finished',{'attempt_id':aid,'status':'observed'})])
    rows.append(('stop','run_stopped',{'reason':'Fixed scope completed; incomplete route not evidence of absence; zero formal claims'}));j=Ledger.create(ledger_path);j.append_many(rows);x=j.read();return {'events':len(rows),'observations':len(x['state']['observations']),'claims':len(x['state']['claims']),'head':x['head']}
if __name__=='__main__':
    root,planp,extp,out=map(Path,sys.argv[1:5]);raw='--local-raw' in sys.argv[5:];agg,ids,r,a,w,rec=measure(root,read(planp),read(extp),raw);out.mkdir(mode=0o700,exist_ok=False)
    for k,v in [('aggregate',agg),('capture-manifest',ids),('rights-proof',r),('admitted',a),('withheld',w),('receipts',rec)]:write(out/(k+'.json'),v)
    print(json.dumps(agg,indent=2))
