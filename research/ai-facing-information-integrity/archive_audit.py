"""Offline aggregate-only audit of a frozen NGBSE llmsweb research ZIP.
Never extract or execute archival content. Native replay is optional and imports
only explicitly provided, pinned NGBSE repository code. No network calls.
"""
from __future__ import annotations
import argparse
from collections import Counter
from contextlib import closing
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import sqlite3
import subprocess
import sys
import tarfile
import zipfile

ROOT = 'download/'
LIMIT = 128 * 1024 * 1024
SUM_LIMIT = 1024 * 1024 * 1024
EXPECTED_SHA = 'cbd483da49edcc989518aabcfbb2f33828e82ff01eb64792a9a8db206da39d3b'
STATUSES = {'observed','blocked','unreachable','error','rate_limited','no_result','redirected','partial','http_error','server_error','not_configured'}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def safe_name(name):
    p = PurePosixPath(name)
    if not name or p.is_absolute() or '..' in p.parts or '\\' in name:
        raise ValueError('Unsafe archive member name')
    return str(p)


def status_name(status):
    return status if isinstance(status,str) and status in STATUSES else 'missing' if status is None else 'other'


def zip_data(z, member):
    i = z.getinfo(ROOT + member)
    if i.file_size > LIMIT:
        raise ValueError('Archive member too large')
    return z.read(i)


def load(z, member):
    return json.loads(zip_data(z,member))


def links_summary(pairs):
    return {'rows': len(pairs), 'unique_host_url_pairs': len({(h,r['url']) for h,r in pairs}),
            'http_counts': dict(sorted(Counter(str(r['http']) if type(r.get('http')) is int and 100 <= r['http']<=599 else 'missing_or_other' for _,r in pairs).items()))}


def capture_hashes(payload, manifest):
    seen = {}
    size_total = 0
    with tarfile.open(fileobj=io.BytesIO(payload), mode='r:gz') as t:
        for member in t:
            name = safe_name(member.name)
            if member.isdir():
                continue
            if not member.isfile() or name in seen or member.size > LIMIT:
                raise ValueError('Invalid capture archive member')
            size_total += member.size
            if size_total > SUM_LIMIT:
                raise ValueError('Capture expansion exceeds bound')
            with closing(t.extractfile(member)) as f:
                raw = f.read(member.size+1)
            if len(raw) != member.size:
                raise ValueError('Invalid capture member size')
            seen[name] = (digest(raw), len(raw))
    overlap = seen.keys() & manifest.keys()
    valid = sum(seen[k]==(manifest[k]['sha256'],manifest[k]['size']) for k in overlap)
    return seen, {'manifest_paths':len(manifest), 'manifest_distinct_hashes':len({v['sha256'] for v in manifest.values()}),
                  'bundled_paths':len(seen), 'bundled_distinct_hashes':len({v[0] for v in seen.values()}),
                  'matching_paths':valid, 'mismatching_paths':len(overlap)-valid,
                  'missing_manifest_paths':len(manifest.keys()-seen.keys()), 'unlisted_paths':len(seen.keys()-manifest.keys())}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',',':'), ensure_ascii=False,allow_nan=False)


def chain_errors(rows):
    previous='0'*64; used=set(); errors=0
    for n,r in enumerate(rows,1):
        payload=json.loads(r['payload'])
        event={'seq':r['seq'], 'id':r['event_id'],'kind':r['kind'],'recorded_at':r['recorded_at'],'payload':payload,'prev_hash':r['prev_hash']}
        expect=digest(('NGBSE-ledger-v1:'+canonical(event)).encode())
        if r['seq']!=n or r['prev_hash']!=previous or r['event_id'] in used or r['digest']!=expect or r['payload']!=canonical(payload):
            errors+=1
        previous=r['digest']; used.add(r['event_id'])
    return errors


def native_loader(repo, ref):
    if repo is None:
        return None, {'status':'not_requested'}
    commit=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip()
    if commit!=ref:
        raise ValueError('Native checkout does not match supplied pin')
    if subprocess.run(['git','-C',str(repo),'diff','--quiet','HEAD','--','ngbse']).returncode!=0:
        raise ValueError('Native implementation differs from supplied pin')
    sys.path.insert(0,str(Path(repo).resolve()))
    from ngbse.ledger import Ledger
    return Ledger, {'status':'attempted','commit':commit}


def verify_journals(z, native):
    count=good=errors=total_rows=chain_pass=native_pass=native_fail=native_rows=adjacent_breaks=0
    export=load(z,'evidence/ledger_export.json')['events']; export_equal=0; main_count=0
    for n in z.namelist():
        if not n.startswith(ROOT+'evidence/') or not n.endswith('.sqlite'): continue
        count+=1
        try:
            with closing(sqlite3.connect(':memory:')) as conn:
                conn.deserialize(zip_data(z,n[len(ROOT):]));conn.row_factory=sqlite3.Row
                conn.execute('PRAGMA query_only=ON')
                good += [tuple(r) for r in conn.execute('PRAGMA integrity_check')] == [('ok',)]
                rows=[dict(r) for r in conn.execute('SELECT seq,event_id,kind,recorded_at,payload,prev_hash,digest FROM events ORDER BY seq')]
                total_rows+=len(rows)
                adjacent_breaks+=sum(rows[i]['prev_hash']!=rows[i-1]['digest'] for i in range(1,len(rows)))
                chain_pass+=chain_errors(rows)==0
                if n==ROOT+'evidence/journal.sqlite':
                    main_count=len(rows);export_equal=sum(a==b for a,b in zip(rows,export))
                if native is not None:
                    try:
                        # Identical typed replay used by Ledger.read, but in memory.
                        if conn.execute('PRAGMA user_version').fetchone()[0]!=1:
                            raise ValueError('Journal schema mismatch')
                        result=native(Path('unused-in-memory'))._load(conn)
                        native_pass+=1; native_rows+=result['head']['count']
                    except Exception:
                        native_fail+=1
        except (sqlite3.Error,ValueError,TypeError,KeyError):
            errors+=1
    return {'database_files':count,'sqlite_integrity_ok':good,'read_errors':errors,'rows_across_all_databases_including_overlaps':total_rows,
            'cryptographic_chain_pass':chain_pass,'adjacency_breaks':adjacent_breaks,'main_journal_rows':main_count,'export_rows':len(export),
            'export_exact_matching_rows':export_equal,'export_exact':main_count==len(export)==export_equal,
            'native_typed_replay_pass':native_pass,'native_typed_replay_fail':native_fail,'native_typed_replayed_rows':native_rows}


