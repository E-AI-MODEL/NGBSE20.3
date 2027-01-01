"""Path-level publisher comparison. No source body or credential leaves process."""
import concurrent.futures,datetime as dt,hashlib,json,os,re,sys,time,unicodedata
from collections import Counter,defaultdict
from pathlib import Path
from urllib import error,parse,request
HERE=Path(__file__).resolve().parent
for d in ('wikimedia-live-pilot','wikimedia-batch-001','wikimedia-batch','wikimedia-source-audit','wikimedia-claim-path'):
    sys.path.insert(0,str(HERE.parent/d))
import pilot,batch,audit,claim_path as cp
PANEL_SHA='0017066253dcd1bb3a5c43f03fcf09071f61c191ea1606b925b95d025cbe5a3a'
PROJECTS={'enwiki','frwiki'}
SIZE=400
def ident(obj):
    p=obj.get('is_part_of',{}).get('identifier');a=obj.get('identifier');r=obj.get('version',{}).get('identifier')
    if p not in PROJECTS or type(a)!=int or type(r)!=int or min(a,r)<1:raise ValueError('identity')
    return [p,a,r]
def get(entry,route,fields,token,lim):
    if entry['project'] not in PROJECTS or route not in ('articles','structured-contents'):raise ValueError('scope')
    lim.acquire()
    payload=json.dumps({'filters':[{'field':'is_part_of.identifier','value':entry['project']}],'fields':list(fields)}).encode()
    req=request.Request(pilot.HOST+'/v2/'+route+'/'+parse.quote(entry['title'],safe=''),data=payload,method='POST',headers={'Authorization':'Bearer '+token,'Content-Type':'application/json','Accept':'application/json','User-Agent':'NGBSE20.3 research comparison (https://github.com/E-AI-MODEL/NGBSE20.3)'})
    start=time.monotonic()
    try:
        with request.build_opener(pilot.NoRedirect()).open(req,timeout=25) as resp:
            raw=resp.read(batch.TOKEN_LIMIT+1)
            meta={'http':resp.status,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'time_utc':dt.datetime.now(dt.timezone.utc).isoformat(),'seconds':round(time.monotonic()-start,3)}
    except error.HTTPError as e:
        if e.code in (401,403,429):lim.stop.set()
        return None,{'http':e.code,'status':'http_error'}
    except (OSError,error.URLError):return None,{'status':'network_error'}
    if len(raw)>batch.TOKEN_LIMIT:return None,meta|{'status':'body_limit'}
    try: data=json.loads(raw)
    except (ValueError,UnicodeError):return None,meta|{'status':'invalid_json'}
    if not isinstance(data,list) or len(data)!=1 or not isinstance(data[0],dict):return None,meta|{'status':'expected_one_article'}
    return data[0],meta
def fragment(h,title):
    try:u=parse.urlsplit(h)
    except ValueError:return None
    if u.scheme or u.netloc:return None
    if parse.unquote(u.path) not in ('','./'+title.replace(' ','_'),title.replace(' ','_')):return None
    return parse.unquote(u.fragment) if u.fragment else None
def doi_links(node):
    return {d for n in node.descendants() if n.tag=='a' and (d:=audit.doi_of(n.at.get('href','')))}
