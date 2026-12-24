"""Recheck an immutable private pilot bundle against publisher revision and traces."""
from __future__ import annotations
import json, tempfile, zipfile
from pathlib import Path, PurePosixPath
from publisher_content_pilot import compare, read_pinned, sha, ensure
from publisher_trace import spec_for, CASES
from grounding import evaluate
from ngbse.ledger import Ledger,canonical

def verify(bundle,repo):
    with zipfile.ZipFile(bundle) as z, tempfile.TemporaryDirectory() as tmp:
        names=z.namelist();ensure(len(names)==len(set(names)),'duplicate ZIP name');ensure(all(not PurePosixPath(n).is_absolute() and '..' not in PurePosixPath(n).parts for n in names),'bad ZIP path')
        manifest=json.loads(z.read('manifest.json'));ensure(set(names)==set(manifest) | {'manifest.json'},'manifest coverage')
        for n,v in manifest.items():
            b=z.read(n);ensure(v=={'bytes':len(b),'sha256':sha(b)},'member changed: '+n)
        z.extractall(tmp);root=Path(tmp)
        plan=json.loads((root/'plan.json').read_bytes());capture=json.loads((root/'browser-projection.json').read_bytes());result=json.loads((root/'result.json').read_bytes());raw=read_pinned(repo,plan['pinned_commit']);ensure((root/'LICENSE').read_bytes()==raw['LICENSE'],'license mismatch')
        recomputed=compare(plan,capture,raw);ensure(recomputed=={k:v for k,v in result.items() if k!='ledger'},'field result mismatch')
        native=Ledger(root/'journal.sqlite').read();ensure(native['head']==result['ledger']['head'] and len(native['state']['observations'])==result['ledger']['observations'] and not native['state']['claims'],'native field ledger mismatch')
        expected=[]
        for rep in [capture['json'],capture['short'],capture['full']]:expected.extend(canonical(v) for v in rep['records'].values())
        from publisher_content_pilot import dst_fields,KEYS
        expected.extend(canonical(dst_fields(capture['html'][k])) for k in KEYS)
        ensure(sorted(expected)==sorted(o['value'] for o in native['state']['observations'].values()),'native field values mismatch')
        batch=json.loads((root/'trace/batch.json').read_bytes());ensure([(t['record'],t['representation']) for t in batch['trials']]==list(CASES),'trace order mismatch')
        events=responses=0
        for t in batch['trials']:
            k,a=t['record'],t['representation'];folder=root/'trace'/f'publisher-{k}-{a}';receipt=json.loads((folder/'receipt.json').read_bytes());ensure(receipt==t,'trial receipt mismatch');origin,excerpt,projection,payload=spec_for(capture,k,a)
            ensure(payload==(folder/'request.json').read_bytes() and sha(payload)==t['request_sha256'] and excerpt.encode()==(folder/'selected-source.txt').read_bytes() and sha(excerpt.encode())==t['excerpt_sha256'],'trace request/excerpt mismatch')
            for e in t['event_manifest']:
                event=(folder/f"{e['event_id']}.json").read_bytes();ensure(sha(event)==e['sha256'],'trace event hash mismatch')
                row=json.loads(event);ensure(row['stage']==e['stage'] and row['parent_event_id']==e['parent_event_id'],'event semantics mismatch')
                if row['stage']=='origin':ensure(row['facts']==origin,'origin projection mismatch')
                if row['stage'] in {'representation','retrieval_result','source_selection','handoff_sent','handoff_received','context'}:ensure(row['facts']==projection,'representation context mismatch')
            ensure(len(t['event_manifest'])==t['events'],'event count mismatch')
            ledger=Ledger(folder/'journal.sqlite').read();ensure(ledger['head']==t['ledger_head'] and not ledger['state']['claims'],'trace native head mismatch')
            if t['model_response_observed']:
                data=(folder/'response.json').read_bytes();ensure(sha(data)==t['response_sha256'],'response digest mismatch');msg=json.loads(data)['choices'][0]['message']
                try:parsed=json.loads(msg.get('content',''))
                except (ValueError,TypeError):parsed=None
                score=evaluate(origin,projection,parsed,status='refused' if msg.get('refusal') else 'observed',observed_source_ids=['source-1']);ensure(score==t['score'],'model score mismatch');responses+=1
            events+=t['events']
        ensure(events==batch['events'] and responses==batch['actual_responses'],'aggregate trace counts mismatch')
        return {'members_verified':len(manifest),'publisher_source_files_verified':len(raw),'field_projections_verified':len(expected),'native_journals_verified':1+len(batch['trials']),'actual_model_responses_verified':responses,'trace_events_verified':events,'sha256':sha(Path(bundle).read_bytes())}

if __name__=='__main__':
    import sys
    print(json.dumps(verify(Path(sys.argv[1]),Path(sys.argv[2])),indent=2))
