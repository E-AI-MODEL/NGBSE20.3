"""Offline 500-unit coverage bridge to a historical public metadata corpus.

This does not fetch publishers, confirm current availability, or treat a file
heuristic as usable content. Unmatched and failed observations stay unknown.
Published outputs contain only aggregates, source/queue/receipt hashes.
"""
from __future__ import annotations
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
from datetime import datetime,timezone
import os

from ngbse.ledger import Ledger,canonical
from sampling import canonical_host

REV="4d9455607f9d0deedc387ad019406273f2aef7dc"
BASE="https://gitlab.sauerburger.com/frank/llmstxt-adoption/-/blob/"+REV+"/"
FILES={
    "analysis_2025-09-02.csv":"df04344a5fc5fe92361ff40e14fbc480ef74866d7c887656c65ab5ac1097314e",
    "analysis_2026-08-20.csv":"7fc060696701bbc0e613527db2f53e47999084878c83720a5d1bce9cd693796a",
    "top1milliondomains.csv":"49bc8b276186a658f6d09341424bd3ce02a671c1e6a07129f5f692e251404867"}
FRAME_SHA="1abfefc748e2b7829c0d5ef7f972b670fed3ccb2b8a905764421fddcd0206c8f"
COLS=["rank","domain","open_page_rank","status_code","content_type","length","angle_bracket","square_bracket"]


def sha_data(data):return hashlib.sha256(data).hexdigest()
def sha_file(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for x in iter(lambda:f.read(1024*1024),b""):h.update(x)
    return h.hexdigest()
def private_write(path,data):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"wb") as stream:stream.write(data);stream.flush();os.fsync(stream.fileno())

def selection(frame_path,batch_number):
    raw=Path(frame_path).read_bytes()
    if sha_data(raw)!=FRAME_SHA:
        raise ValueError("private frame digest mismatch")
    rows=json.loads(raw)
    if type(batch_number) is not int or not 1<=batch_number<=200:
        raise ValueError("batch number outside fixed 100k plan")
    groups={i:[] for i in range(1,11)}
    for row in rows:groups[row["stratum"]].append(row)
    if any(len(x)!=10000 for x in groups.values()):
        raise ValueError("frame stratum mismatch")
    chosen=[r for i in range(1,11) for r in groups[i][(batch_number-1)*50:batch_number*50]]
    if len(chosen)!=len({r["domain"] for r in chosen}) or len(chosen)!=500:
        raise ValueError("duplicate or wrong batch size")
    return chosen

def read_matches(path,selected,*,frame=False):
    """Scan input only for selected exact DNS roots; do not retain other records."""
    found={}
    duplicates=set()
    count=0
    with Path(path).open(encoding="utf-8-sig",newline="") as stream:
        r=csv.DictReader(stream)
        if r.fieldnames!=(COLS[:3] if frame else COLS):
            raise ValueError("source schema mismatch")
        for row in r:
            count+=1
            if None in row or any(x is None for x in row.values()):raise ValueError("incomplete CSV row")
            name=row["domain"].lower().rstrip(".")
            if not name.isascii():
                try:name=canonical_host(name)
                except ValueError:continue
            if name not in selected:continue
            if name in found:
                duplicates.add(name)
                continue
            rank=int(row["rank"])
            if not 1<=rank<=1000000:raise ValueError("source rank invalid")
            item={"csv_line":r.line_num,"record_rank":rank,"row_projection_sha256":sha_data(canonical(row).encode())}
            if not frame:
                status=int(row["status_code"])
                length,angle,square=(int(row[k]) for k in ("length","angle_bracket","square_bracket"))
                if not 0<=status<=599 or min(length,angle,square)<0 or angle>length or square>length:
                    raise ValueError("source record metrics invalid")
                plain=row["content_type"].startswith("text/plain")
                mime="text/plain" if plain else "text/html" if row["content_type"].startswith("text/html") else "other" if row["content_type"] else "not_recorded"
                item.update(http_status=status,mime_family=mime,length_chars=length,angle_brackets=angle,square_brackets=square,
                            publisher_heuristic_positive=(status<400 and plain and angle<square and length>500))
            found[name]=item
    for name in duplicates:found[name]={"duplicate_source_rows":True}
    return found,count,len(duplicates)

