"""One fixed Common Crawl Hugging Face dataset metadata projection.

This is a non-field pilot, no origin access, no body/header/IP columns. All
HTTP reads are bounded and confined to the published pinned archive shard.
No raw content, URLs, credentials or per-domain assessment in stdout.
"""
from __future__ import annotations
import hashlib
import argparse
from pathlib import Path
from sampling import SuffixRules
import io
import json
import re
import time
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request

import pyarrow as pa
import pyarrow.parquet as pq

REVISION="6dc389646905899d4e6cf43c487563ab39741e88"
SHARD="CC-MAIN-2026-30/train-00000-of-00008.parquet"
URL=f"https://huggingface.co/datasets/commoncrawl/llms.txt/resolve/{REVISION}/{SHARD}"
SIZE=1437942343
LINKED_ETAG="0a83b704e73c9c618644a5705d90cea7e0a4c625b55ab5324dfcdcd9e337eb6c"
ALLOWED_HOSTS={"huggingface.co","us.aws.cdn.hf.co"}
MAX_READ_BYTES=8*1024*1024
MAX_REQUESTS=16
COLUMNS=["WARC-Target-URI","WARC-Date","WARC-Payload-Digest","WARC-Identified-Payload-Type"]


class AllowedRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        u=urlsplit(newurl)
        if u.scheme!="https" or u.hostname not in ALLOWED_HOSTS or u.port not in (None,443) or u.username or u.password:
            raise OSError("Unapproved archive download redirect")
        return super().redirect_request(req,fp,code,msg,headers,newurl)


class ShardReader(io.RawIOBase):
    def __init__(self):
        super().__init__()
        self.pos=0
        self.bytes_read=0
        self.requests=0
        self.range_receipts=[]
        self.opener=build_opener(AllowedRedirect())
    def readable(self):return True
    def seekable(self):return True
    def tell(self):return self.pos
    def seek(self,offset,whence=0):
        pos={0:offset,1:self.pos+offset,2:SIZE+offset}[whence]
        if not 0<=pos<=SIZE:raise OSError("invalid seek")
        self.pos=pos
        return pos
    def read(self,n=-1):
        if n<0:raise OSError("unbounded read refused")
        n=min(n,SIZE-self.pos)
        if not n:return b""
        if self.requests>=MAX_REQUESTS or self.bytes_read+n>MAX_READ_BYTES:
            raise OSError("archive range budget exhausted")
        a,b=self.pos,self.pos+n-1
        self.requests+=1
        if self.requests>1:time.sleep(1)
        req=Request(URL,headers={"Range":f"bytes={a}-{b}","Accept-Encoding":"identity","User-Agent":"NGBSE20.3-Research-Archive-Control"})
        with self.opener.open(req,timeout=25) as r:
            if r.status!=206 or r.headers.get("Content-Range")!=f"bytes {a}-{b}/{SIZE}":
                raise OSError("archive HTTP range mismatch")
            data=r.read(n+1)
        if len(data)!=n:raise OSError("short or oversized range")
        self.range_receipts.append({"start":a,"end":b,"sha256":hashlib.sha256(data).hexdigest()})
        self.pos+=n
        self.bytes_read+=n
        return data
    def readinto(self,b):
        x=self.read(len(b))
        b[:len(x)]=x
        return len(x)


def control(psl_path, frame_path):
    rules=SuffixRules.pinned(psl_path)
    frame_bytes=Path(frame_path).read_bytes()
    if hashlib.sha256(frame_bytes).hexdigest()!="1abfefc748e2b7829c0d5ef7f972b670fed3ccb2b8a905764421fddcd0206c8f":
        raise ValueError("private frame selection digest mismatch")
    sampled={x["domain"] for x in json.loads(frame_bytes)}
    if len(sampled)!=100_000:
        raise ValueError("private frame size mismatch")
    reader=ShardReader()
    with pa.PythonFile(reader,mode="r") as f:
        parquet=pq.ParquetFile(f,pre_buffer=False)
        # Read columns of a single group, slice before inspecting any rows.
        # Row-group column pages can contain more metadata identifiers than the
        # pilot's 20 rows; they are neither inspected nor exported as records.
        metadata_rows=parquet.metadata.num_rows
        rg=parquet.metadata.row_group(0).num_rows
        table=parquet.read_row_group(0,columns=COLUMNS,use_threads=False).slice(0,20)
        counts={"root_llms_txt":0,"root_llms_full_txt":0,"other_scope":0,"provider_digest_format":0}
        projected=[]
        unique_units=set()
        matching_units=set()
        for row in table.to_pylist():
            u=urlsplit(row["WARC-Target-URI"])
            if u.scheme in {"http","https"} and u.hostname and not (u.query or u.fragment or u.username or u.password):
                if u.path in {"/llms.txt","/llms-full.txt"}:
                    unit=rules.registrable(u.hostname)
                    if unit:
                        unique_units.add(unit)
                        if unit in sampled:matching_units.add(unit)
                if u.path=="/llms.txt":counts["root_llms_txt"]+=1
                elif u.path=="/llms-full.txt":counts["root_llms_full_txt"]+=1
                else:counts["other_scope"]+=1
            else:counts["other_scope"]+=1
            if re.fullmatch(r"sha1:[A-Z2-7]{32}",row["WARC-Payload-Digest"] or ""):counts["provider_digest_format"]+=1
            projected.append(row)
        digest=hashlib.sha256(json.dumps(projected,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode()).hexdigest()
    return {"dataset":"commoncrawl/llms.txt","revision":REVISION,"shard":SHARD,"publisher_shard_etag":LINKED_ETAG,
            "shard_bytes":SIZE,"shard_declared_rows":metadata_rows,"first_row_group_rows":rg,
            "inspected_rows":len(projected),"counts":counts,"projection_sha256":digest,"range_requests":reader.requests,
            "range_bytes":reader.bytes_read,"range_receipts":reader.range_receipts,
            "distinct_root_domain_units":len(unique_units),"broad_selection_overlap_units":len(matching_units),"field_domains":0,"field_representations":0,"model_calls":0,
            "limitations":"Provider-supplied metadata only, not verified payloads or source completeness; positive-only targeted corpus; no field count or adoption inference."}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--psl",required=True);parser.add_argument("--private-frame",required=True)
    args=parser.parse_args()
    try: print(json.dumps(control(args.psl,args.private_frame),indent=2))
    except Exception as exc:
        # Never output signed redirect URLs or untrusted payload text.
        print(json.dumps({"status":"control_failed","error_type":type(exc).__name__,"field_domains":0}))
        raise SystemExit(1)