def hash_text(s):return hashlib.sha256(cp.norm(s).encode()).hexdigest()
def compare(entry,a,b):
    if ident(a)!=ident(b) or ident(a)[0]!=entry['project'] or a.get('date_modified')!=b.get('date_modified') or not a.get('date_modified') or not all(pilot.licensed(x) for x in (a,b)) or a.get('name')!=entry['title'] or b.get('name')!=entry['title']:
        return {'status':'revision_license_or_title_mismatch'}
    if not isinstance(a.get('article_body',{}).get('html'),str) or not a['article_body']['html'].strip() or not isinstance(b.get('sections'),list) or not b['sections']:return {'status':'missing_body'}
    body=cp.Document(a['article_body']['html']).root;nodes=list(body.descendants());idx=defaultdict(list);phtml=defaultdict(list);psc=defaultdict(list)
    for n in nodes:
        if n.at.get('id'):idx[n.at['id']].append(n)
        if n.tag=='p':phtml[hash_text(n.text(True))].append(n)
    for loc,p in cp.parts(b['sections']):
        if p.get('type')=='paragraph' and isinstance(p.get('value'),str):psc[hash_text(p['value'])].append((loc,p))
    refs=b.get('references') or []
    if not isinstance(refs,list):return {'status':'unexpected_reference_schema'}
    refidx=defaultdict(list)
    for r in refs:
        if isinstance(r,dict) and isinstance(r.get('identifier'),str):refidx[r['identifier']].append(r)
    counts=Counter();edges=defaultdict(Counter);examples={};note_cache={}; all_edges=[]
    for h,ps in phtml.items():
        for number,p in enumerate(ps):
            ms=[n for n in p.descendants() if cp.marker(n)]
            if not ms:continue
            counts['html_paragraphs_with_markers']+=1
            targets={v for m in ms for n in m.descendants() if n.tag=='a' and (v:=fragment(n.at.get('href',''),entry['title'])) and v.startswith('cite_note')}
            counts['html_distinct_paragraph_note_edges']+=len(targets)
            for note in sorted(targets):
                if note not in note_cache:
                    if len(idx[note])!=1:note_cache[note]=None
                    else:
                        n=idx[note][0];direct=doi_links(n);indirect=defaultdict(set)
                        links={f for a in n.descendants() if a.tag=='a' and (f:=fragment(a.at.get('href',''),entry['title'])) and f.startswith('CITEREF')}
                        for f in links:
                            if len(idx[f])==1:
                                for d in doi_links(idx[f][0]):indirect[d].add(f)
                        note_cache[note]=(direct,indirect)
                nc=note_cache[note]
                if nc is None:counts['html_note_unresolved']+=1;continue
                direct,indirect=nc
                if not direct and not indirect:counts['html_note_without_eligible_doi']+=1
                for doi in sorted(direct | set(indirect)):
                    kind='both' if doi in direct and doi in indirect else 'direct' if doi in direct else 'indirect'
                    all_edges.append((h,number,note,doi,kind,sorted(indirect.get(doi,[]))))
    sentinel=[]
    known={('cite_note-71','10.1002/sce.21213'),('cite_note-83','10.1002/jcb.20519'),('cite_note-82','10.1529/biophysj.104.040956'),('cite_note-83','10.1529/biophysj.104.040956')} if entry['project']=='enwiki' and entry['title'] in ('Education','Bacteria') else set()
    targets={d for _,_,_,d,_,_ in all_edges}
    # Parse only declared DOI keys with complete delimiters; avoid suffix collisions.
    pattern=re.compile(r'(?<!\d)(?:'+'|'.join(re.escape(x) for x in sorted(targets,key=lambda s:(-len(s),s)))+r')(?=$|[\s\"\'<>;,:!?&#\[\]{}()]|\.(?=$|\s|[\"\'<>]))') if targets else None
    def locate(obj):
        if not pattern:return set()
        return {m.group() for leaf in pilot.walk(obj) for m in pattern.finditer(audit.decoded(leaf))}
    anywhere=locate({k:b.get(k) for k in ('abstract',)+pilot.CONTENT_FIELDS});ref_cache={}
    for h,num,note,doi,kind,bib in all_edges:
        c=edges[kind];c['html_work_paths']+=1
        if doi in anywhere:c['doi_anywhere']+=1
        if len(phtml[h])!=1 or len(psc[h])>1:state='ambiguous_paragraph'
        elif len(psc[h])==0:state='paragraph_not_exactly_aligned'
        else:
            c['unique_exact_paragraph']+=1
            loc,p=psc[h][0];cit=p.get('citations') or []
            if not isinstance(cit,list):state='citation_schema_unknown'
            elif not any(isinstance(z,dict) and z.get('identifier')==note for z in cit):state='marker_identifier_not_located'
            else:
                c['same_marker']+=1
                if len(refidx[note])==0:state='reference_not_located'
                elif len(refidx[note])>1:state='reference_ambiguous'
                else:
                    c['unique_reference']+=1
                    if note not in ref_cache:ref_cache[note]=locate(refidx[note][0])
                    state='specific_doi_at_reference' if doi in ref_cache[note] else ('specific_doi_elsewhere' if doi in anywhere else 'specific_doi_not_located')
        c[state]+=1
        if (note,doi) in known:sentinel.append({'paragraph_sha256':h,'note':note,'doi':doi,'kind':kind,'state':state})
        # One bounded representative per observed path/state/article. No source text.
        key=kind+':'+state
        if key not in examples:
            examples[key]={'paragraph_sha256':h,'note':note,'doi':doi,'bibliography_ids':bib[:4]}
    for k,c in edges.items():
        states=['ambiguous_paragraph','paragraph_not_exactly_aligned','citation_schema_unknown','marker_identifier_not_located','reference_not_located','reference_ambiguous','specific_doi_at_reference','specific_doi_elsewhere','specific_doi_not_located']
        assert sum(c[s] for s in states)==c['html_work_paths']
        assert c['specific_doi_at_reference']<=c['unique_reference']<=c['same_marker']<=c['unique_exact_paragraph']<=c['html_work_paths']
    id=ident(a)
    return {'status':'same_revision','identity':id,'prior_revision_equal':(id==entry['prior_identity']) if 'prior_identity' in entry else None,'revision_date':a['date_modified'],'counts':dict(counts),'edges':{k:dict(c) for k,c in edges.items()},'examples':examples,'known_probe':sentinel}
