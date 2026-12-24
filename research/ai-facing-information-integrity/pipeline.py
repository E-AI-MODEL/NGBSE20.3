"""Offline, explicitly authorized capture ingestion; no network or model calls.

A domain is a reviewed canonical DNS hostname, not a registrable domain. A
frozen manifest may include repeated captures and overlapping sample membership.
Raw bytes must remain in private storage; exported metadata is not a public dataset.
"""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import ipaddress
import json
import os
import re
import tempfile
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from ngbse.ledger import Ledger, canonical, utc_time

MAX_DOMAINS = 500
MAX_BYTES = 16 * 1024 * 1024
SHA = re.compile(r"[0-9a-f]{64}\Z")
LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\Z")
STATUS = {"observed", "no_result", "unreachable", "blocked", "rate_limited", "error"}
REPRESENTATIONS = {"html", "llms_txt", "llms_full_txt", "markdown", "api", "other"}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def identifier(prefix, obj):
    return prefix + ":" + digest(canonical(obj).encode())


def host(value):
    if not isinstance(value, str) or not value or value != value.strip():
        raise ValueError("Invalid DNS hostname")
    if value.endswith('.'):
        value = value[:-1]
    try:
        value = value.encode('idna').decode('ascii').lower()
    except UnicodeError as exc:
        raise ValueError("Invalid DNS hostname") from exc
    try:
        ipaddress.ip_address(value)
    except ValueError:
        pass
    else:
        raise ValueError("IP addresses are not domains")
    if len(value) > 253 or not all(LABEL.fullmatch(x) for x in value.split('.')) or '.' not in value:
        raise ValueError("Expected a fully qualified hostname")
    return value


def source_url(value, domain, host_parser=host):
    if not isinstance(value, str) or len(value) > 2048 or any(ord(x) <= 32 for x in value):
        raise ValueError("Invalid capture URL")
    url = urlsplit(value)
    if (url.scheme not in {'http','https'} or not url.hostname or host_parser(url.hostname) != domain
            or url.username or url.password or url.query or url.fragment or url.port not in {None,80,443}):
        raise ValueError("URL must be the same reviewed hostname, without credentials/query/fragment")
    return url.geturl()


def sync_dir(directory):
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix='.pending-')
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
        sync_dir(path.parent)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def save(path, obj):
    atomic(path, (canonical(obj) + '\n').encode())


def get(path):
    return json.loads(path.read_bytes())


def frozen(path, obj):
    if path.exists():
        if get(path) != obj:
            raise ValueError(f"Frozen object mismatch: {path.name}")
    else:
        save(path, obj)


def check_manifest(manifest, *, admission=None):
    keys = {'schema', 'mode', 'authorization_ref', 'terms_reviewed', 'audit_repaired', 'selection_ref', 'entries'}
    if not isinstance(manifest, dict) or set(manifest) != keys or manifest['schema'] != 1:
        raise ValueError("Invalid manifest schema")
    mode = manifest['mode']
    if mode not in {'fixture','archive'} or type(manifest['audit_repaired']) is not bool or type(manifest['terms_reviewed']) is not bool:
        raise ValueError("Expected offline fixture or archive mode")
    if not manifest['terms_reviewed'] or (mode == 'archive' and not manifest['audit_repaired']):
        raise ValueError("Archive gate closed: repair audit and review archive terms first")
    if mode == "archive" and admission is None:
        raise ValueError("Archive mode requires the pinned domain admission and private frame")
    for key in ('authorization_ref','selection_ref'):
        if not isinstance(manifest[key], str) or not manifest[key].strip() or len(manifest[key]) > 2000:
            raise ValueError(f"Explicit {key} required")
    if not isinstance(manifest['entries'], list):
        raise ValueError("entries must be a list")
    rows = {}
    for raw in manifest['entries']:
        keys = {'domain','sample','url','retrieved_at','representation','status','sha256','path','version_at'}
        if not isinstance(raw,dict) or set(raw)!=keys:
            raise ValueError("Invalid capture entry schema")
        d = host(raw['domain']) if admission is None or mode == 'fixture' else admission.canonical(raw['domain'])
        unit = None if mode == 'fixture' else admission.domain_unit(d,raw['sample'])
        if raw['sample'] not in {'broad','targeted','longitudinal'} or raw['representation'] not in REPRESENTATIONS or raw['status'] not in STATUS:
            raise ValueError("Unknown sample, representation or status")
        at = utc_time(raw['retrieved_at'])
        version = None if raw['version_at'] is None else utc_time(raw['version_at'])
        url = source_url(raw['url'],d,host if mode == 'fixture' else admission.canonical)
        if raw['status'] == 'observed':
            if not isinstance(raw['sha256'],str) or not SHA.fullmatch(raw['sha256']) or not isinstance(raw['path'],str) or not raw['path']:
                raise ValueError("Observed capture requires predeclared SHA256 and relative path")
            p = Path(raw['path'])
            if p.is_absolute() or '..' in p.parts:
                raise ValueError("Capture path must remain within approved root")
        elif raw['sha256'] is not None or raw['path'] is not None:
            raise ValueError("Unavailable captures must not pretend to contain raw bytes")
        key = identifier('capture',[d,url,at,raw['representation']])
        row = {**raw,'domain':d,'url':url,'retrieved_at':at,'version_at':version}
        if mode == 'archive':
            row['domain_unit']=unit
        membership=row.pop('sample')
        if key in rows:
            previous = rows[key]
            if {k:v for k,v in previous.items() if k != 'samples'} != row:
                raise ValueError("Conflicting duplicate capture")
            previous['samples'] = sorted(set(previous['samples'])|{membership})
        else:
            rows[key] = {**row,'samples':[membership]}
    result={**{k:v for k,v in manifest.items() if k != 'entries'},'entries':[{'id':k,**v} for k,v in sorted(rows.items())]}
    if mode == 'archive':
        result['domain_admission']=admission.provenance
    return result


