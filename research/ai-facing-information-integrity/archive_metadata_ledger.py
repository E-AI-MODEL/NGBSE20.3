"""Store the bounded metadata pilot in native NGBSE without domain identifiers."""
from __future__ import annotations
from datetime import datetime,timezone
import hashlib,json
from pathlib import Path
import sys
from ngbse.ledger import Ledger,canonical

SAFE_FIELDS=("dataset","revision","shard","projection_sha256","inspected_rows","counts","distinct_root_domain_units",
             "broad_selection_overlap_units","range_requests","range_bytes","range_receipts","limitations")
def record(receipt,path):
    if receipt["field_domains"] or receipt["field_representations"] or receipt["model_calls"]:
        raise ValueError("metadata control cannot count as field measurement")
    source="https://huggingface.co/datasets/commoncrawl/llms.txt/tree/"+receipt["revision"]
    at=datetime.now(timezone.utc).isoformat()
    entries=[("run","run_started",{"question":"Validate a published archive metadata projection without origin access",
              "scope":"Twenty metadata-only control rows; not field or model evidence","max_calls":1,"mode":"unverified"}),
             ("source","source_registered",{"publisher":"Common Crawl Foundation","reference":source,"origin":None,"kind":"unverified"}),
             ("attempt","attempt_started",{"source_id":"source","query":"Validate exact pinned shard metadata projection","seed_id":None})]
    for name in SAFE_FIELDS:
        value=canonical(receipt[name])
        eid="obs:"+hashlib.sha256(canonical([name,value]).encode()).hexdigest()
        entries.append((eid,"observation_recorded",{"attempt_id":"attempt","record":"archive-metadata-control",
                         "field":name,"value":value,"version_at":at,
                         "locator":source+"#projection-sha256="+receipt["projection_sha256"]}))
    entries.extend([("finish","attempt_finished",{"attempt_id":"attempt","status":"observed"}),
                    ("stop","run_stopped",{"reason":"Metadata control completed; no field claims"})])
    j=Ledger.create(path)
    j.append_many(entries)
    replay=j.read()
    assert len(replay["state"]["observations"])==len(SAFE_FIELDS)
    assert not replay["state"]["claims"]
    return {"ledger_head":replay["head"],"observations":len(SAFE_FIELDS),"claims":0,"recorded_at":at}
if __name__=="__main__":
    print(json.dumps(record(json.loads(Path(sys.argv[1]).read_text()),Path(sys.argv[2])),indent=2))
