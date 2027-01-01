"""Fixed 477-title public SQuAD-derived cohort. No credentials in files or logs."""
import argparse, concurrent.futures, datetime as dt, hashlib, json, os, re, sys, threading, time
from pathlib import Path
from urllib import error, parse, request
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"wikimedia-live-pilot"))
import pilot
PANEL_SHA="e30f4f5abd26ccd3081aef96b23b12dad12c85a4fecdec03a01fa7f26861e724"
MAX_REQUESTS=954
STEP=.21 # < 5 request starts / sec, under documented free limit of 10.
TOKEN_LIMIT=12*1024*1024
CONSTRAINT=re.compile(r"\b(?:not|unless|except|only|before|after|at least|at most|more than|less than|without)\b")
class Halted(Exception): pass
class Limit:
    def __init__(self):
        self.lock=threading.Lock();self.last=0;self.count=0;self.stop=threading.Event()
    def acquire(self):
        with self.lock:
            if self.stop.is_set() or self.count>=MAX_REQUESTS: raise Halted
            delay=STEP-(time.monotonic()-self.last)
            if delay>0: time.sleep(delay)
            if self.stop.is_set(): raise Halted
            self.last=time.monotonic();self.count+=1
class Reader(pilot.CitationReader):
    def __init__(self):
        super().__init__();self.dois=set()
    def handle_starttag(self,tag,attrs):
        super().handle_starttag(tag,attrs)
        if self.citation is not None and tag=="a":
            href=dict(attrs).get("href","")
            if href.startswith("//"): href="https:"+href
            u=parse.urlparse(href)
            if u.hostname in ("doi.org","dx.doi.org"):
                doi=parse.unquote(u.path.lstrip("/")).casefold().rstrip(".,;")
                if re.fullmatch(r"10\.\d{4,9}/\S{1,160}",doi): self.dois.add(doi)
def has_span(s,anchor):
    return (" "+anchor+" ") in (" "+s+" ")
def measured(title,a,b,anchors):
    comp=pilot.compare(title,a,b)
    if comp.get("status")!="same_revision": return comp
    reader=Reader();reader.feed(a["article_body"]["html"]);reader.close()
    html_text=pilot.normalize(" ".join(reader.text))
    raw_parts={k:b.get(k) for k in ("abstract",)+pilot.CONTENT_FIELDS}
    leaves=pilot.norm_leaves(raw_parts)
    flat=" ".join(leaves)
    # A match anywhere is a retention signal, not proof of answer equivalence.
    counts={k:0 for k in ("selected","html_present","structured_same_leaf","structured_any_contiguous","structured_all_tokens","numeric_html_present","numeric_structured_contiguous","constraint_html_present","constraint_structured_contiguous")}
    vocab=set(flat.split())
    for anchor in anchors:
        counts["selected"]+=1
        if not has_span(html_text,anchor): continue
        counts["html_present"]+=1
        same=any(has_span(x,anchor) for x in leaves)
        contiguous=same or has_span(flat,anchor)
        counts["structured_same_leaf"]+=int(same)
        counts["structured_any_contiguous"]+=int(contiguous)
        counts["structured_all_tokens"]+=int(set(anchor.split())<=vocab)
        numeric=bool(re.search(r"\d",anchor));condition=bool(CONSTRAINT.search(anchor))
        if numeric:
            counts["numeric_html_present"]+=1;counts["numeric_structured_contiguous"]+=int(contiguous)
        if condition:
            counts["constraint_html_present"]+=1;counts["constraint_structured_contiguous"]+=int(contiguous)
    # Look across all decoded field values, not only the references array.
    haystack=parse.unquote(" ".join(pilot.walk(raw_parts))).casefold()
    comp["doi_links_in_html_citations"]=len(reader.dois)
    comp["doi_identifiers_found_in_structured"]=sum(bool(re.search(re.escape(x)+r"(?![\w/.-])",haystack)) for x in reader.dois)
    comp["anchors"]=counts
    return comp
def get(title,route,fields,token,lim):
    lim.acquire()
    payload=json.dumps({"filters":[{"field":"is_part_of.identifier","value":"enwiki"}],"fields":list(fields)}).encode()
    req=request.Request(pilot.HOST+"/v2/"+route+"/"+parse.quote(title,safe=""),data=payload,method="POST",
                        headers={"Authorization":"Bearer "+token,"Content-Type":"application/json","Accept":"application/json","User-Agent":"NGBSE20.3 research comparison (https://github.com/E-AI-MODEL/NGBSE20.3)"})
    now=time.monotonic()
    try:
        # Distinct opener per request, reject every redirect and never forward bearer tokens.
        with request.build_opener(pilot.NoRedirect()).open(req,timeout=25) as resp:
            raw=resp.read(TOKEN_LIMIT+1)
            meta={"http":resp.status,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
                  "time_utc":dt.datetime.now(dt.timezone.utc).isoformat(),"seconds":round(time.monotonic()-now,3)}
    except error.HTTPError as e:
        if e.code in (401,403,429): lim.stop.set()
        return None,{"http":e.code,"status":"http_error"}
    except (OSError,error.URLError):
        return None,{"status":"network_error"}
    if len(raw)>TOKEN_LIMIT: return None,meta|{"status":"body_limit"}
    try: data=json.loads(raw)
    except (ValueError,UnicodeError): return None,meta|{"status":"invalid_json"}
    if not isinstance(data,list) or len(data)!=1 or not isinstance(data[0],dict): return None,meta|{"status":"expected_one_article"}
    return data[0],meta