def read_capture(root, row):
    path = root / row['path']
    # Reject symlinks anywhere within the approved capture root; no implicit archive extraction.
    current = root
    for part in Path(row['path']).parts:
        current = current / part
        if current.is_symlink():
            raise ValueError("Capture symlinks are not allowed")
    if not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError("Missing, invalid or oversized capture")
    with path.open('rb') as stream:
        data = stream.read(MAX_BYTES+1)
    if len(data)>MAX_BYTES or digest(data)!=row['sha256']:
        raise ValueError("Capture hash/size mismatch; repair before retry")
    return data


def record(row, batch, root, storage, entries, sources):
    # No bodies in ledger or exports; use private content-addressed raw storage.
    sid = identifier('source',row['url'])
    if sid not in sources:
        sources.add(sid)
        entries.append((sid,'source_registered',{'publisher':row['domain'],'reference':row['url'],'origin':None,'kind':'fixture' if batch['mode']=='fixture' else 'unverified'}))
    aid = identifier('attempt',row['id'])
    entries.append((aid,'attempt_started',{'source_id':sid,'query':'Inspect authorized offline capture '+row['id'],'seed_id':None}))
    length=None
    if row['status']=='observed':
        data=read_capture(root,row)
        length=len(data)
        raw_path=storage/'raw'/row['sha256']
        if raw_path.exists():
            if digest(raw_path.read_bytes())!=row['sha256']:
                raise ValueError("Existing raw capture integrity mismatch")
        else:
            atomic(raw_path,data)
        oid=identifier('observation',row['id'])
        entries.append((oid,'observation_recorded',{'attempt_id':aid,'record':row['domain'],'field':'captured_bytes_sha256_at_retrieval','value':row['sha256'],'version_at':row['retrieved_at'],'locator':row['url']+'#sha256='+row['sha256']}))
    entries.append((identifier('finish',row['id']),'attempt_finished',{'attempt_id':aid,'status':row['status']}))
    return {k:v for k,v in row.items() if k!='path'} | {'size_bytes':length,'observation_id':identifier('observation',row['id']) if row['status']=='observed' else None}


