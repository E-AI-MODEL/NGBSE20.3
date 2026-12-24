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
from retrospective_coverage import FILES,selection,sha_file

MEMBERS={"manifest.json","aggregate-receipt.json","retrospective-observations.jsonl","retrospective-observations.parquet","journal.sqlite"}


def verify(bundle,source_dir,frame_path,batch_number=1):
    chosen=selection(frame_path,batch_number)
    root=Path(source_dir)
    expected_ids={hashlib.sha256(x["domain"].encode()).hexdigest() for x in chosen}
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
                    if hashlib.sha256(raw["domain"].lower().rstrip(".").encode()).hexdigest()!=uid or hashlib.sha256(canonical(raw).encode()).hexdigest()!=metadata["row_projection_sha256"]:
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
                "native_head_verified":True,"field_scope":"retrospective metadata coverage only",
                "actual_current_domains":0,"confirmed_loss":0}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--bundle",required=True);p.add_argument("--source-dir",required=True);p.add_argument("--private-frame",required=True);p.add_argument("--batch-number",type=int,default=1)
    a=p.parse_args()
    print(json.dumps(verify(a.bundle,a.source_dir,a.private_frame,a.batch_number),indent=2))
