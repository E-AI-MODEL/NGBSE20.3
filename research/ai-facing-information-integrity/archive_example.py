"""Verify one publisher-documented Common Crawl response (offline, no crawler)."""
from __future__ import annotations

import base64
import gzip
import hashlib
import io
import json
from pathlib import Path
import sys

URL="https://commoncrawl.org/get-started"
ARCHIVE="https://data.commoncrawl.org/crawl-data/CC-MAIN-2025-43/segments/1759648664410.92/warc/CC-MAIN-20251016175923-20251016205923-00549.warc.gz"
OFFSET=160581106
LENGTH=12695
DATE="2025-10-16T19:21:09Z"
PAYLOAD_SHA1="ZWUFCT57EAYE6Z2QRZ3UF4PQA5TG3BEP"
CAPTURE_SHA256="e6f7643f82d6bdacb83c8f3645260171dbf50b96b6383d69118bec050c7a496a"


def sha1_b32(data):
    return base64.b32encode(hashlib.sha1(data).digest()).decode()


def headers(data, required):
    h={}
    for line in data.split(b"\r\n")[1:]:
        key,sep,val=line.partition(b":")
        k=key.decode("ascii").lower()
        if not sep:
            raise ValueError("unexpected header layout")
        if k not in required:
            continue
        if k in h:
            raise ValueError("duplicate required header")
        h[k]=val.strip().decode("latin1")
    return h


def verify(data):
    if len(data)!=LENGTH or hashlib.sha256(data).hexdigest()!=CAPTURE_SHA256:
        raise ValueError("documented compressed record mismatch")
    with gzip.GzipFile(fileobj=io.BytesIO(data)) as stream:
        raw=stream.read(1024*1024+1)
    if len(raw)>1024*1024:
        raise ValueError("decompressed limit")
    warc,sep,rest=raw.partition(b"\r\n\r\n")
    h=headers(warc,{"warc-type","warc-target-uri","warc-date","content-length","warc-block-digest","warc-payload-digest"})
    if not sep or h["warc-type"]!="response" or h["warc-target-uri"]!=URL or h["warc-date"]!=DATE:
        raise ValueError("record identity mismatch")
    n=int(h["content-length"])
    block,delimiter=rest[:n],rest[n:]
    if delimiter!=b"\r\n\r\n" or sha1_b32(block)!=h["warc-block-digest"].removeprefix("sha1:"):
        raise ValueError("WARC block digest or boundary mismatch")
    http,sep,body=block.partition(b"\r\n\r\n")
    hh=headers(http,{"content-type","content-length"})
    if not sep or not http.startswith(b"HTTP/1.1 200 ") or hh["content-type"]!="text/html" or len(body)!=int(hh["content-length"]):
        raise ValueError("unexpected archived HTTP response")
    if sha1_b32(body)!=PAYLOAD_SHA1 or h["warc-payload-digest"]!="sha1:"+PAYLOAD_SHA1:
        raise ValueError("payload digest mismatch")
    return {"source_url":URL,"archive_url":ARCHIVE,"offset":OFFSET,"compressed_length":LENGTH,
            "capture_at":DATE,"capture_sha256":CAPTURE_SHA256,"payload_sha1_base32":PAYLOAD_SHA1,
            "payload_sha256":hashlib.sha256(body).hexdigest(),"payload_bytes":len(body),
            "warc_block_sha1_verified":True,"warc_payload_sha1_verified":True,
            "archived_http_status":200,"mime_type":"text/html","mode":"publisher_documented_archive_control",
            "field_domains":0,"model_runs":0}


if __name__=="__main__":
    print(json.dumps(verify(Path(sys.argv[1]).read_bytes()),indent=2))
