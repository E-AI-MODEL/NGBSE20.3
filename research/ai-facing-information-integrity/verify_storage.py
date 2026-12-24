"""Read-only replay of offline batches. It does not repair or re-acquire bytes."""
from __future__ import annotations

import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3

from ngbse.ledger import Ledger, canonical
from pipeline import digest, identifier, MAX_BYTES, STATUS


def require(condition, label):
    if not condition:
        raise ValueError(label)


def load(path):
    require(path.is_file() and not path.is_symlink(), "missing or linked artifact")
    return json.loads(path.read_bytes())


def verify(directory):
    root=Path(directory)
    manifest=load(root/"manifest.json")
    state=load(root/"state.json")
    mf=digest(canonical(manifest).encode())
    require(state["manifest_sha256"]==mf and state["mode"]==manifest["mode"],"checkpoint manifest mismatch")
    rows=manifest["entries"]
    by_id={r["id"]:r for r in rows}
    require(len(by_id)==len(rows),"duplicate manifest id")
    domains={r.get("domain_unit",r["domain"]) for r in rows}
    all_done=set()
    all_raw=set()
    all_count=0
    batch_count=0
    for i,receipt in enumerate(state["batches"],1):
        batch=root/"batches"/f"{i:06d}"
        plan=load(batch/"plan.json")
        summary=load(batch/"summary.json")
        chosen=plan["domains"]
        require(plan["number"]==receipt["number"]==i and plan["manifest_sha256"]==mf
                and plan["mode"]==state["mode"],"batch plan mismatch")
        require(0<len(chosen)<=500 and chosen==sorted(domains-all_done)[:len(chosen)],"batch sequence mismatch")
        expected_rows=[r for d in chosen for r in rows if r.get("domain_unit",r["domain"])==d]
        out=batch/"observations.jsonl"
        require(out.is_file() and not out.is_symlink(),"missing JSONL")
        raw_export=out.read_bytes()
        actual=[json.loads(line) for line in raw_export.splitlines()]
        require(len(actual)==len(expected_rows),"JSONL completeness mismatch")
        expected_observations={}
        for observed,row in zip(actual,expected_rows):
            raw_size=None
            oid=None
            if row["status"]=="observed":
                raw=root/"raw"/row["sha256"]
                require(raw.is_file() and not raw.is_symlink() and raw.stat().st_size<=MAX_BYTES,"missing raw capture")
                payload=raw.read_bytes()
                require(digest(payload)==row["sha256"],"raw digest mismatch")
                raw_size=len(payload)
                all_raw.add(row["sha256"])
                oid=identifier("observation",row["id"])
                expected_observations[oid]=(row["sha256"],row["retrieved_at"],row["url"]+"#sha256="+row["sha256"])
            expected={k:v for k,v in row.items() if k!="path"}|{"size_bytes":raw_size,"observation_id":oid}
            require(observed==expected,"JSONL differs from frozen capture manifest")
        j=batch/"journal.sqlite"
        require(j.is_file() and not j.is_symlink(),"missing journal")
        with closing(sqlite3.connect(j.resolve().as_uri()+"?mode=ro",uri=True)) as conn:
            require(conn.execute("PRAGMA integrity_check").fetchone()==("ok",),"SQLite integrity")
            snapshot=Ledger(j)._load(conn)  # native cryptographic and typed replay; read-only connection
        require(snapshot["head"]==summary["ledger_head"]==receipt["ledger_head"],"journal head mismatch")
        observations=snapshot["state"]["observations"]
        require(set(observations)==set(expected_observations),"journal observation coverage differs")
        for oid,exp in expected_observations.items():
            ob=observations[oid]
            require((ob["value"],ob["version_at"],ob["locator"])==exp,"journal projection mismatch")
        require(not snapshot["state"]["claims"],"offline capture has unreviewed claims")
        require(len(snapshot["state"]["attempts"])==len(expected_rows),"attempt coverage mismatch")
        for row in expected_rows:
            attempt=snapshot["state"]["attempts"][identifier("attempt",row["id"])]
            require(attempt["status"]==row["status"],"attempt status mismatch")
        exports={"jsonl":digest(raw_export)}
        if plan["parquet"]:
            import pyarrow.parquet as pq
            pp=batch/"observations.parquet"
            require(pp.is_file() and not pp.is_symlink(),"missing Parquet")
            require(pq.read_table(pp).to_pylist()==actual,"Parquet differs from JSONL")
            exports["parquet"]=digest(pp.read_bytes())
        all_done.update(chosen)
        expected={"new_domains":len(chosen),"total_domains":len(all_done),"mode":manifest["mode"],
                  "capture_statuses":{s:sum(r["status"]==s for r in actual) for s in sorted(STATUS)},
                  "new_ai_representation_captures":sum(r["status"]=="observed" and r["representation"] in {"llms_txt","llms_full_txt","markdown","api"} for r in actual),
                  "confirmed_findings":0,"completed":all_done==domains,"ledger_head":snapshot["head"],"exports":exports}
        require(summary==expected and digest(canonical(summary).encode())==receipt["summary_sha256"],"summary or checkpoint receipt mismatch")
        all_count+=len(actual)
        batch_count+=1
    require(state["completed_domains"]==sorted(all_done),"completed-domain checkpoint mismatch")
    pending=sorted(p.name for p in (root/"batches").iterdir()
                   if p.is_dir() and p.name not in {f"{i:06d}" for i in range(1,batch_count+1)})
    return {"mode":manifest["mode"],"verified_batches":batch_count,"verified_rows":all_count,
            "verified_distinct_raw":len(all_raw),("verified_hostnames" if manifest["mode"]=="fixture" else "verified_registrable_units"):len(all_done),"pending_uncommitted_batches":pending,
            "field_validation":False}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("storage")
    a=p.parse_args()
    print(canonical(verify(a.storage)))
