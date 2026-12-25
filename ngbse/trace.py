"""Versioned capture projections over the existing Evidence Ledger.

No collector, agent runtime, external requests or claim promotion. A capture
attests to recorded telemetry, not source authenticity or hidden reasoning.
The caller retains original authorized bytes; the journal keeps hashes and
locators, not raw payload values. Version 1 controlled trace journals remain
unchanged. This opt-in contract supports a directed, acyclic event graph: a
feedback event is a new occurrence, not an edge backwards to an old occurrence.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from .ledger import Ledger, canonical, utc_time
from .document_contract import valid_digest

SCHEMA = 'ngbse-trace/v2'
STAGES = frozenset('origin representation discovery selection retrieval context handoff output action verification memory tool error'.split())
STATUS_COVERAGE = {
    'observed': {'complete_projection', 'partial'},
    'not_recorded': {'complete_projection'}, 'not_observable': {'none'},
    'not_investigated': {'none'}, 'unavailable': {'none'}, 'refused': {'none'},
    'unknown': {'unknown'},
}
RELATIONS = {'transfer', 'derivation', 'related', 'retry', 'feedback'}
EDGE_STATES = {'observed', 'declared', 'unknown'}
ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,79}\Z')
ROW_FIELDS = {'schema', 'trace_id', 'event_id', 'stage', 'status', 'coverage',
              'source_ref', 'source_version', 'source_capture_sha256', 'source_locator', 'actor', 'event_at', 'captured_at',
              'parents', 'facts'}
MAX_EVENTS = 500
MAX_FIELDS = 32
MAX_EDGES = 1000
MAX_EDGE_FIELDS = 4096
MAX_BYTES = 100_000


def require(ok, message):
    if not ok:
        raise ValueError(message)


def ident(x):
    require(isinstance(x, str) and ID.fullmatch(x), 'Invalid controlled identifier')
    return x


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _pairs(items):
    out = {}
    for key, value in items:
        require(key not in out, 'Duplicate JSON key')
        out[key] = value
    return out


def _safe_label(x):
    # Opaque caller-supplied identifiers; no URL fetch, no payload or credentials.
    if x is not None:
        ident(x)
    return x


def validate(captures, *, trace_id, fields):
    ident(trace_id)
    fields = tuple(fields)
    require(0 < len(fields) <= MAX_FIELDS and len(set(fields)) == len(fields), 'Declare distinct comparable field IDs')
    scope = set(map(ident, fields))
    rows = {}
    edge_count = field_count = 0
    for raw, sha in captures:
        require(len(rows) < MAX_EVENTS and isinstance(raw, bytes) and len(raw) <= MAX_BYTES
                and valid_digest(sha) and digest(raw) == sha, 'Invalid capture bytes or digest')
        row = json.loads(raw.decode('utf-8'), object_pairs_hook=_pairs)
        require(isinstance(row, dict) and set(row) == ROW_FIELDS and row['schema'] == SCHEMA and row['trace_id'] == trace_id, 'Unexpected trace contract')
        eid = ident(row['event_id'])
        require(eid not in rows and row['stage'] in STAGES, 'Invalid event or stage')
        require(row['status'] in STATUS_COVERAGE and row['coverage'] in STATUS_COVERAGE[row['status']], 'Invalid status/coverage pair')
        for k in ('source_ref', 'source_version', 'actor'):
            _safe_label(row[k])
        require(row['source_capture_sha256'] is None or valid_digest(row['source_capture_sha256']), 'Invalid source-body capture digest')
        require(row['source_locator'] is None or (isinstance(row['source_locator'],str) and 0 < len(row['source_locator']) <= 500 and not any(ord(c)<32 for c in row['source_locator'])), 'Invalid source locator')
        # Event time may be unreported. We do not order different actors by clocks.
        utc_time(row['captured_at'])
        if row['event_at'] is not None:
            utc_time(row['event_at'])
        require(isinstance(row['parents'], list) and len(row['parents']) <= MAX_EVENTS, 'Invalid parent list')
        parent_ids = set()
        for edge in row['parents']:
            require(isinstance(edge, dict) and set(edge) == {'event_id','relation','status','fields','locator'}, 'Invalid edge')
            parent = ident(edge['event_id'])
            require(parent != eid and parent not in parent_ids and edge['relation'] in RELATIONS and edge['status'] in EDGE_STATES, 'Invalid parent relation')
            parent_ids.add(parent)
            edge_count += 1
            require(edge_count <= MAX_EDGES, "Trace edge bound exceeded")
            require(isinstance(edge['fields'], list) and len(edge['fields']) == len(set(edge['fields'])) and set(edge['fields']) <= scope, 'Invalid edge field scope')
            field_count += len(edge['fields'])
            require(field_count <= MAX_EDGE_FIELDS, 'Trace comparison bound exceeded')
            require(isinstance(edge['locator'], str) and 0 < len(edge['locator']) <= 160 and not any(ord(c)<32 for c in edge['locator']), 'Edge must identify captured telemetry')
            if edge['status'] == 'observed':
                require(row['status'] == 'observed', 'An unobserved event cannot assert observed transfer')
        facts = row['facts']
        require(isinstance(facts, dict) and set(facts) <= scope, 'Undeclared projection field')
        require(row['status'] == 'observed' or not facts, 'Facts on unobserved event')
        for v in facts.values():
            require((isinstance(v, str) and len(v) <= 500) or (v is None and row['coverage'] == 'complete_projection'), 'Invalid value or unscoped absence')
        rows[eid] = {**row, 'capture_sha256': sha, 'field_scope': sorted(scope)}
    require(bool(rows), 'Empty trace')
    # Accept unordered capture arrival, forward references and cross-clock skew;
    # check graph topology independently. Missing telemetry is a separate explicit
    # status record, never a dangling reference silently assumed to be a transfer.
    for row in rows.values():
        require(all(e['event_id'] in rows for e in row['parents']), 'Unknown parent: represent missing telemetry explicitly')
        require(bool(row['parents']) or row['stage'] == 'origin', 'Root must be a declared origin (possibly unobserved)')
    ordered, done = [], set()
    while len(done) < len(rows):
        ready = sorted(k for k, v in rows.items() if k not in done and all(e['event_id'] in done for e in v['parents']))
        require(bool(ready), 'Cyclic event graph: use a new event occurrence for feedback')
        for k in ready:
            ordered.append(rows[k]); done.add(k)
    return ordered


def _entries(rows, mode):
    trace_id = rows[0]['trace_id']
    entries = [('run','run_started',{'question':'Compare recorded information across explicitly scoped trace connections',
                'scope':SCHEMA + ':' + trace_id,'max_calls':len(rows),'mode':'fixture' if mode=='fixture' else 'unverified'})]
    for row in rows:
        eid = row['event_id']; sid, aid = 'source:'+eid, 'attempt:'+eid
        entries.extend([(sid,'source_registered',{'publisher':'Trace capture instrument','reference':'trace:'+trace_id+':'+eid,'origin':None,'kind':'fixture' if mode=='fixture' else 'unverified'}),
                        (aid,'attempt_started',{'source_id':sid,'query':'Read exact recorded event projection','seed_id':None})])
        def record(field,value):
            oid='obs:'+digest(canonical([trace_id,eid,field]).encode())
            entries.append((oid,'observation_recorded',{'attempt_id':aid,'record':eid,'field':field,'value':canonical(value),
                'version_at':row['captured_at'],'locator':'sha256:'+row['capture_sha256']+'#'+field}))
        # Capture time satisfies the legacy ledger timestamp field; the source
        # version and event time remain separate, explicitly nullable metadata.
        record('trace_metadata_v2',{k:v for k,v in row.items() if k != 'facts'})
        if row['status']=='observed':
            for k,v in sorted(row['facts'].items()):
                record('trace_projection:'+k,{'value_sha256':digest(canonical(v).encode()),'explicit_null':v is None})
        entries.append(('finish:'+eid,'attempt_finished',{'attempt_id':aid,'status':'observed'}))
    return entries


def _trace_rows(snapshot):
    """Rebuild only explicitly declared v2 trace journals, no inference from arbitrary text."""
    s=snapshot['state']; run=s.get('run') or {}; scope=run.get('scope','')
    if not scope.startswith(SCHEMA+':'):
        return {}
    trace_id=scope[len(SCHEMA)+1:];ident(trace_id)
    rows={}
    for oid,o in s['observations'].items():
        if o['field']!='trace_metadata_v2':continue
        row=json.loads(o['value']); eid=row.get('event_id')
        require(row.get('schema')==SCHEMA and row.get('trace_id')==trace_id and o['record']==eid
                and s['sources'][o['source_id']]['reference']=='trace:'+trace_id+':'+eid
                and row.get('status') in STATUS_COVERAGE and valid_digest(row.get('capture_sha256'))
                and o['locator']=='sha256:'+row['capture_sha256']+'#trace_metadata_v2' and eid not in rows,
                'Invalid trace metadata in journal')
        rows[eid]={**row,'metadata_oid':oid,'source_id':o['source_id'],'projections':{}}
    for oid,o in s['observations'].items():
        if not o['field'].startswith('trace_projection:'):continue
        eid=o['record']; field=o['field'].split(':',1)[1]; row=rows.get(eid); v=json.loads(o['value'])
        require(row is not None and row['source_id']==o['source_id'] and field in row['field_scope'] and row['status']=='observed'
                and o['locator']=='sha256:'+row['capture_sha256']+'#'+o['field'] and set(v)=={'value_sha256','explicit_null'}
                and valid_digest(v['value_sha256']) and type(v['explicit_null']) is bool and field not in row['projections'], 'Invalid trace projection in journal')
        row['projections'][field]={**v,'oid':oid}
    return rows


def comparisons(snapshot):
    rows=_trace_rows(snapshot);out=[]
    for eid,row in rows.items():
        for edge in row['parents']:
            parent=rows.get(edge['event_id']);require(parent is not None,'Missing trace parent')
            for field in sorted(edge['fields']):
                a=parent['projections'].get(field);b=row['projections'].get(field)
                basis=[parent['metadata_oid'],row['metadata_oid']]+[x['oid'] for x in (a,b) if x]
                if edge['relation']!='transfer' or edge['status']!='observed':
                    result='not_comparable';reason='no_observed_transfer'
                elif parent['status']!='observed' or row['status']!='observed':
                    result='not_comparable';reason='event_coverage_gap'
                elif a is None or b is None:
                    result='not_comparable';reason='field_not_recorded'
                elif a['value_sha256']==b['value_sha256']:
                    result='same';reason='exact_projection_digest'
                elif not a['explicit_null'] and b['explicit_null']:
                    result='explicit_absence_at_receiver';reason='recorded_projection_difference_only'
                elif a['explicit_null'] and not b['explicit_null']:
                    result='explicit_addition_at_receiver';reason='recorded_projection_difference_only'
                else:
                    result='changed';reason='recorded_projection_difference_only'
                out.append({'from':edge['event_id'],'to':eid,'field':field,'outcome':result,'reason':reason,
                            'basis':basis,'sources':[parent['source_id'],row['source_id']],
                            'relation':edge['relation'],'relation_status':edge['status'],
                            'multiple_parents':len(row['parents'])>1})
    return out


def gap_candidates(snapshot):
    from .gaps import candidate
    rows=_trace_rows(snapshot);out=[]
    for eid,row in rows.items():
        if row['status']!='observed':
            out.append(candidate('trace_coverage',[row['trace_id'],eid,row['status']],
                f'What authorized record can clarify trace event {eid} ({row["status"]})?',
                'Instrumented event evidence or an explicit observability limitation',
                'The capture records a status, not absence of the underlying event.',[row['metadata_oid']],[row['source_id']]))
    for c in comparisons(snapshot):
        if c['outcome']=='same':continue
        rule='trace_alignment' if c['outcome']=='not_comparable' else 'trace_difference'
        out.append(candidate(rule,[rows[c['to']]['trace_id'],c['from'],c['to'],c['field'],c['outcome']],
            f'What explains {c["outcome"]} for {c["field"]} from {c["from"]} to {c["to"]}?',
            'Comparable scoped captures, transfer evidence and alternative explanations',
            'Recorded projections or coverage differ. This is not established information loss or an effect; joins and transformations require review.',c['basis'],c['sources']))
    return out


def _complete_entries(rows, mode):
    # Reuse the native deterministic detector/planner and event validator in a
    # transient replay buffer. This is a calculation of the expected event
    # payloads, not a second research engine or a recorded execution.
    from .ledger import fresh_state, apply, GENESIS
    from .seeds import plan
    class Replay:
        def __init__(self):
            self.entries=[]; self.state=fresh_state()
        def read(self):
            return {'state':self.state,'head':{'count':len(self.entries),'digest':GENESIS}}
        def append_many(self,entries,expected_head=None):
            if expected_head is not None:require(self.read()['head']==expected_head,'Replay checkpoint changed')
            for e in entries:
                apply(self.state,*e); self.entries.append(e)
    buf=Replay();buf.append_many(_entries(rows,mode));plan(buf,allowed_sources=(),max_new_calls=0)
    buf.append_many([('stop','run_stopped',{'reason':'Offline trace comparison completed'})])
    return buf.entries


def verify(captures, journal, *, trace_id, fields, mode, anchor=None):
    require(mode in {'fixture','authorized'},'Explicit trace mode required')
    rows=validate(captures,trace_id=trace_id,fields=fields);s=journal.read(anchor=anchor)
    expected=_complete_entries(rows,mode); actual=[(e['id'],e['kind'],e['payload']) for e in s['events']]
    require(actual==expected,'Complete journal/capture replay mismatch')
    require(not s['state']['claims'] and s['state']['stop'] is not None,'Trace must contain no promoted claim and be completed')
    return {'schema':SCHEMA,'trace_id':trace_id,'mode':mode,'ledger_head':s['head'],
            'captures':[{k:v for k,v in row.items() if k!='facts'} for row in rows],
            'comparisons':comparisons(s),'gap_ids':sorted(s['state']['gaps']),'seed_candidate_ids':sorted(s['state']['seed_candidates']),
            'limitations':['Capture hash is not source authenticity. Exact value difference is not established relevant loss. Missing projection is not a missing event. No hidden model reasoning.']}


def ingest(captures, journal_path, *, trace_id, fields, mode):
    """Validate before creating; no external action. Atomic native event batch.

    Retry a completed trace only by verifying identical payloads. An interrupted
    empty or matching-prefix journal may resume without rewriting old events.
    """
    require(mode in {'fixture','authorized'},'Explicit trace mode required')
    captures=tuple(captures);fields=tuple(fields);rows=validate(captures,trace_id=trace_id,fields=fields)
    entries=_complete_entries(rows,mode);path=Path(journal_path)
    ledger=Ledger(path) if path.exists() else Ledger.create(path)
    snapshot=ledger.read();actual=[(e['id'],e['kind'],e['payload']) for e in snapshot['events']]
    require(actual==entries[:len(actual)],'Cannot resume a different trace or incompatible journal')
    if len(actual)<len(entries):ledger.append_many(entries,expected_head=snapshot['head'])
    return verify(captures,ledger,trace_id=trace_id,fields=fields,mode=mode)
