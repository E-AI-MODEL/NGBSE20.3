"""Bounded retrospective published-survey comparison; no origin calls or target lists.
Direct publisher metadata only, excluded fields never included in the projection.
"""
from collections import Counter
from pathlib import Path
import json,hashlib,datetime,sys,re
from ngbse.ledger import Ledger,canonical
from sampling import canonical_host

def need(ok,msg):
    if not ok:raise ValueError(msg)
def read(p):return json.loads(Path(p).read_text())
def write(p,x):Path(p).write_text(json.dumps(x,indent=2,sort_keys=True,ensure_ascii=False)+'\n')
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git_blob(raw):return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
def csha(x):return sha(canonical(x).encode())
def code(x):
    need(type(x) is int and -1<=x<=599,'invalid status code');return x

def llms(row):
    c=code(row['status_code']);st=row['status'];length=row['content_length_bytes'];need(type(length) is int and length>=0,'invalid llms reported length');
    if st=='found' and c==200:out='reported_positive'
    elif st=='not_found' and c==404:out='reported_root_404'
    elif st in ('html_page','parked_domain','empty') and c==200:out='rejected_representation'
    elif c!=200 and (st.startswith('http_') or st.startswith('error') or st=='timeout'):out='unresolved'
    else:out='unknown_or_inconsistent'
    return {'state':out,'http_code':c,'reported_length':length,'length_unit':'decoded stripped text codepoints (collector len), publisher field labelled bytes'}

