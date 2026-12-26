"""Author-side reproduction: KEV snapshot diff + importer comparison.
Inputs: preserved cisagov/kev-data mirror snapshots. Success criteria in PROTOCOL.md."""
import urllib.request, urllib.error, json, hashlib, datetime, time
SNAPS=[('2026-12-08','21d084304b'),('2026-12-11','1f882a9b12'),('2026-12-15','f7557c4f3e'),('2026-12-17','abd6ec49e5'),('2026-12-18','b1ef00331a')]
def fetch(sha):
    url=f'https://raw.githubusercontent.com/cisagov/kev-data/{sha}/known_exploited_vulnerabilities.json'
    request=urllib.request.Request(url,headers={'User-Agent':'sil-reproduction'})
    for wait in (5,15,None):
        try:
            raw=urllib.request.urlopen(request,timeout=60).read()
            return raw,json.loads(raw)
        except urllib.error.HTTPError as problem:
            # Only a server that is busy is asked again. Any other answer, and a third refusal, stays a failure.
            if wait is None or problem.code not in (429,500,502,503,504): raise
            print(f'{sha}: HTTP {problem.code}, asked again after {wait} s',flush=True);time.sleep(wait)
prev=None;prev_label=None
for label,sha in SNAPS:
    raw,d=fetch(sha);rec={v['cveID']:v for v in d['vulnerabilities']}
    print(label,'catalog',d['catalogVersion'],'count',d['count'],'sha256',hashlib.sha256(raw).hexdigest())
    if len(rec) != len(d['vulnerabilities']) or len(rec) != d['count']:
        raise ValueError('Duplicate IDs or inconsistent catalog count')
    if prev is not None:
        new=sorted(set(rec)-set(prev));gone=sorted(set(prev)-set(rec))
        changed=[(k,[f for f in sorted(set(rec[k]) | set(prev[k])) if f not in rec[k] or f not in prev[k] or rec[k][f]!=prev[k][f]]) for k in sorted(set(rec)&set(prev)) if rec[k]!=prev[k]]
        count_triggered = d['count']!=prev_count
        print(f'  {prev_label}->{label}: new={len(new)} removed={gone} revised={changed}')
        print(f'  count-triggered importer imports: {count_triggered}; new-ID-only misses revisions: {len(changed)}, removals: {len(gone)}')
    prev,prev_label,prev_count=rec,label,d['count']
print('retrieved',datetime.datetime.now(datetime.timezone.utc).isoformat())