def task(entry,token,lim):
    row={k:v for k,v in entry.items() if k!='prior_identity'}
    try:
        a,am=get(entry,'articles',pilot.FIELDS+('article_body.html',),token,lim);row['article']=am
        if a is None:return row|{'status':'article_unavailable'}
        b,bm=get(entry,'structured-contents',pilot.FIELDS+pilot.CONTENT_FIELDS,token,lim);row['structured']=bm
        if b is None:return row|{'status':'structured_unavailable'}
        return row|compare(entry,a,b)
    except batch.Halted:return row|{'status':'halted'}
    except Exception:return row|{'status':'comparison_unavailable'}
def summarize(rows,lim,seconds,shard):
    g={}
    for r in rows:
        agg=g.setdefault(r['cohort'],{'status':Counter(),'counts':Counter(),'edges':defaultdict(Counter),'prior_exact':0,'path_articles':Counter(),'gap_articles':Counter()})
        agg['status'][r['status']]+=1
        if r['status']!='same_revision':continue
        agg['prior_exact']+=int(r.get('prior_revision_equal') is True)
        agg['counts'].update(r['counts'])
        for k,c in r['edges'].items():
            agg['edges'][k].update(c)
            agg['path_articles'][k]+=int(c['html_work_paths']>0)
            agg['gap_articles'][k]+=int(c.get('specific_doi_not_located',0)>0)
    return {'format':'ngbse-citation-cohort-v1','panel_sha256':PANEL_SHA,'shard':shard,'rows':len(rows),'requests':lim.count,'stop':lim.stop.is_set(),'seconds':round(seconds,3),'cohorts':g}
def main():
    raw=(HERE/'panel.json').read_bytes();assert hashlib.sha256(raw).hexdigest()==PANEL_SHA
    panel=json.loads(raw);assert len(panel)==2348 and len({(e['project'],e['title']) for e in panel})==2348
    selector=sys.argv[1]
    if selector=='sentinel':
        selected=[e for e in panel if e['project']=='enwiki' and e['title'] in ('Education','Bacteria')]
        assert len(selected)==2
    else:
        shard=int(selector);assert 0<=shard<6
        selected=panel[shard*SIZE:(shard+1)*SIZE]
    token=os.environ.pop('WME_ACCESS_TOKEN','');assert token
    batch.MAX_REQUESTS=2*len(selected);lim=batch.Limit(); rows=[];start=time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        futures=[pool.submit(task,e,token,lim) for e in selected]
        for f in concurrent.futures.as_completed(futures):
            r=f.result();rows.append(r);print('NGBSE_WME_COHORT_ROW '+json.dumps(r,separators=(',',':'),ensure_ascii=True),flush=True)
    s=summarize(rows,lim,time.monotonic()-start,selector);print('NGBSE_WME_COHORT_SUMMARY '+json.dumps(s,separators=(',',':')),flush=True)
    if lim.stop.is_set():return 3
    if selector=='sentinel':
        rs={r['title']:r for r in rows}
        if len(rs)!=2 or not all(r['status']=='same_revision' and r['prior_revision_equal'] for r in rows):return 4
        expected=[('Education','e3bf84001dd5f069e048d66bb19c56c61a848f078b56eb440d8aa8f872238bdb','cite_note-71','10.1002/sce.21213','indirect','specific_doi_not_located'),('Bacteria','440cf597303911c066c2abf83c2876f9ecd4cba940969b5a984d5278648a19a2','cite_note-83','10.1002/jcb.20519','direct','specific_doi_at_reference'),('Bacteria','608fac9881d4ca89e58afb46d9e2c4e5855ac24d53b341a398c8cd7795122457','cite_note-82','10.1529/biophysj.104.040956','direct','specific_doi_at_reference')]
        actual={(title,z['paragraph_sha256'],z['note'],z['doi'],z['kind'],z['state']) for title,r in rs.items() for z in r['known_probe']}
        if not set(expected)<=actual or any(z[0]=='Bacteria' and z[1]==expected[1][1] and z[3]=='10.1529/biophysj.104.040956' for z in actual):return 5
    return 0
if __name__=='__main__':raise SystemExit(main())
