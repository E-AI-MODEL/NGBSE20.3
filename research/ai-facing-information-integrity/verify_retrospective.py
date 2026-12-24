"""Independent readback of a restricted retrospective evidence bundle."""
from __future__ import annotations
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import tempfile
import zipfile
import argparse

from ngbse.ledger import Ledger,canonical
from retrospective_coverage import FILES,selection,sha_file,category,read_matches
from sampling import canonical_host

MEMBERS={"manifest.json","aggregate-receipt.json","retrospective-observations.jsonl","retrospective-observations.parquet","journal.sqlite"}


def check_aggregates(rows,receipt):
    """Recompute all public counts rather than trusting a self-signed summary."""
    dates={"2025":"analysis_2025-09-02.csv","2026":"analysis_2026-08-20.csv"}
    counts={d:Counter() for d in dates.values()}
    strata={str(i):{"selected":0,"matched_2025":0,"matched_2026":0,"both":0,"positive_2025":0,"positive_2026":0} for i in range(1,11)}
    transitions=Counter(); any_count=both_count=rank_coherent=rank_mismatch=0
    for row in rows:
        st=strata[str(row["stratum"])];st["selected"]+=1
        found=[]
        for year,date in dates.items():
            value=row["observations"][year]
            status=category(value["row"])
            if value["status"]!=status:raise ValueError("classification not reproducible")
            counts[date][status]+=1
            present=status not in {"not_in_source","ambiguous_duplicate"};found.append(present)
            st["matched_"+year]+=int(present)
            st["positive_"+year]+=int(status=="publisher_heuristic_positive")
        any_count+=int(any(found))
        if all(found):
            both_count+=1;st["both"]+=1
            a,b=(row["observations"][y] for y in dates)
            transitions[a["status"]+" -> "+b["status"]]+=1
            f=row["historical_source_frame"]
            if f and not f.get("duplicate_source_rows") and f["record_rank"]==a["row"]["record_rank"]==b["row"]["record_rank"]:rank_coherent+=1
            else:rank_mismatch+=1
    expected={"units_assessed":len(rows),"historical_units_matched_any":any_count,"historical_units_matched_both":both_count,
              "native_observations":any_count+both_count,"rank_coherent_with_source_input_both":rank_coherent,
              "rank_mismatch_or_missing_source_frame":rank_mismatch,"date_status_counts":{k:dict(v) for k,v in counts.items()},
              "paired_status_transitions":dict(transitions),"strata":strata,"confirmed_findings":0,"field_domains_current":0,"usable_representations":0,"native_claims":0}
    if any(receipt[k]!=v for k,v in expected.items()):raise ValueError("aggregate receipt differs from replayed rows")
    if any(v["selected"]!=50 for v in strata.values()):raise ValueError("stratum quota differs")
    return expected

