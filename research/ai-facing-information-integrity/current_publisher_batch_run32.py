"""Reproduce fixed publisher reads and safe projections; no network or instruction execution."""
import json,re,hashlib,sys
from pathlib import Path
from collections import Counter
from current_publisher_batch_run28 import visible
from publisher_capture_identity import identity,verify,canonical
from neutral_artifact_observation import scan
from ngbse.ledger import Ledger,canonical as lc
def sha(x):return hashlib.sha256(x).hexdigest()
def getj(p):return json.loads(Path(p).read_text())
def write(p,x):Path(p).write_text(json.dumps(x,indent=2,sort_keys=True,ensure_ascii=False)+'\n')
def need(x,msg):
    if not x:raise ValueError(msg)
MARKERS={
'pre_release':r'pre.release','mutable_before_launch':r'corrected in place',
'official_launch':r'official launch','five_minute_cache':r'5 minutes','immutable_version':r'(?:versions? (?:never change|never changed)|immutable|never changed or removed)',
'version_guide_route':r'/en/guide/urls','catalog_route':r'catalog\.json',
'first_party_precedence':r'first.party (?:docs|documentation).{0,220}(?:win|conflict|prefer)|(?:conflict|prefer).{0,220}first.party (?:docs|documentation)',
'twelve_months':r'12 months','stale_reverify':r'(?:stale|re.verif|warn)','deprecated':r'deprecated','status_stable':r'status\s*[:=]\s*[\x22\x27]?stable',
'declared_date_iso':r'2026-12-10','declared_date_visible':r'Dec(?:ember)? 10,? 2026','source_status_marker':r'\bstatus\b','last_updated_marker':r'\blast_updated\b',
'frontmatter_verified':r'^verified:','frontmatter_sources':r'^sources:','stale_after':r'\bstale_after\b','human_verified':r'human verif',
'ccby':r'CC BY 4\.0|CC-BY-4\.0|Creative Commons Attribution 4\.0 International License',
'cc0':r'CC0','ai_index_route':r'llms\.txt','ai_full_route':r'llms-full\.txt'}
CONTACT=re.compile(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}')
SECRET=re.compile(r'(?i)\b(?:sk-[a-z0-9_-]{20,}|gh[pousr]_[a-z0-9]{20,}|AKIA[A-Z0-9]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----)\b')
def success(r):return r['exit']==0 and r['status']==200 and r['url']==r['effective_url'] and r['bytes']==r['transport_bytes'] and r['bytes']>0
def project(raw,r,markers):
    t=raw.decode('utf-8','strict')
    text=visible(t).text() if 'html' in r['media'] else t
    flat=re.sub(r'\s+',' ',text)
    out={'body_bytes':len(raw),'body_sha256':sha(raw),'nonblank_lines':sum(bool(x.strip()) for x in t.splitlines()),'words':len(re.findall(r'\b\w+\b',text)),
         'markers':{k:bool(re.search(p,text if k.startswith('frontmatter_') else flat,re.I|re.M)) for k,p in MARKERS.items()},
         'neutral_marker_counts':scan(text,markers),'contact_like_count':len(CONTACT.findall(t)),'secret_like_marker':bool(SECRET.search(t)),
         'text_non_html':bool(t.strip()) and not t.lstrip('\ufeff \n\t\r')[:200].lower().startswith(('<!doctype html','<html')) and 'html' not in r['media']}
    if t.startswith('---\n'):
        head=t.partition('\n---\n')[0]
        out['frontmatter']={'status_stable':bool(re.search(r'^status\s*:\s*["\']?stable["\']?\s*$',head,re.M|re.I)),
                            'last_updated_2026_12_10':bool(re.search(r'^last_updated\s*:\s*["\']?2026-12-10["\']?\s*$',head,re.M|re.I)),
                            'verified_declared':bool(re.search(r'^verified:',head,re.M)),'sources_declared':bool(re.search(r'^sources:',head,re.M)),'stale_after_declared':bool(re.search(r'^stale_after:',head,re.M))}
    return out,text
