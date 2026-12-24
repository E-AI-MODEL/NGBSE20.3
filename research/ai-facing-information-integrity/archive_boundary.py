"""Offline completeness assessment of a single already-authorized WARC record.

No network, no following URLs or executing contents. Hash integrity is not
origin completeness. Never infer absence at the publisher from an archive alone.
"""
from __future__ import annotations
import base64
import gzip
import hashlib
import io
import re
from datetime import datetime
from pathlib import Path
import argparse
import json

LIMIT=8*1024*1024
CAP_OLD=1024*1024
CAP_NEW=5*1024*1024
DIGEST=re.compile(r"sha1:[A-Z2-7]{32}\Z")
SHA256=re.compile(r"[0-9a-f]{64}\Z")
RELEASE=re.compile(r"CC-MAIN-(\d{4})-(\d{2})\Z")


def sha1(data):
    return "sha1:"+base64.b32encode(hashlib.sha1(data).digest()).decode()


def selected_headers(raw, allowed):
    out={}
    for line in raw.split(b"\r\n")[1:]:
        key,sep,val=line.partition(b":")
        if not sep:
            raise ValueError("unparsed header")
        key=key.decode("ascii").lower()
        if key in allowed:
            if key in out:
                raise ValueError("duplicate evidentiary header")
            out[key]=val.strip().decode("latin-1")
    return out


def assess(compressed, *, expected_sha256, release, expected_target, expected_capture_at, index_truncated=None):
    if not SHA256.fullmatch(expected_sha256) or len(compressed)>LIMIT or hashlib.sha256(compressed).hexdigest()!=expected_sha256:
        raise ValueError("compressed capture integrity mismatch")
    match=RELEASE.fullmatch(release)
    if not match or not 1<=int(match[2])<=53:
        raise ValueError("invalid pinned crawl release")
    if index_truncated is not None and type(index_truncated) is not bool:
        raise ValueError("index truncation status must be true, false or unknown")
    with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as stream:
        raw=stream.read(LIMIT+1)
    if len(raw)>LIMIT:
        raise ValueError("decompressed record above bound")
    warc,sep,rest=raw.partition(b"\r\n\r\n")
    if not sep or not warc.startswith((b"WARC/1.0\r\n",b"WARC/1.1\r\n")):
        raise ValueError("unsupported record envelope")
    h=selected_headers(warc,{"warc-type","warc-target-uri","warc-date","content-length","warc-block-digest","warc-payload-digest","warc-truncated","warc-segment-number","warc-segment-total-length"})
    if h.get("warc-type")!="response" or h.get("warc-target-uri")!=expected_target or h.get("warc-date")!=expected_capture_at:
        raise ValueError("record identity or record type mismatch")
    d=datetime.fromisoformat(expected_capture_at.replace("Z","+00:00"))
    if d.utcoffset() is None or d.utcoffset().total_seconds()!=0:
        raise ValueError("UTC capture time required")
    if not h.get("content-length","").isdigit():
        raise ValueError("missing WARC content length")
    size=int(h["content-length"])
    block,tail=rest[:size],rest[size:]
    if len(block)!=size or tail!=b"\r\n\r\n" or not DIGEST.fullmatch(h.get("warc-block-digest","")) or sha1(block)!=h["warc-block-digest"]:
        raise ValueError("WARC block digest/boundary mismatch")
    http,sep,body=block.partition(b"\r\n\r\n")
    status=re.match(rb"HTTP/1\.[01] (\d{3})(?: |\r|$)",http)
    if not sep or not status:
        raise ValueError("unsupported HTTP envelope")
    hh=selected_headers(http,{"content-type","content-length","transfer-encoding","content-encoding"})
    # This narrow adapter supports decoded, non-chunked payloads. Other records
    # require a separately validated decoder; do not treat them as absence.
    if hh.get("transfer-encoding") or hh.get("content-encoding"):
        raise ValueError("unsupported HTTP transfer/content encoding")
    if "content-length" in hh and (not hh["content-length"].isdigit() or int(hh["content-length"])!=len(body)):
        raise ValueError("HTTP captured payload length mismatch")
    if not DIGEST.fullmatch(h.get("warc-payload-digest","")) or sha1(body)!=h["warc-payload-digest"]:
        raise ValueError("payload digest mismatch")
    cap=CAP_NEW if (int(match[1]),int(match[2]))>=(2025,13) else CAP_OLD
    marker=h.get("warc-truncated")
    # Any explicit marker, even unknown extension value, blocks completeness.
    if marker is not None or index_truncated is True:
        completeness="archive_incomplete"
    elif "warc-segment-number" in h or "warc-segment-total-length" in h or len(body)>=cap:
        completeness="suspected_incomplete"
    else:
        completeness="unknown_origin_completeness"
    return {"capture_sha256":expected_sha256,"capture_time":expected_capture_at,
            "payload_sha256":hashlib.sha256(body).hexdigest(),"payload_bytes":len(body),
            "warc_block_digest_verified":True,"warc_payload_digest_verified":True,
            "archived_http_status":int(status[1]),"mime_type":hh.get("content-type","").split(";")[0].lower(),
            "archive_release":release,"archive_capture_limit":cap,
            "archive_boundary_status":completeness,
            "warc_truncation_marker_present":marker is not None,"index_truncated":index_truncated,
            "absence_attribution_allowed":False,"field_completeness_established":False}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record",required=True);p.add_argument("--sha256",required=True);p.add_argument("--release",required=True)
    p.add_argument("--target",required=True);p.add_argument("--capture-at",required=True)
    a=p.parse_args()
    print(json.dumps(assess(Path(a.record).read_bytes(),expected_sha256=a.sha256,release=a.release,expected_target=a.target,expected_capture_at=a.capture_at),indent=2))