def verify(bundle,source_dir,frame_path,batch_number=1):
    chosen=selection(frame_path,batch_number)
    root=Path(source_dir)
    expected_by_id={hashlib.sha256(x["domain"].encode()).hexdigest():x for x in chosen}
    expected_ids=set(expected_by_id)
    expected_names={x["domain"] for x in chosen}
    queue=(json.dumps(chosen,sort_keys=True,separators=(",",":"))+"\n").encode()
    with zipfile.ZipFile(bundle) as z:
        if set(z.namelist())!=MEMBERS or len(z.namelist())!=len(MEMBERS) or z.testzip() is not None:
            raise ValueError("unexpected evidence bundle")
        manifest=json.loads(z.read("manifest.json"))
        for name in MEMBERS-{"manifest.json"}:
            data=z.read(name)
            if manifest[name] != {"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}:
                raise ValueError("evidence file digest mismatch")
        rec=json.loads(z.read("aggregate-receipt.json"))
        rows=[json.loads(line) for line in z.read("retrospective-observations.jsonl").splitlines()]
        if rec["batch_selection_sha256"]!=hashlib.sha256(queue).hexdigest() or len(rows)!=500 or {x["domain_unit_sha256"] for x in rows}!=expected_ids:
            raise ValueError("batch membership mismatch")
        for row in rows:
            expected=expected_by_id[row["domain_unit_sha256"]]
            if (row["stratum"],row["frame_rank"])!=(expected["stratum"],expected["rank"]):raise ValueError("sample rank or stratum differs")
        check_aggregates(rows,rec)
        # Confirm both matched and unmatched units against the full pinned source,
        # not only submitted positive locators. No new domain requests.
        for years,fn in (("2025","analysis_2025-09-02.csv"),("2026","analysis_2026-08-20.csv"),(None,"top1milliondomains.csv")):
            src=root/fn
            if sha_file(src)!=FILES[fn]:raise ValueError("source digest mismatch")
            allmatches,n,dupes=read_matches(src,expected_names,frame=years is None)
            if n!=1000000 or rec["source_files"][fn]["source_rows"]!=n or rec["source_files"][fn]["selected_duplicate_units"]!=dupes:
                raise ValueError("source count differs")
            for row in rows:
                unit=expected_by_id[row["domain_unit_sha256"]]["domain"]
                recorded=row["historical_source_frame"] if years is None else row["observations"][years]["row"]
                if allmatches.get(unit)!=recorded:raise ValueError("source coverage/absence differs")
        # Also compare all nested Parquet rows to the JSONL on readback.
        import pyarrow.parquet as pq, io
        def strip_none(v):
            if isinstance(v,dict):return {k:strip_none(x) for k,x in v.items() if x is not None}
            if isinstance(v,list):return [strip_none(x) for x in v]
            return v
        if [strip_none(x) for x in pq.read_table(io.BytesIO(z.read("retrospective-observations.parquet"))).to_pylist()]!=[strip_none(x) for x in rows]:
            raise ValueError("JSONL/Parquet parity differs")
        checked=0
        observed_by_year=Counter()
        for year,date in (("2025","analysis_2025-09-02.csv"),("2026","analysis_2026-08-20.csv")):
            path=root/date
            if sha_file(path)!=FILES[date]:raise ValueError("source digest mismatch")
            wanted={}
            for row in rows:
                m=row["observations"][year]["row"]
                if m is not None and not m.get("duplicate_source_rows"):
                    line=m["csv_line"]
                    if line in wanted:raise ValueError("duplicate source locator")
                    wanted[line]=(row["domain_unit_sha256"],m)
            with path.open(encoding="utf-8-sig",newline="") as stream:
                reader=csv.DictReader(stream)
                for raw in reader:
                    target=wanted.pop(reader.line_num,None)
                    if target is None:continue
                    uid,metadata=target
                    name=raw["domain"].lower().rstrip(".")
                    if not name.isascii():name=canonical_host(name)
                    if hashlib.sha256(name.encode()).hexdigest()!=uid or hashlib.sha256(canonical(raw).encode()).hexdigest()!=metadata["row_projection_sha256"]:
                        raise ValueError("source row projection mismatch")
                    if int(raw["status_code"])!=metadata["http_status"] or int(raw["length"])!=metadata["length_chars"]:
                        raise ValueError("source metric mismatch")
                    checked+=1
                    observed_by_year[year]+=1
            if wanted:raise ValueError("missing source locator")
        with tempfile.TemporaryDirectory() as d:
            journal=Path(d)/"journal.sqlite"
            journal.write_bytes(z.read("journal.sqlite"))
            snap=Ledger(journal).read()
            if snap["head"]!=rec["native_ledger_head"] or snap["state"]["claims"] or len(snap["state"]["attempts"])!=1000 or len(snap["state"]["observations"])!=checked:
                raise ValueError("native replay mismatch")
        if checked!=rec["native_observations"]:
            raise ValueError("native count mismatch")
        return {"bundle_sha256":sha_file(bundle),"verified_members":len(MEMBERS),"units_verified":len(rows),
                "source_rows_independently_rechecked":checked,"observations_by_year":dict(observed_by_year),
                "native_head_verified":True,"aggregate_counts_verified":True,"absent_units_rechecked":True,"parquet_parity_verified":True,"field_scope":"retrospective metadata coverage only",
                "actual_current_domains":0,"confirmed_loss":0}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--bundle",required=True);p.add_argument("--source-dir",required=True);p.add_argument("--private-frame",required=True);p.add_argument("--batch-number",type=int,default=1)
    a=p.parse_args()
    print(json.dumps(verify(a.bundle,a.source_dir,a.private_frame,a.batch_number),indent=2))