def audit(path, native_repo=None, native_ref=None):
    raw=Path(path).read_bytes()
    if len(raw)>SUM_LIMIT: raise ValueError('Archive exceeds input bound')
    native, native_status=native_loader(native_repo,native_ref)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names=[safe_name(x.filename) for x in z.infolist()]
        if len(set(names))!=len(names) or any(x.file_size>LIMIT for x in z.infolist()) or sum(x.file_size for x in z.infolist())>SUM_LIMIT:
            raise ValueError('Invalid or overlarge ZIP')
        if z.testzip() is not None: raise ValueError('Invalid ZIP CRC')
        sources=load(z,'sources.json')['sources']; manifest=load(z,'evidence/captures-manifest.json')['files'];
        seen,captures=capture_hashes(zip_data(z,'evidence/captures-core.tar.gz'),manifest)
        status=Counter(status_name(x['llms_txt'].get('status')) for x in sources)
        llms_present=full_present=0; full_observed=0; full_with_llms=0
        for x in sources:
            for k,filename in [('llms_txt','llms.txt'),('llms_full_txt','llms-full.txt')]:
                v=x[k]
                if v.get('status')!='observed':continue
                if k=='llms_full_txt':
                    full_observed+=1
                    full_with_llms+=x['llms_txt'].get('status')=='observed'
                file=seen.get(x['domain']+'/'+filename)
                if file is not None and file[0]==v.get('sha256'):
                    if k=='llms_txt':llms_present+=1
                    else:full_present+=1
        sweeps=[]; sweep_pairs=[]
        for n in z.namelist():
            if n.startswith(ROOT+'evidence/run-logs/sweep') and n.endswith('.json'):
                d=load(z,n[len(ROOT):]); sweeps.extend(d.keys()); sweep_pairs.extend((h,r) for h,row in d.items() for r in row.get('link_checks',[]))
        runs=load(z,'experiments.json')['runs']; validation=load(z,'validation.json')['checks']; m=load(z,'manifest.json')
        conds=Counter((x['cond'],x['config']) if x['cond'] in {'C0-absent','C1-correct','C2-omission','C3-divergent','C4-instruction'} and x['config'] in {'A-naive','B-llms-aware'} else ('other','other') for x in runs if x['stage']=='main')
        journals=verify_journals(z,native)
        if native is not None:
            native_status['status']='passed' if journals['native_typed_replay_pass']==journals['database_files'] else 'failed_or_incomplete'
        return {'archive':{'sha256':digest(raw),'expected_sha_match':digest(raw)==EXPECTED_SHA,'bytes':len(raw),'entries':len(names),'crc_ok':True},
                'sources':{'rows':len(sources),'distinct_hostname_strings':len({x['domain'] for x in sources}),'llms_status_counts':dict(sorted(status.items())),
                           'llms_txt_hash_matching_captures':llms_present,'llms_full_observed':full_observed,'llms_full_observed_among_llms_txt_observed':full_with_llms,'llms_full_hash_matching_captures':full_present},
                'summary_links':links_summary([(x['domain'],r) for x in sources for r in x['link_checks']]),
                'sweep_logs':{'hostname_rows':len(sweeps),'unique_hostname_strings':len(set(sweeps)),**links_summary(sweep_pairs)},'captures':captures,
                'experiments':{'records':len(runs),'main':sum(x['stage']=='main' for x in runs),'recovery':sum(x['stage']=='recovery' for x in runs),
                               'main_observed_conditions':{'/'.join(k):v for k,v in sorted(conds.items())},'llms_fetched_true_records':sum(x.get('llms_fetched') is True for x in runs),
                               'manifest_reported_experiment_runs':m['budget_used']['experiment_runs'],
                               'complete_results_file_present':any(PurePosixPath(n).name=='results.json' for n in names)},
                'validation':{'historical_check_records':len(validation),'historical_pass_labels':sum(x['result']=='pass' for x in validation),'historical_fail_labels':sum(x['result']=='FAIL' for x in validation)},
                'journals':journals,'native_replay':native_status,
                'limits':{'hostname_counts_not_registrable_domains':True,'no_live_provenance_claim':True,'missing_original_bytes_not_recovered':True,'historical_experiment_records_not_completed_trials':True}}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--native-repo',type=Path);p.add_argument('--native-ref')
    args=p.parse_args()
    if bool(args.native_repo)!=bool(args.native_ref): p.error('--native-repo and --native-ref must be supplied together')
    try:
        result=audit(args.archive,args.native_repo,args.native_ref)
        print(json.dumps(result,sort_keys=True,indent=2))
    except Exception:
        # Do not print untrusted exception details (possible sensitive payloads).
        print('Audit failed; inspect privately.',file=sys.stderr);sys.exit(1)
