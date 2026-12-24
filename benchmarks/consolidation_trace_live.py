"""Replay actual authorized Hono full/small captures through generic trace v2.

This offline calculator uses raw source bytes captured separately. The source
release relationship is documented only, not a measured publisher transfer.
The two extraction/selection transfers were performed locally; no model/agent
calls or actions. This known case is a compatibility check, not a discovery.
"""
import argparse,hashlib,json,re
from pathlib import Path
from ngbse import trace
from ngbse.ledger import Ledger,canonical

PIN='9c45d1366968be5095dedd09650e3ee7fc871787'
BLOBS={'source-testing.md':'f03c444b3ebe08b64d51c1076b0fd66a6c1f0361','source-migration.md':'b6b3eb6e24621e334ddeb2f24bf784544ffce773','source-generator.ts':'8a3642177e5754b49a41cea4c9031f5732a673ad','LICENSE':'bd174facca69a827a3a5410fa09361da5493e024'}
FIELDS=('minimum_node_version','testing_rule')
PHRASE='chained methods directly on the `Hono` instance'

def check(ok,msg):
    if not ok:raise ValueError(msg)

def project(raw):
    text=raw.decode('utf-8');start=text.index('# Migrating to v5\n');end=text.index('## Runtime adapters',start);section=text[start:end];check('On Node.js, version 22.12 or later is required.' in section,'version premise changed')
    if '# Testing Helper\n' in text:
        start=text.index('# Testing Helper\n');end=text.find('\n# ',start+3);testing=text[start:end if end!=-1 else None];check(PHRASE in testing,'testing helper condition changed');rule=PHRASE
    else:check('testClient' not in text,'testing scope premise changed');rule=None
    return {'minimum_node_version':'22.12','testing_rule':rule}

def captures(root):
    body={};metadata={}
    for key,status in [('robots',404),('full',200),('small',200)]:
        h=(root/(key+'.headers')).read_text();check(int(re.findall(r'(?m)^HTTP/[^ ]+ (\d+)',h)[-1])==status,'response status')
        if key!='robots':
            raw=(root/(key+'.body')).read_bytes();check(len(raw)==int(re.findall(r'(?im)^content-length:\s*(\d+)',h)[-1]),'response length');check(re.findall(r'(?im)^content-type:\s*(.+)',h)[-1].startswith('text/plain'),'response type');body[key]=raw;metadata[key]={'sha256':trace.digest(raw),'bytes':len(raw),'at':(root/(key+'.end')).read_text().strip()}
    for name,b in BLOBS.items():
        raw=(root/name).read_bytes();check(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==b,'Git source blob')
    check(PHRASE in (root/'source-testing.md').read_text() and "'concepts', 'helpers', 'middleware'" in (root/'source-generator.ts').read_text(),'source context')
    rows=[]
    def add(key,stage,source,facts,parents=()):
        m=metadata[source];rows.append({'schema':trace.SCHEMA,'trace_id':'hono-live-integration','event_id':key,'stage':stage,'status':'observed','coverage':'complete_projection','source_ref':'hono-'+source,'source_version':None,'source_capture_sha256':m['sha256'],'source_locator':'Migration to v5 / Testing Helper (exact scoped projection)','actor':'local-instrument','event_at':None,'captured_at':m['at'],'parents':list(parents),'facts':facts})
    def edge(parent,relation='transfer',status='observed'):
        return {'event_id':parent,'relation':relation,'status':status,'fields':list(FIELDS),'locator':'local extraction/selection receipt' if relation=='transfer' else 'declared comparison only'}
    f={key:project(raw) for key,raw in body.items()}
    for key in ('full','small'):
        add(key+'-capture','origin',key,f[key]);add(key+'-retrieval','retrieval',key,f[key],[edge(key+'-capture')]);add(key+'-selection','selection',key,f[key],[edge(key+'-retrieval')])
    # The receipt joins two independent retrieved inputs. Do not treat either
    # as canonical truth, infer an upstream transfer, or claim local processing loss.
    add('verify-comparison','verification','full',f['full'],[edge('full-selection','related','declared'),edge('small-selection','related','declared')])
    raw=[canonical(x).encode() for x in rows];return [(x,trace.digest(x)) for x in raw],metadata,f

def run(root,verify=False):
    rows,metadata,projection=captures(root);j=root/'trace.sqlite'
    if verify:r=trace.verify(rows,Ledger(j),trace_id='hono-live-integration',fields=FIELDS,mode='authorized')
    else:
        r=trace.ingest(rows,j,trace_id='hono-live-integration',fields=FIELDS,mode='authorized');(root/'trace-captures.jsonl').write_bytes(b'\n'.join(x[0] for x in rows)+b'\n')
    check((root/'trace-captures.jsonl').read_bytes()==b'\n'.join(x[0] for x in rows)+b'\n','projection capture bytes')
    return {'raw':metadata,'source_revision':PIN,'source_files':BLOBS,'migration_projection_equal':projection['full']['minimum_node_version']==projection['small']['minimum_node_version'],'testing_full_only':projection['full']['testing_rule'] is not None and projection['small']['testing_rule'] is None,'graph':r,'raw_body_retrievals':2,'model_calls':0,'claims':len(Ledger(j).read()['state']['claims']),'sample_admission':False,'scope':'Local instrument transfers and declared comparison; not publisher lineage or deployed source identity.'}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('--verify',action='store_true');a=p.parse_args();print(json.dumps(run(a.root,a.verify),indent=2))
