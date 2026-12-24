"""Audit the archived llms representation size unit without emitting raw content."""
from __future__ import annotations
import collections,hashlib,io,json,statistics,tarfile,zipfile
from pathlib import Path
import argparse

ORIGINAL_SHA="cbd483da49edcc989518aabcfbb2f33828e82ff01eb64792a9a8db206da39d3b"
def sha(raw):return hashlib.sha256(raw).hexdigest()

def measure(raw,reported):
    # The archived parser uses UTF-8 replacement, without stripping BOM.
    # Reject invalid UTF-8 separately rather than hiding decoding errors.
    text=raw.decode("utf-8")
    return {"octets":len(raw),"codepoints":len(text),"reported":reported,
            "reported_equals_octets":len(raw)==reported,
            "reported_equals_codepoints":len(text)==reported,
            "bom":text.startswith("\ufeff")}

def audit(path):
    if sha(Path(path).read_bytes())!=ORIGINAL_SHA:raise ValueError("unapproved archive revision")
    counts={};paired=collections.Counter()
    with zipfile.ZipFile(path) as z,tarfile.open(fileobj=io.BytesIO(z.read("download/evidence/captures-core.tar.gz")),mode="r:gz") as a:
        if z.testzip() is not None:raise ValueError("archive CRC")
        sources=json.loads(z.read("download/sources.json"))["sources"]
        manifest=json.loads(z.read("download/evidence/captures-manifest.json"))["files"]
        members={m.name:m for m in a.getmembers() if m.isfile()}
        if len(members)!=240 or len(sources)!=266:raise ValueError("unexpected archive shape")
        vals={k:[] for k in ("llms_txt","llms_full_txt")}
        pair_reported=[]
        items={k:collections.Counter() for k in vals}
        for row in sources:
            states={}
            for key,base in (("llms_txt","llms.txt"),("llms_full_txt","llms-full.txt")):
                c=items[key];x=row[key]
                if x["status"]!="observed":continue
                c["reported_observed"]+=1
                name=row["domain"]+"/"+base
                if name not in manifest or manifest[name]["sha256"]!=x["sha256"]:raise ValueError("manifest hash mismatch")
                if name not in members:
                    c["body_not_bundled"]+=1;states[key]="missing";continue
                raw=a.extractfile(members[name]).read()
                if sha(raw)!=x["sha256"] or len(raw)!=manifest[name]["size"]:raise ValueError("body hash or size mismatch")
                states[key]="verified";c["body_verified"]+=1
                try: m=measure(raw,x["chars"])
                except UnicodeError:
                    c["invalid_utf8"]+=1;continue
                vals[key].append(m);c["utf8"]+=1
                for field in ("reported_equals_octets","reported_equals_codepoints","bom"):
                    c[field]+=int(m[field])
                c["octets_total"]+=m["octets"];c["codepoints_total"]+=m["codepoints"]
                c["reported_total"]+=m["reported"]
                if key=="llms_full_txt":
                    c["crossed_300000_threshold"]+=int(m["codepoints"]<=300000<m["reported"])
            if row["llms_txt"]["status"]=="observed" and row["llms_full_txt"]["status"]=="observed":
                paired[states["llms_txt"]+"/"+states["llms_full_txt"]]+=1
                pair_reported.append(row["llms_full_txt"]["chars"])
        code=z.read("download/reproduction/lw_pipeline.py")
        analysis=z.read("download/reproduction/lw_analyze.py")
        if b'd["llms_full_chars"] = len(dfl.body)' not in code or b'"chars": v.get("llms_full_chars")' not in analysis:
            raise ValueError("producer/export unit evidence absent")
        for key in vals:
            counts[key]=dict(items[key])|{"verified_median_codepoints":statistics.median(m["codepoints"] for m in vals[key]),"verified_max_codepoints":max(m["codepoints"] for m in vals[key])}
        archived_llms_sizes=[r["llms_txt"]["chars"] for r in sources if r["llms_txt"]["status"]=="observed"]
        return {"original_archive_sha256":ORIGINAL_SHA,"scope":"previously acquired archive repair, no additional field domains",
                "sources_json_sha256":sha(z.read("download/sources.json")),"producer_sha256":sha(code),"exporter_sha256":sha(analysis),
                "producer_locator":"download/reproduction/lw_pipeline.py:306","exporter_locator":"download/reproduction/lw_analyze.py:95",
                "counts":counts,"co_observed_pairs":dict(paired),"reported_llms_median_codepoints":statistics.median(archived_llms_sizes),
                "reported_llms_max_codepoints":max(archived_llms_sizes),"paired_full_reported_median_octets":statistics.median(pair_reported),
                "paired_full_reported_max_octets":max(pair_reported),
                "correction":"llms_full_txt.chars is an octet count as implemented, not characters; missing archive bodies cannot establish corrected character counts. Reissue those sizes as reported octets only. No causal security claim."}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("archive");a=p.parse_args();print(json.dumps(audit(a.archive),indent=2))
