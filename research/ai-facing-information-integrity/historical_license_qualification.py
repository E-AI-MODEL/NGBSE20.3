"""One fixed prior panel and one historical domain-license lead inventory.
No network or origin queries. Nothing in this inventory confers current rights.
"""
import json, hashlib, re, sys, datetime
from pathlib import Path
from collections import Counter
from sampling import canonical_host
from ngbse.ledger import canonical

def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_text())
def ensure(x,m):
    if not x:raise ValueError(m)
def inspect(root,projection):
    p=load(root/'plan.json');rec=load(root/'receipts.json');rows=load(projection)
    ensure(len(rows)==500 and len({r['rank'] for r in rows})==500 and all(r['same_identity_oct_nov'] or r['domain_digest'] is None for r in rows),'frozen panel identity')
    expected={f.split('/')[-1]:(f,d) for f,d in p['files'].items()}
    ensure(len(rec)==len(expected) and {r['filename'] for r in rec}==set(expected),'complete pinned metadata receipts')
    for r in rec:
        f,d=expected[r['filename']]
        ensure(r['git_blob']==d and r['source']=='https://raw.githubusercontent.com/'+p['source']+'/'+p['revision']+'/'+f,'exact source authority')
        b=(root/r['filename']).read_bytes()
        ensure(len(b)==r['bytes'] and sha(b)==r['sha256'] and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==r['git_blob'],'pinned metadata mismatch')
        ensure(r['git_blob'] in p['files'].values() and r['status']==200,'pinned source identity')
        ensure(datetime.datetime.fromisoformat(r['started_utc'])>datetime.datetime.fromisoformat(p['registered_utc']),'preregistration')
    data=(root/'urls_to_keep.txt').read_text().splitlines();digests=set();rejected=0
    for v in data:
        if not re.fullmatch(r'[A-Za-z0-9.-]+',v):rejected+=1;continue
        try:h=canonical_host(v)
        except ValueError:rejected+=1;continue
        digests.add(sha(h.encode()))
    selected={r['domain_digest'] for r in rows if r['domain_digest']}
    ensure(len(selected)==498,'prior panel distinct population')
    matched=selected&digests
    cnt=Counter(r['observations']['nov']['llms_state'] for r in rows if r['domain_digest'] in matched and r['observations']['nov'])
    return {'historical_leads_rows':len(data),'exact_host_leads_distinct':len(digests),'non_host_or_invalid_excluded':rejected,'prior_panel_distinct':len(selected),'exact_host_overlap':len(matched),'prior_panel_no_exact_historical_license_lead':len(selected-matched),'matched_november_reported_state_counts':dict(cnt),'prior_projection_sha256':sha(canonical(rows).encode()),'pinned_receipts':rec,'new_field_domains':0,'rights_admitted':0,'limits':['Historical list from Common Pile CC Common Crawl workflow, not a current license determination. Exact host matching only, no parent/suffix inference. The list is content-volume selected through 2024, not representative of the 2026 panels or our frozen Tranco frame. No overlap is not evidence that a site is unlicensed. No site identities, raw lists, or body content in public output.']}
if __name__=='__main__':print(json.dumps(inspect(Path(sys.argv[1]),Path(sys.argv[2])),indent=2))