def task(entry,token,lim):
    title=entry["title"]
    row={"title":title,"split":entry["split"]}
    try:
        a,am=get(title,"articles",pilot.FIELDS+("article_body.html",),token,lim);row["article"]=am
        if a is None: return row|{"status":"article_unavailable"}
        b,bm=get(title,"structured-contents",pilot.FIELDS+pilot.CONTENT_FIELDS,token,lim);row["structured"]=bm
        if b is None: return row|{"status":"structured_unavailable"}
        comp=measured(title,a,b,entry["anchors"]);return row|{"status":comp["status"],"comparison":comp}
    except Halted: return row|{"status":"halted"}
    except Exception: return row|{"status":"comparison_unavailable"}
def summarize(rows,req_count,seconds):
    from collections import Counter
    statuses=Counter(r["status"] for r in rows)
    valid=[r["comparison"] for r in rows if r["status"]=="same_revision"]
    mkeys=("html_cite_elements","html_distinct_cite_strings","exact_normalized_cite_strings_in_structured","doi_links_in_html_citations","doi_identifiers_found_in_structured")
    total={k:sum(r[k] for r in valid) for k in mkeys}
    anchor_keys=("selected","html_present","structured_same_leaf","structured_any_contiguous","structured_all_tokens","numeric_html_present","numeric_structured_contiguous","constraint_html_present","constraint_structured_contiguous")
    anchors={k:sum(r["anchors"][k] for r in valid) for k in anchor_keys}
    total["articles_with_cite_strings_not_exactly_matched"]=sum(r["exact_normalized_cite_strings_in_structured"]<r["html_distinct_cite_strings"] for r in valid)
    total["articles_with_doi_identifier_not_located"]=sum(r["doi_identifiers_found_in_structured"]<r["doi_links_in_html_citations"] for r in valid)
    total["articles_with_anchor_not_contiguous"]=sum(r["anchors"]["structured_any_contiguous"]<r["anchors"]["html_present"] for r in valid)
    return {"format":"ngbse-wme-batch-v1","requested_titles":477,"rows_reported":len(rows),"attempted_titles":sum("article" in r for r in rows),"requests":req_count,"wall_seconds":round(seconds,3),"attempted_articles_per_minute":round(60*sum("article" in r for r in rows)/seconds,2) if seconds else None,"exact_pairs_per_minute":round(60*len(valid)/seconds,2) if seconds else None,"statuses":dict(statuses),"citation_and_doi":total,"anchors":anchors,"panel_sha256":PANEL_SHA}
def main():
    p=argparse.ArgumentParser();p.add_argument("--panel",required=True);a=p.parse_args()
    raw=Path(a.panel).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PANEL_SHA: raise ValueError("panel_hash_mismatch")
    panel=json.loads(raw)
    assert len(panel)==477 and len({p["title"] for p in panel})==477
    token=os.environ.pop("WME_ACCESS_TOKEN","")
    if not token: print('NGBSE_WME_BATCH_SUMMARY {"status":"secret_missing"}',flush=True);return 2
    lim=Limit();rows=[];start=time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futures=[pool.submit(task,p,token,lim) for p in panel]
        for fut in concurrent.futures.as_completed(futures):
            row=fut.result(); rows.append(row)
            print("NGBSE_WME_BATCH_ROW "+json.dumps(row,ensure_ascii=True,separators=(",",":")),flush=True)
    s=summarize(rows,lim.count,time.monotonic()-start)
    s["authorization_or_rate_stop"]=lim.stop.is_set()
    print("NGBSE_WME_BATCH_SUMMARY "+json.dumps(s,ensure_ascii=True,separators=(",",":")),flush=True)
    return 0 if s["statuses"].get("same_revision",0)>0 and not lim.stop.is_set() else 3
if __name__=="__main__":
    try: raise SystemExit(main())
    except Exception:
        print('NGBSE_WME_BATCH_SUMMARY {"status":"internal_error"}',flush=True)
        raise SystemExit(4)
