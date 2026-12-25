"""Bounded retrospective cross-source coverage/semantic comparison.
No network calls, no direct website requests; public output aggregates only.
"""
from collections import Counter
from pathlib import Path
import csv,datetime,hashlib,json,re,sys
from sampling import canonical_host
from ngbse.ledger import Ledger,canonical

def need(ok,msg):
    if not ok:raise ValueError(msg)
def read(p):return json.loads(p.read_text())
def sha(b):return hashlib.sha256(b).hexdigest()
def dt(v):return datetime.datetime.fromisoformat(v.replace('Z','+00:00'))
def norm(v):
    try:return canonical_host(v)
    except ValueError:return None
def boolean(v):
    v=v.strip().lower();need(v in ('true','false'),'invalid boolean');return v=='true'
def source_q(row,line):
    status=row['llms_txt'] or 'not_recorded';need(status in ('found','absent','not_fetched','not_recorded'),'unknown QueryRev status'); robots=row['robots_txt'];need(robots in ('file','missing',''),'unknown robots status');size=row['llms_txt_bytes'];need(size=='' or int(size)>=0,'invalid file length');
    return {'row_line':line,'row_sha256':sha(canonical(row).encode()),'llms_state':status,'robots_readable':robots=='file','bytes':int(size) if size else None}
def source_d(row,line):
    reachable=boolean(row['reachable']);found=boolean(row['llmsTxtFound']);size=row['llmsTxtSizeChars'];need(size=='' or int(size)>=0,'invalid size');state='reported_found' if found and reachable else 'reported_positive_with_unreachable_flag' if found else 'publisher_negative_reachable' if reachable else 'not_observed_unreachable';return {'row_line':line,'row_sha256':sha(canonical(row).encode()),'llms_state':state,'reachable':reachable,'found_boolean':found,'size_chars':int(size) if size else None,'audited_at':row['auditedAt']}
def counters(records):
    cnt={x:Counter() for x in ('oct','nov','dec')}; transitions=Counter(); comparable=Counter(); flags=Counter(); cross=Counter()
    for r in records:
        states={k:v['llms_state'] if v else 'not_in_source' for k,v in r['observations'].items()}
        for k,v in states.items():cnt[k][v]+=1
        o,n,d=(states[k] for k in ('oct','nov','dec')); transitions[o+' -> '+n]+=1
        if r['same_identity_oct_nov'] and o in ('found','absent') and n in ('found','absent'):comparable[o+' -> '+n]+=1
        if r['same_identity_oct_nov'] and o!=n and (o=='not_fetched' or n=='not_fetched'):flags['not_fetched_transition_excluded']+=1
        if r['same_identity_oct_nov'] and n in ('found','absent') and d in ('reported_found','publisher_negative_reachable'):cross[n+' -> '+d]+=1
        if r['observations']['dec'] and r['observations']['dec'].get('reachable') is False:flags['dec_unreachable_not_negative']+=1
        if r['identity_mismatch']:flags['oct_nov_identity_mismatch']+=1
    return {'outcomes':{k:dict(v) for k,v in cnt.items()},'oct_nov_all_transitions':dict(transitions),'oct_nov_explicit_same_identity':dict(comparable),'nov_dec_explicit_cross_publisher':dict(cross),'excluded_or_uncertain':dict(flags)}