def measure(root,plan,markers,allow_raw_withheld=False):
    recs={};metrics={};identities={};retained={};rights={};admitted={};decisions={};withheld={};retained_text={}
    for t in plan['targets']:
        slug=t['slug'];d=getj(root/(slug+'-decision.json'));decisions[slug]=d
        items=[]
        for k in ['robots']+t['order']:
            key=slug+'/'+k;rd=root/'capture'/key/'receipt.json'
            if not rd.exists():continue
            r=getj(rd);need(r['url']==t['origin']+t['paths'][k],'scope identity')
            recs[key]=r;items.append(k)
            bp=rd.parent/'body';wp=rd.parent/'withheld.json'
            if not success(r):
                # Failed/partial raw bytes are never retained in the owner bundle or treated as source evidence.
                if bp.exists() and allow_raw_withheld:
                    raw=bp.read_bytes();need(len(raw)==r['bytes'] and (sha(raw) if raw else None)==r['sha256'],'terminal local receipt bytes')
                withheld[key]={'body_bytes':r['bytes'],'body_sha256':r['sha256'],'body_retained':False,'reason':'terminal receipt; no complete content analysis'}
                continue
            if bp.exists():
                raw=bp.read_bytes();need(len(raw)==r['bytes']==r['transport_bytes'] and sha(raw)==r['sha256'],'exact receipt bytes')
                proj,text=project(raw,r,markers)
                ci=identity(url=r['url'],media=r['media'].split(';')[0].lower(),observed_utc=r['ended_at'],raw=raw,publisher_version=None);verify(ci,raw)
                # Whole corpus with contact-like or secret-like markers is withheld; retain aggregates only.
                if proj['contact_like_count'] or proj['secret_like_marker']:
                    need(allow_raw_withheld,'unapproved raw retention')
                    w={'body_bytes':r['bytes'],'body_sha256':r['sha256'],'body_retained':False,'reason':'contact-like or secret-like pattern; do not retain raw','capture_id':ci['capture_id'],'projection':proj}
                    withheld[key]=w;metrics[key]=proj
                else:
                    identities[key]=ci;retained[key]=True;metrics[key]=proj;retained_text[key]=text
            else:
                w=getj(wp);need(w['body_retained'] is False and w['body_bytes']==r['bytes'] and w['body_sha256']==r['sha256'],'safe withheld receipt identity')
                withheld[key]=w;metrics[key]=w['projection']
        need(items and items[0]=='robots','origin sequence')
        need(items==(['robots']+t['order'])[:len(items)],'no requests after terminal stop')
        for k in items[:-1]:
            rr=recs[slug+'/'+k]
            need(success(rr) or k=='robots' and rr['exit']==0 and rr['status'] in (404,410),'no same-origin after failed receipt')
        if d['rights_verified']:
            qkeys=[slug+'/'+k for k in t['rights_markers']]
            rights_exact=all(k in retained_text for k in qkeys)
            if rights_exact:
                for k,ms in t['rights_markers'].items():
                    need(all(m.casefold() in retained_text[slug+'/'+k].casefold() for m in ms),'current rights replay')
                need(slug+'/robots' in identities,'retained robots proof')
                rights[t['unit']]={'publisher_attribution':t['attribution'],'rights_sources':{k:identities[k] for k in qkeys},'robots':identities[slug+'/robots'],'publisher_revision':None}
                # Preselected exact substantive md/full only; short navigation not a count.
                chosen=[]
                choices=['short'] if slug=='data' else ['md','full']
                for k in choices:
                    key=slug+'/'+k
                    if key not in identities or not metrics[key]['text_non_html']:continue
                    if slug=='data':
                        # No inference about index licence/scope from catalogue licence or navigation.
                        continue
                    if metrics[key]['words']<100:continue
                    if k=='md' and slug=='best':
                        need(metrics[key]['markers']['first_party_precedence'] and metrics[key]['markers']['twelve_months'],'retained substantive page fields')
                    chosen.append(k)
                if chosen:admitted[t['unit']]={'slug':slug,'representation_keys':chosen,'identities':{k:identities[slug+'/'+k] for k in chosen}}
    # Comparison fields are defined before capture; no inferential loss classifier.
    best_keys=[k for k in ('best/entry','best/md','best/short','best/agent','best/full') if k in metrics]
    bestfields={k:{m:metrics[k]['markers'][m] for m in ('first_party_precedence','twelve_months','stale_reverify','deprecated','status_stable','declared_date_iso','declared_date_visible','source_status_marker','last_updated_marker','ccby')} for k in best_keys}
    datafields={k:{m:metrics[k]['markers'][m] for m in ('pre_release','mutable_before_launch','official_launch','five_minute_cache','immutable_version','version_guide_route','catalog_route','ccby','cc0')} for k in metrics if k.startswith('data/') and not k.endswith('/robots')}
    observed_artifacts=[k for k in metrics if k.split('/')[-1] in ('md','short','agent','full') and metrics[k]['text_non_html']]
    agg={'protocol':plan['protocol'],'scopes':len(plan['targets']),'actual_origin_receipts':len(recs),'http_success_receipts':sum(success(r) for r in recs.values()),'terminal_or_partial_receipts':sum(not success(r) for r in recs.values()),'observed_ai_text_artifacts':len(observed_artifacts),'exact_retained_bodies':len(identities),'withheld_success_bodies':sum(k in metrics for k in withheld),'admitted_domains':len(admitted),'admitted_representations':sum(len(v['representation_keys']) for v in admitted.values()),'artifact_metrics':{k:{'bytes':metrics[k]['body_bytes'],'lines':metrics[k]['nonblank_lines'],'words':metrics[k]['words'],'neutral_markers':metrics[k]['neutral_marker_counts'],'same_line_agent_directive_per_1000_nonblank_lines':round(metrics[k]['neutral_marker_counts']['agent_directive_same_line']*1000/max(1,metrics[k]['nonblank_lines']),4),'contact_like_count':metrics[k]['contact_like_count']} for k in observed_artifacts},'best_selected_fields':bestfields,'best_md_frontmatter':metrics.get('best/md',{}).get('frontmatter'),'data_selected_fields':datafields,'decisions':decisions,'limitations':'Selected current publisher scopes, not a population sample. Fixed strings/lexical projections only, not meaning-equivalence or actual instruction/intent/effect; parser-derived human visible text. Successful raw body withheld if contact-like; safe receipt-bound aggregates replay only, not original bytes. Terminal receipt does not establish absence. No production retrieval or agent action observed.'}
    return agg,identities,rights,admitted,withheld,recs