def category(row):
    if row is None:return "not_in_source"
    if row.get("duplicate_source_rows"):return "ambiguous_duplicate"
    code=row["http_status"]
    if code==0:return "request_failure_unspecified"
    if code==404:return "reported_http404"
    if code in (401,403):return "reported_access_refusal"
    if code==429:return "reported_rate_limit"
    if 300<=code<400:return "reported_redirect"
    if row["publisher_heuristic_positive"]:return "publisher_heuristic_positive"
    if 200<=code<300:return "reported_success_not_heuristic_positive"
    return "reported_other_http"

def analyze(chosen,root,storage):
    root=Path(root);storage=Path(storage)
    storage.mkdir(mode=0o700,parents=True,exist_ok=False)
    if len(chosen)!=500 or len({x["domain"] for x in chosen})!=500:
        raise ValueError("fixed 500 unique units required")
    if Counter(x["stratum"] for x in chosen)!={i:50 for i in range(1,11)}:
        raise ValueError("fixed stratum quotas required")
    selected={x["domain"] for x in chosen}
    queue=(json.dumps(chosen,sort_keys=True,separators=(",",":"))+"\n").encode()
    records=[]
    sources={}
    for fn,expected in FILES.items():
        path=root/fn
        if sha_file(path)!=expected:raise ValueError("source bytes mismatch")
        rows,n,dupes=read_matches(path,selected,frame=fn.startswith("top1"))
        if n!=1_000_000:raise ValueError("source row count mismatch")
        sources[fn]={"rows":rows,"source_rows":n,"selected_duplicate_units":dupes,"file_sha256":expected}
    dates=("analysis_2025-09-02.csv","analysis_2026-08-20.csv")
    categories={date:Counter() for date in dates}
    transitions=Counter()
    rank_mismatch=0
    rank_coherent=0
    matched_any=0
    matched_both=0
    by_stratum={i:{"selected":50,"matched_2025":0,"matched_2026":0,"both":0,"positive_2025":0,"positive_2026":0} for i in range(1,11)}
    at=datetime.now(timezone.utc).isoformat()
    entries=[("run","run_started",{"question":"Check historical measurement coverage for a fixed subset of the December study frame",
                "scope":"Offline published metadata; no website requests, no current prevalence inference","max_calls":1000,"mode":"unverified"})]
    for date in dates:
        entries.append(("source:"+date,"source_registered",{"publisher":"Frank Sauerburger","reference":BASE+date,"origin":None,"kind":"unverified"}))
    for item in chosen:
        name=item["domain"];unit_sha=sha_data(name.encode());st=by_stratum[item["stratum"]]
        source_frame=sources["top1milliondomains.csv"]["rows"].get(name)
        d1,d2=(sources[d]["rows"].get(name) for d in dates)
        record={"domain_unit_sha256":unit_sha,"stratum":item["stratum"],"frame_rank":item["rank"],"historical_source_frame":source_frame,"observations":{}}
        present=[]
        for date,d in zip(dates,(d1,d2)):
            status=category(d);categories[date][status]+=1
            observed=d is not None and not d.get("duplicate_source_rows")
            present.append(observed)
            year="2025" if date==dates[0] else "2026"
            if observed:
                st["matched_"+year]+=1
                st["positive_"+year]+=int(d["publisher_heuristic_positive"])
            aid=f"attempt:{unit_sha}:{year}"
            entries.append((aid,"attempt_started",{"source_id":"source:"+date,"query":"Read exact unit's archived metadata row","seed_id":None}))
            if observed:
                evidence={"historical_observation_date":date.removeprefix("analysis_").removesuffix(".csv"),"date_precision":"day",
                          "metadata":d,"classification":status,
                          "origin_content_available":False,"field_completeness_established":False}
                entries.append((f"obs:{unit_sha}:{year}","observation_recorded",{"attempt_id":aid,"record":unit_sha,
                    "field":"published_historical_measurement_metadata","value":canonical(evidence),"version_at":at,
                    "locator":BASE+date+"#row="+str(d["csv_line"])+";sha256="+FILES[date]}))
            entries.append((f"finish:{unit_sha}:{year}","attempt_finished",{"attempt_id":aid,"status":"observed" if observed else "no_result" if d is None else "error"}))
            record["observations"][year]={"status":status,"row":d}
        if any(present):matched_any+=1
        if all(present):
            matched_both+=1;st["both"]+=1
            transitions[category(d1)+" -> "+category(d2)]+=1
            if source_frame and not source_frame.get("duplicate_source_rows") and source_frame["record_rank"]==d1["record_rank"]==d2["record_rank"]:
                rank_coherent+=1
            else:rank_mismatch+=1
        records.append(record)
    entries.append(("stop","run_stopped",{"reason":"Historical metadata coverage completed; no loss claims"}))
    raw=b"".join((canonical(x)+"\n").encode() for x in records)
    private_write(storage/"retrospective-observations.jsonl",raw)
    import pyarrow as pa
    import pyarrow.parquet as pq
    pp=storage/"retrospective-observations.parquet"
    pq.write_table(pa.Table.from_pylist(records),pp)
    os.chmod(pp,0o600)
    # Nested sparse structs can add null fields during Parquet decoding. Verify
    # every typed record after a canonical projection removing absent null keys.
    def strip_none(v):
        if isinstance(v,dict):return {k:strip_none(x) for k,x in v.items() if x is not None}
        if isinstance(v,list):return [strip_none(x) for x in v]
        return v
    if [strip_none(x) for x in pq.read_table(pp).to_pylist()]!=[strip_none(x) for x in records]:
        raise ValueError("Parquet readback mismatch")
    journal=Ledger.create(storage/"journal.sqlite");journal.append_many(entries)
    replay=journal.read()
    if replay["state"]["claims"] or len(replay["state"]["attempts"])!=1000:raise ValueError("native replay mismatch")
    expected_count=sum(sum(x["status"] not in {"not_in_source","ambiguous_duplicate"} for x in r["observations"].values()) for r in records)
    if len(replay["state"]["observations"])!=expected_count:raise ValueError("native observation count mismatch")
    return {"scope":"retrospective published metadata coverage only, not current field acquisition",
            "source_repo":"https://gitlab.sauerburger.com/frank/llmstxt-adoption","source_revision":REV,
            "source_files":{fn:{k:v for k,v in q.items() if k!="rows"} for fn,q in sources.items()},
            "broad_frame_selection_sha256":FRAME_SHA,"batch_selection_sha256":sha_data(queue),
            "units_assessed":500,"historical_units_matched_any":matched_any,"historical_units_matched_both":matched_both,
            "rank_coherent_with_source_input_both":rank_coherent,"rank_mismatch_or_missing_source_frame":rank_mismatch,
            "date_status_counts":{k:dict(v) for k,v in categories.items()},
            "paired_status_transitions":dict(transitions),"strata":by_stratum,
            "field_domains_current":0,"usable_representations":0,"confirmed_findings":0,
            "recorded_at":at,"native_ledger_head":replay["head"],"native_observations":expected_count,"native_claims":0,
            "private_jsonl_sha256":sha_data(raw),"private_parquet_sha256":sha_file(pp),
            "private_journal_sha256":sha_file(storage/"journal.sqlite"),
            "limitations":"Independent analysis of published rows, not independent origin verification. Date precision day; unknown outcomes never negative; publisher heuristic is not usable representation evidence. No origins queried."}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--private-frame",required=True);p.add_argument("--source-dir",required=True);p.add_argument("--storage",required=True);p.add_argument("--batch-number",type=int,required=True)
    a=p.parse_args()
    print(json.dumps(analyze(selection(a.private_frame,a.batch_number),a.source_dir,a.storage),indent=2))
