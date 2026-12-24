"""Offline qualification of a pinned, research-oriented rank frame.

Does not resolve or contact any listed domain. Only aggregate receipt leaves
the private workbench. Selection does not constitute a field observation.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import zipfile

from sampling import SuffixRules,select_ranked,PSL_SHA256,PSL_REVISION,IDNA_VERSION

FRAME_ID="N4ZGW"
FRAME_GENERATED="2026-12-23"
ZIP_SHA256="3ce28f44dc1561fec71d03f20ac2acafa94128da542a32e37761a1b8db3152f4"
SEED="NGBSE20.3|AI-integrity|N4ZGW|protocol1.0.0|c4f735761dff9edca17334e7abaf6d917c6f50b63295c4f4314d881bac085028"


def preflight(zip_path,psl_path,destination):
    data=Path(zip_path).read_bytes()
    if hashlib.sha256(data).hexdigest()!=ZIP_SHA256:
        raise ValueError("pinned list digest mismatch")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if len(z.infolist())!=1 or z.infolist()[0].filename!="top-1m.csv" or z.infolist()[0].file_size>30_000_000:
            raise ValueError("archive layout or bound mismatch")
        if z.testzip() is not None:
            raise ValueError("frame CRC mismatch")
        raw=z.read("top-1m.csv")
    rules=SuffixRules.pinned(psl_path)
    rows=((int(rank),name) for rank,name in csv.reader(io.StringIO(raw.decode("utf-8"),newline="")))
    result=select_ranked(rows,rules,frame_size=1_000_000,strata=10,per_stratum=10_000,seed=SEED)
    selected=result.pop("selected")
    if len(selected)!=100_000 or len({x["domain"] for x in selected})!=100_000:
        raise ValueError("selection not distinct")
    payload=(json.dumps(selected,ensure_ascii=True,sort_keys=True,separators=(",",":"))+"\n").encode()
    fd=os.open(destination,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"wb") as stream:
        stream.write(payload);stream.flush();os.fsync(stream.fileno())
    eligible=result["eligible_by_stratum"]
    return {**result,"source":"https://tranco-list.eu/list/N4ZGW/1000000","frame_id":FRAME_ID,"frame_generated":FRAME_GENERATED,
            "frame_zip_sha256":ZIP_SHA256,"frame_csv_sha256":hashlib.sha256(raw).hexdigest(),
            "frame_zip_bytes":len(data),"frame_csv_bytes":len(raw),"psl_revision":PSL_REVISION,"idna_version":IDNA_VERSION,
            "seed":SEED,"selected_distinct_units":len(selected),"selection_sha256":hashlib.sha256(payload).hexdigest(),
            "selected_by_stratum":[10_000]*10,"eligible_population":sum(eligible),"frame_field_domains":0,
            "selection_scope":"offline frame only; no target DNS, network, content or security measurements",
            "reuse":"research use; no list or selected domain identifiers redistributed; underlying provider terms separate",
            "coverage_limitations":"popularity-ranked frame, includes infrastructure; country, language, sector and website availability unknown"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--frame",required=True);p.add_argument("--psl",required=True);p.add_argument("--private-output",required=True)
    a=p.parse_args()
    print(json.dumps(preflight(a.frame,a.psl,a.private_output),indent=2))