def agents(row):
    c=code(row['status_code']);b=row['has_agents_txt'];need(type(b) is bool,'agent boolean');n=row['content_length'];need(type(n) is int and n>=0,'agents length');
    if b and c==200:out='reported_positive'
    elif not b and c==404:out='reported_root_404'
    elif not b and c==200:out='rejected_or_nonqualifying_200'
    elif not b and c!=200:out='unresolved'
    else:out='unknown_or_inconsistent'
    ts=row['timestamp'];need(isinstance(ts,str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z',ts),'timestamp malformed');
    return {'state':out,'http_code':c,'publisher_boolean':b,'reported_length':n,'length_unit':'decoded stripped text codepoints (collector len)','survey_date':ts[:10]}

def robots(row):
    st=row['robots_txt_status'];need(isinstance(st,str),'robots status');out='reported_response' if st=='ok' else 'reported_root_404' if st=='not_found' else 'unresolved' if st.startswith(('http_','error','timeout')) else 'unknown_or_inconsistent'
    return {'state':out}

def summarize(records):
    states={k:Counter() for k in ('llms','agents','robots')};comparable=Counter();all_pairs=Counter();triple=Counter();dates=Counter();size_bands={k:Counter() for k in ('llms','agents')};found_counts=Counter()
    for r in records:
        f={k:v['state'] if v else 'not_in_source' for k,v in r['observations'].items()}
        for k,v in f.items():states[k][v]+=1
        a,b,c=f['llms'],f['agents'],f['robots'];all_pairs[a+' / '+b]+=1
        if a in ('reported_positive','reported_root_404') and b in ('reported_positive','reported_root_404'):comparable[a+' / '+b]+=1
        if c!='not_in_source':triple['robots_matched']+=1
        if b!='not_in_source' and c!='not_in_source':triple['all_three_matched']+=1
        if r['observations']['agents'] and 'survey_date' in r['observations']['agents']:dates[r['observations']['agents']['survey_date']]+=1
        for k in ('llms','agents'):
            v=r['observations'][k]
            if v and v['state']=='reported_positive':
                n=v['reported_length'];size_bands[k]['<1k' if n<1000 else '1k–<10k' if n<10000 else '10k–<100k' if n<100000 else '>=100k']+=1;found_counts[k]+=1
    return {'outcomes':{k:dict(v) for k,v in states.items()},'llms_agents_all_pairs':dict(all_pairs),'llms_agents_explicit_comparable':dict(comparable),'overlap':dict(triple),'agents_survey_date_distribution':dict(dates),'positive_reported_length_bands_codepoints':{k:dict(v) for k,v in size_bands.items()},'positive_counts':dict(found_counts)}

def measure(root,plan,receipts):
    records={};metadata={};maps={};identities={};
    for k,fn in [('llms',llms),('agents',agents),('robots',robots)]:
        raw=(root/(k+'.json')).read_bytes();r=receipts[k];src=plan['sources'][k];need(git_blob(raw)==src['blob']==r['blob'] and sha(raw)==r['sha256'] and len(raw)==r['bytes'],'pinned blob identity');need(r['status']==200,'source transport');d=json.loads(raw);m=d['metadata'];sites=d['sites'];need(type(sites) is list and type(m['total_sites']) is int and len(sites)==m['total_sites'],'publisher count does not match rows');need(re.fullmatch(r'\d{4}-\d{2}-\d{2}',m['date']),'publisher date');
        metadata[k]={'publisher_date':m['date'],'publisher_total_sites':m['total_sites'],'pinned_blob':src['blob'],'sha256':r['sha256'],'bytes':r['bytes']}
        if k in ('llms','agents'):
            name='sites_with_'+k+'_txt';need(type(m[name]) is int,'published positive count');metadata[k]['publisher_positive']=m[name]
        # No raw target list exported. Source order only, exact host identity, no aliases.
        idx={};dup=set()
        for i,row in enumerate(sites,1):
            host=canonical_host(row['domain']);need(host,'invalid host')
            if host in idx:dup.add(host)
            else:idx[host]=(i,row)
        maps[k]=idx;identities[k]=dup;metadata[k]['distinct_hosts']=len(idx);metadata[k]['duplicate_host_units']=len(dup)
    selected=list(maps['llms'])[:plan['budget']['max_distinct_units']];need(0<len(selected)<=500,'selection max');
    for n,host in enumerate(selected,1):
        rec={'ordinal':n,'observations':{}}
        for k,fn in [('llms',llms),('agents',agents),('robots',robots)]:
            if host in identities[k]: rec['observations'][k]={'state':'ambiguous_duplicate'}
            elif host not in maps[k]:rec['observations'][k]=None
            else:
                i,row=maps[k][host];value=fn(row);value.update({'source_row_ordinal':i,'source_row_digest':csha(row)});rec['observations'][k]=value
        records[n]=rec
    recs=list(records.values());agg={'protocol':plan['protocol'],'publisher_revision':plan['revision'],'actual_source_blobs':3,'distinct_units_assessed':len(recs),'source_metadata':metadata,'selection':'one primary llms publisher frame, source-order exact host, no backfill','record_projection_sha256':csha(recs),'counts':summarize(recs),'origin_site_calls':0,'raw_llms_or_agents_bodies':0,'broad_or_targeted_count':0,'models_run':0,'limits':plan['counter_observation']}
    return agg,recs

def verify_projection(proj,agg):
    need(len(proj)==agg['distinct_units_assessed']<=500 and [r['ordinal'] for r in proj]==list(range(1,len(proj)+1)),'scope ordinal');need(csha(proj)==agg['record_projection_sha256'],'projection integrity');need(summarize(proj)==agg['counts'],'aggregate parity');
    # Allowed projection fields only; no hostname, direct instructions, bot policy or source text.
    for r in proj:
        need(set(r)=={'ordinal','observations'} and set(r['observations'])=={'llms','agents','robots'},'projection schema')
        for k,v in r['observations'].items():
            if not v:continue
            need(set(v)<={'state','http_code','publisher_boolean','reported_length','length_unit','survey_date','source_row_ordinal','source_row_digest'},'no extra source fields')
            if 'source_row_digest' in v:need(re.fullmatch('[a-f0-9]{64}',v['source_row_digest']) and v['source_row_ordinal']>0,'row locator')
    return True

def native(ledger_path,agg,proj,receipts):
    rows=[('run','run_started',{'question':'Analyze status semantics and overlap of fixed published historical survey metadata','scope':'one source-defined llms frame, no origin website requests or per-target findings','max_calls':3,'mode':'unverified'})]
    for k in ['llms','agents','robots']:
        sid='src:'+k;aid='attempt:'+k;r=receipts[k];rows.extend([(sid,'source_registered',{'publisher':'LightLayer published survey metadata','reference':r['url'],'origin':None,'kind':'unverified'}),(aid,'attempt_started',{'source_id':sid,'query':'Pinned historical metadata rows; no original website acquisition','seed_id':None})]);n=0
        for v in proj:
            o=v['observations'][k]
            if not o:continue
            n+=1;name='unit:'+str(v['ordinal']);rows.append(('obs:'+k+':'+name,'observation_recorded',{'attempt_id':aid,'record':name,'field':'published_metadata_state','value':canonical(o),'version_at':agg['source_metadata'][k]['publisher_date']+'T00:00:00Z','locator':r['url']+'#row='+str(o.get('source_row_ordinal','ambiguous'))}))
        rows.append(('finish:'+k,'attempt_finished',{'attempt_id':aid,'status':'observed' if n else 'no_result'}))
    rows.append(('stop','run_stopped',{'reason':'Bounded retrospective comparison complete; zero formal claims'}));j=Ledger.create(ledger_path);j.append_many(rows);x=j.read();return {'head':x['head'],'events':len(rows),'observations':len(x['state']['observations']),'claims':len(x['state']['claims'])}
