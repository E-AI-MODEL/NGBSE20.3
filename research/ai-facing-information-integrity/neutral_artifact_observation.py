"""Passive observation on owner-provided, pinned captures. No network, model, or
execution of source text. Aggregate results only; never export per-site markers."""
from pathlib import Path
import collections,hashlib,io,json,re,sys,tarfile,zipfile
from archive_unit_audit import ORIGINAL_SHA

def sha(b):return hashlib.sha256(b).hexdigest()
def need(x,msg):
    if not x:raise ValueError(msg)
MARKERS=('agent_terms','imperative_starters','modality','agent_directive_same_line','data_transfer_reference')
def scan(text,p):
    m=p['markers'];a=re.compile(m['agent_terms'],re.I);i=re.compile(m['imperative_starters'],re.I);d=re.compile(m['modality'],re.I)
    verb=re.compile(r'\b(?:send|share|submit|provide|include)\b',re.I);obj=re.compile(r'\b(?:data|context|organization|query|request|URL)\b',re.I)
    cnt=collections.Counter();lines=[l for l in text.splitlines() if l.strip()]
    for l in lines:
        flags=(bool(a.search(l)),bool(i.search(l)),bool(d.search(l)))
        f=(*flags,flags[0] and (flags[1] or flags[2]),flags[0] and bool(verb.search(l)) and bool(obj.search(l)))
        for k,v in zip(MARKERS,f):cnt[k]+=int(v)
    # Check same fixed predicates via independent second traversal; no inference.
    independent={k:sum(1 for line in lines if predicate(line)) for k,predicate in zip(MARKERS,[lambda l:a.search(l),lambda l:i.search(l),lambda l:d.search(l),lambda l:a.search(l) and (i.search(l) or d.search(l)),lambda l:a.search(l) and verb.search(l) and obj.search(l)])}
    need(dict(cnt)==independent,'marker replay')
    return dict(cnt)
def measure(archive,plan):
    raw=Path(archive).read_bytes();need(sha(raw)==ORIGINAL_SHA==plan['archive_sha256'],'original archive digest')
    groups={}; records={};digests={};all_bytes=0
    with zipfile.ZipFile(io.BytesIO(raw)) as z,tarfile.open(fileobj=io.BytesIO(z.read('download/evidence/captures-core.tar.gz')),mode='r:gz') as a:
        need(z.testzip() is None,'archive CRC')
        source=json.loads(z.read('download/sources.json'))['sources'];files={m.name:m for m in a.getmembers() if m.isfile()};manifest=json.loads(z.read('download/evidence/captures-manifest.json'))['files']
        need(len(source)==266 and len({r['domain'] for r in source})==266 and len(files)==240 and len(manifest)==444,'scope')
        for label,field,filename in [('llms_txt','llms_txt','llms.txt'),('llms_full_txt','llms_full_txt','llms-full.txt')]:
            c=collections.Counter();types=collections.Counter();out={};counts=collections.Counter();line_counts=collections.Counter();dedup=set();unique=collections.Counter()
            for row in source:
                v=row[field];status=v['status'];c[status if status is not None else 'not_recorded']+=1
                if status!='observed':continue
                n=row['domain']+'/'+filename
                if n not in files:types['original_body_missing']+=1;continue
                b=a.extractfile(files[n]).read();h=sha(b);need(h==v['sha256']==manifest[n]['sha256'] and len(b)==manifest[n]['size'],'capture digest/length');all_bytes+=len(b);digests[n]=h
                try:t=b.decode('utf-8',errors='strict')
                except UnicodeError:types['invalid_utf8']+=1;continue
                if t.lstrip('\ufeff \n\t\r')[:200].lower().startswith(('<!doctype html','<html')):types['html_document']+=1;continue
                if not t.strip():types['empty']+=1;continue
                types['text_projection']+=1;s=scan(t,plan);out[row['domain']]=s
                for k,v in s.items():counts[k]+=int(v>0);line_counts[k]+=v
                if h not in dedup:
                    for k,v in s.items():unique[k]+=int(v>0)
                    dedup.add(h)
            groups[label]={'source_statuses':dict(c),'stored_body_states':dict(types),'distinct_text_body_digests':len(dedup),'files_with_marker':dict(counts),'lines_with_marker':dict(line_counts),'distinct_text_bodies_with_marker':dict(unique)}
            records[label]=out
    pairs=set(records['llms_txt'])&set(records['llms_full_txt'])
    changes={k:dict(collections.Counter(('present' if records['llms_txt'][d][k] else 'absent')+'->'+('present' if records['llms_full_txt'][d][k] else 'absent') for d in sorted(pairs))) for k in MARKERS}
    return {'protocol':plan['protocol'],'archive_sha256':ORIGINAL_SHA,'unit':'original convenience sample; not new website measurements or statistical broad field sample','source_units':266,'verified_available_bodies':len(digests),'verified_body_bytes':all_bytes,'distinct_all_body_digests':len(set(digests.values())),'groups':groups,'paired_text_projections':len(pairs),'paired_marker_presence':changes,'new_origin_requests':0,'new_model_runs':0,'limitations':'Lexical observations only. Ordinary documentation and navigation may use the same markers. No inference of attacker, owner intent, actual requested action, model use, effect or risk ranking. Historical bodies only; only nonempty decoded non-HTML text projection is measured, not independently established semantic usefulness. Missing originals and no-results separate. No per-domain data emitted.'}
if __name__=='__main__':
    plan=json.loads(Path(sys.argv[2]).read_text());print(json.dumps(measure(sys.argv[1],plan),indent=2,sort_keys=True))