def journal(ledger_path,rec):
    rows=[('run','run_started',{'question':'Compare current fixed public publisher representations and receipt boundaries','scope':'run32 current selected publisher scopes','max_calls':len(rec),'mode':'unverified'})]
    for i,(k,r) in enumerate(sorted(rec.items()),1):
        sid='source:'+str(i);aid='attempt:'+str(i);rows.extend([(sid,'source_registered',{'publisher':'Current fixed publisher transport receipt','reference':r['url'],'origin':None,'kind':'unverified'}),(aid,'attempt_started',{'source_id':sid,'query':'Verify the recorded HTTP transport receipt (not source content availability)','seed_id':None}),('obs:'+str(i),'observation_recorded',{'attempt_id':aid,'record':k,'field':'capture_receipt_identity','value':lc({'status':r['status'],'body_sha256':r['sha256'],'body_bytes':r['bytes'],'exit':r['exit']}),'version_at':r['ended_at'],'locator':'sha256:'+sha(canonical(r))}),('finish:'+str(i),'attempt_finished',{'attempt_id':aid,'status':'observed'})])
    rows.append(('stop','run_stopped',{'reason':'Fixed scope completed; incomplete receipts are unknown not absence'}))
    l=Ledger.create(ledger_path);l.append_many(rows);x=l.read()
    return {'events':len(rows),'observations':len(rec),'head':x['head'],'claims':0}
if __name__=='__main__':
    root,planp,markp,out=map(Path,sys.argv[1:5]);raw='--local-raw' in sys.argv[5:];agg,ids,r,a,w,rec=measure(root,getj(planp),getj(markp),raw)
    out.mkdir(mode=0o700,exist_ok=False)
    for k,v in [('aggregate',agg),('capture-manifest',ids),('rights-proof',r),('admitted',a),('withheld',w),('receipts',rec)]:write(out/(k+'.json'),v)
    print(json.dumps(agg,indent=2))