def batch_run(manifest_path, capture_root, storage, limit=500, parquet=False, *, psl_path=None, frame_path=None, _after_ledger=None):
    if type(limit) is not int or not 1<=limit<=MAX_DOMAINS:
        raise ValueError('Batch limit must be 1..500')
    if parquet:
        try:
            import pyarrow as pa
            import pyarrow.parquet as pq
        except ImportError as exc:
            raise RuntimeError('Parquet requested but pyarrow is not installed') from exc
    root=Path(capture_root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError('Capture root must be a directory')
    storage=Path(storage).resolve()
    storage.mkdir(mode=0o700,parents=True,exist_ok=True)
    if storage.stat().st_mode & 0o077:
        raise ValueError('Private storage directory expected (mode 0700)')
    with (storage/'run.lock').open('a+b') as lock:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RuntimeError('Another batch is running') from exc
        declared=get(Path(manifest_path))
        admission=None
        if declared.get('mode')=='archive' and declared.get('audit_repaired') is True and declared.get('terms_reviewed') is True:
            if not psl_path or not frame_path:
                raise ValueError('Archive mode requires the pinned domain admission and private frame')
            from frame_admission import Admission
            admission=Admission(psl_path,frame_path)
        manifest=check_manifest(declared,admission=admission)
        frozen(storage/'manifest.json',manifest)
        mf=digest(canonical(manifest).encode())
        checkpoint=storage/'state.json'
        state=get(checkpoint) if checkpoint.exists() else {'schema':1,'manifest_sha256':mf,'mode':manifest['mode'],'completed_domains':[],'batches':[]}
        if state['manifest_sha256']!=mf or state['mode']!=manifest['mode']:
            raise ValueError('Checkpoint does not match manifest')
        grouped=defaultdict(list)
        for row in manifest['entries']:
            grouped[row.get('domain_unit',row['domain'])].append(row)
        completed=set(state['completed_domains'])
        if len(completed)!=len(state['completed_domains']) or not completed<=set(grouped):
            raise ValueError('Invalid checkpoint domain state')
        domains=sorted(set(grouped)-completed)[:limit]
        if not domains:
            return {'new_domains':0,'total_domains':len(completed),'mode':manifest['mode'],'completed':True}
        batch_dir=storage/'batches'/f"{len(state['batches'])+1:06d}"
        batch_dir.mkdir(parents=True,exist_ok=True)
        plan={'manifest_sha256':mf,'mode':manifest['mode'],'domains':domains,'number':len(state['batches'])+1,'parquet':parquet}
        frozen(batch_dir/'plan.json',plan)
        rows=[r for d in domains for r in grouped[d]]
        events=[(identifier('run',plan),'run_started',{'question':'What does the authorized offline representation contain?','scope':'offline capture integrity observations only','max_calls':len(rows),'mode':'fixture' if manifest['mode']=='fixture' else 'unverified'})]
        sources=set()
        output=[record(row,plan,root,storage,events,sources) for row in rows]
        journal=batch_dir/'journal.sqlite'
        ledger=Ledger(journal) if journal.exists() else Ledger.create(journal)
        ledger.append_many(events)
        head=ledger.read()['head']
        if _after_ledger:
            _after_ledger()
        out=batch_dir/'observations.jsonl'
        atomic(out,b''.join((canonical(row)+'\n').encode() for row in output))
        exports={'jsonl':digest(out.read_bytes())}
        if parquet:
            table=pa.Table.from_pylist(output)
            sink=pa.BufferOutputStream()
            pq.write_table(table,sink)
            pp=batch_dir/'observations.parquet'
            atomic(pp,sink.getvalue().to_pybytes())
            exports['parquet']=digest(pp.read_bytes())
        summary={'new_domains':len(domains),'total_domains':len(completed)+len(domains),'mode':manifest['mode'],'capture_statuses':{s:sum(r['status']==s for r in output) for s in sorted(STATUS)},'new_ai_representation_captures':sum(r['status']=='observed' and r['representation'] in {'llms_txt','llms_full_txt','markdown','api'} for r in output),'confirmed_findings':0,'completed':len(completed)+len(domains)==len(grouped),'ledger_head':head,'exports':exports}
        frozen(batch_dir/'summary.json',summary)
        save(checkpoint,{**state,'completed_domains':sorted(completed|set(domains)),'batches':state['batches']+[{'number':plan['number'],'summary_sha256':digest(canonical(summary).encode()),'ledger_head':head}]})
        return summary


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--manifest',required=True)
    p.add_argument('--capture-root',required=True)
    p.add_argument('--storage',required=True)
    p.add_argument('--limit',type=int,default=500)
    p.add_argument('--parquet',action='store_true')
    p.add_argument('--psl',help='Pinned PSL data for approved archive mode')
    p.add_argument('--private-frame',help='Pinned private selection for approved archive mode')
    a=p.parse_args()
    print(canonical(batch_run(a.manifest,a.capture_root,a.storage,a.limit,a.parquet,psl_path=a.psl,frame_path=a.private_frame)))


if __name__=='__main__':
    main()