def inspect(root,projection=None):
    p=read(root/'plan.json');rec=read(root/'receipts.json');ranks=p['ranks'];need(len(set(ranks))==len(ranks)==500 and Counter((r-1)//1000 for r in ranks)=={i:50 for i in range(10)},'rank selection');need(sha((json.dumps(ranks,separators=(',',':'))+'\n').encode())==p['selection_sha256'],'selection hash')
    for n,x in [('oct','QueryRevREADME.md'),('dec','ForgeREADME.md')]:need(sha((root/x).read_bytes())==p['sources'][n]['readme_sha256'],'pinned README');
    need('License: CC BY 4.0.' in (root/'QueryRevREADME.md').read_text() and 'MIT License' in (root/'ForgeREADME.md').read_text(),'licenses')
    inputs={}
    for k in ('oct','nov','dec'):
        raw=(root/(k+'.csv')).read_bytes();r=rec[k];need(r['exit']==0 and r['result'].startswith('200 ') and int(r['result'].split()[-1])==len(raw)<10_000_000 and dt(p['registered_utc'])<dt(r['start'])<dt(r['end']),'receipt '+k);inputs[k]={'sha256':sha(raw),'bytes':len(raw),'source':p['sources'][k],'receipt':r}
    maps={};rows={};rankset=set(ranks)
    for k in ('oct','nov'):
        m={};total=0
        with (root/(k+'.csv')).open(encoding='utf-8-sig',newline='') as f:
            rr=csv.DictReader(f);need({'rank','domain','llms_txt','robots_txt','llms_txt_bytes'}<=set(rr.fieldnames),'source schema '+k)
            for row in rr:
                total+=1; rank=int(row['rank']);
                if rank not in rankset:continue
                need(rank not in m,'duplicate selected rank '+k); host=norm(row['domain']);need(host is not None,'selected domain invalid');m[rank]=(host,source_q(row,rr.line_num))
        rows[k]=total;maps[k]=m
    need(rows['oct']==rows['nov']==9973,'fixed panel row count')
    selected={x[0] for x in maps['oct'].values()}|{x[0] for x in maps['nov'].values()};need(len(selected)<=500,'distinct domain cap');decmap={};dupes=set();total=0
    with (root/'dec.csv').open(encoding='utf-8-sig',newline='') as f:
        rr=csv.DictReader(f);need({'domain','reachable','llmsTxtFound','llmsTxtSizeChars','auditedAt'}<=set(rr.fieldnames),'dec schema')
        for row in rr:
            total+=1; host=norm(row['domain']);
            if host not in selected:continue
            if host in decmap:dupes.add(host);continue
            decmap[host]=source_d(row,rr.line_num)
    rows['dec']=total;need(total==10000,'dec row count')
    for h in dupes:decmap[h]={'llms_state':'ambiguous_duplicate'}
    records=[]
    for rank in ranks:
        o=maps['oct'].get(rank);n=maps['nov'].get(rank);same=bool(o and n and o[0]==n[0]);mismatch=bool(o and n and o[0]!=n[0]);host=o[0] if o else n[0] if n else None;d=decmap.get(host) if host and not mismatch else None
        records.append({'rank':rank,'stratum':(rank-1)//1000+1,'domain_digest':sha(host.encode()) if host else None,'same_identity_oct_nov':same,'identity_mismatch':mismatch,'observations':{'oct':o[1] if o else None,'nov':n[1] if n else None,'dec':d}})
    if projection is not None:need(records==projection,'selected projections differ')
    out={'plan_sha256':sha((root/'plan.json').read_bytes()),'selection_sha256':p['selection_sha256'],'rank_positions':len(ranks),'distinct_units':len(selected),'source_row_counts':rows,'inputs':inputs,'matched_oct_nov':sum(r['same_identity_oct_nov'] for r in records),'matched_dec':sum(r['observations']['dec'] is not None for r in records),'dec_duplicates':len(dupes),'counts':counters(records),'record_projection_sha256':sha(canonical(records).encode()),'limits':['Source publisher heuristics, not raw representation content or current observation; no broad count.','Different measurement dates and method definitions; no causal or precise change-time inference.','No site-identifying results or crawler access policies in public output. Top-10k external frame is not frozen study frame.']};return out,records

def record(root):
    out,records=inspect(root);(root/'projection.json').write_text(json.dumps(records,indent=2)+'\n');j=Ledger.create(root/'panel.sqlite');rows=[('run','run_started',{'question':'How much explicit historical presence data survives a cross-publisher panel comparison?','scope':'three pinned datasets, 500 frozen rank positions, no origin access','max_calls':3,'mode':'unverified'})]
    for k,src in out['inputs'].items():
        sid='src:'+k;aid='attempt:'+k;url=src['receipt']['url'];rows.extend([(sid,'source_registered',{'publisher':'QueryRev Research' if k!='dec' else 'ForgeCrawl','reference':url,'origin':None,'kind':'unverified'}),(aid,'attempt_started',{'source_id':sid,'query':'fixed publisher dataset projection','seed_id':None})]);
        count=0
        for r in records:
            v=r['observations'][k]
            if not v:continue
            count+=1;name=f"rank-{r['rank']}";rows.append((f'obs:{k}:{name}','observation_recorded',{'attempt_id':aid,'record':name,'field':'published_metadata','value':canonical(v),'version_at':src['source']['date']+'T00:00:00Z','locator':url+'#row='+str(v.get('row_line','ambiguous'))}))
        rows.append(('finish:'+k,'attempt_finished',{'attempt_id':aid,'status':'observed' if count else 'no_result'}))
    rows.append(('stop','run_stopped',{'reason':'bounded historical metadata comparison; no formal claims'}));j.append_many(rows);x=j.read();out['native_ledger']={'head':x['head'],'observations':len(x['state']['observations']),'claims':len(x['state']['claims'])};return out

def verify(root):
    out,records=inspect(root,read(root/'projection.json'));x=Ledger(root/'panel.sqlite').read();out['native_ledger']={'head':x['head'],'observations':len(x['state']['observations']),'claims':len(x['state']['claims'])};need(out['native_ledger']['observations']==sum(sum(v is not None for v in r['observations'].values()) for r in records),'ledger count');return out
if __name__=='__main__':
    root=Path(sys.argv[2]);print(json.dumps(record(root) if sys.argv[1]=='record' else verify(root),indent=2))
