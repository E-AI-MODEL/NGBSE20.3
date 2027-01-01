"""Follow-up to 477-title measurement: distinguish identifier loss from work loss.
Official read-only source pairs, fixed cohort; do not emit source text or credentials.
"""
import argparse, hashlib, html, json, os, re, sys, time
from html.parser import HTMLParser
from pathlib import Path
from urllib import parse
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"wikimedia-batch-001")) 
# The offline test harness can use the sibling checkout with the same code.
sys.path.insert(0,str(HERE.parent/"wikimedia-live-pilot"))
import pilot
import batch
PANEL={
"Education": ("high_gap",9252,1393560108),
"Political philosophy": ("high_gap",23040,1393569015),
"Economic inequality": ("high_gap",370432,1393817648),
"Communication": ("high_gap",5177,1392646064),
"Memory": ("high_gap",31217535,1391614866),
"Bacteria": ("control",9028799,1385548356),
"Immune system": ("control",14958,1393423678),
"Biodiversity": ("control",45086,1392697974),
"Elizabeth II": ("anchor_gap",12153654,1394023400),
"Estonia": ("anchor_gap",28222445,1392607748),
}
def normalized(s): return pilot.normalize(s)
def contains(t,phrase): return bool(phrase) and " "+phrase+" " in " "+t+" "
def decoded(s):
    for _ in range(2): s=parse.unquote(html.unescape(s))
    return s.casefold()
def doi_of(href):
    if href.startswith("//"):href="https:"+href
    try:u=parse.urlparse(href);host=u.hostname
    except ValueError:return None
    if host not in ("doi.org","dx.doi.org"):return None
    val=decoded(u.path.lstrip("/")).rstrip(".,;")
    return val if re.fullmatch(r"10\.\d{4,9}/\S{1,160}",val) else None
def doi_located(doi,leaves):
    # A full DOI must end at string end or a delimiter, not a suffix extension.
    pat=re.compile(re.escape(doi)+r"(?=$|[\s\"'<>;,:!?&#\[\]{}()]|\.(?=$|\s|[\"'<>]))")
    return any(pat.search(decoded(x)) for x in leaves)
def other_id(href):
    try:u=parse.urlparse(href if not href.startswith("//") else "https:"+href);host=u.hostname or "";p=decoded(u.path)
    except ValueError:return None
    if host=="pubmed.ncbi.nlm.nih.gov" and (m:=re.fullmatch(r"/(\d{5,10})/?",p)):return "pmid:"+m[1]
    if (host in ("www.ncbi.nlm.nih.gov","ncbi.nlm.nih.gov","pmc.ncbi.nlm.nih.gov")) and (m:=re.search(r"/articles/(pmc\d+)",p)):return "pmc:"+m[1]
    if host in ("arxiv.org","www.arxiv.org") and (m:=re.match(r"/abs/([\w./-]+)",p)):return "arxiv:"+m[1]
    if ("wikipedia.org" in host or not host) and (m:=re.search(r"special:booksources/([0-9x-]+)",p)):return "isbn:"+re.sub("-","",m[1])
    return None
def alt_located(key,leaves):
    kind,v=key.split(":",1)
    for leaf in leaves:
        ds=decoded(leaf); n=normalized(leaf)
        if kind=="pmid" and (re.search(r"pubmed\.ncbi\.nlm\.nih\.gov/"+re.escape(v)+r"(?!\d)",ds) or contains(n,"pmid "+v)):return True
        if kind=="pmc" and (contains(n,v) or contains(n,"pmc "+v[3:])):return True
        if kind=="arxiv" and (re.search(r"arxiv\.org/abs/"+re.escape(v)+r"(?![\w./-])",ds) or contains(n,"arxiv "+normalized(v))):return True
        if kind=="isbn":
            for m in re.finditer(r"(?:isbn\s*(?:13)?\s*[:=]?\s*|booksources/)([\d x-]{10,24})",ds):
                if re.sub(r"[^\dx]","",m[1])==v:return True
    return False
class Reader(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.skip=0; self.current=None; self.last=None; self.cites=[];self.by_about={}
    def handle_starttag(self,tag,attrs):
        at=dict(attrs)
        if tag in ("script","style"):self.skip+=1
        if self.skip:return
        if tag=="cite":
            self.current={"parts":[],"doi":set(),"alt":set(),"coins":{},"about":at.get("about")}
        if tag=="a" and self.current:
            href=at.get("href","") or ""
            d=doi_of(href); alt=other_id(href)
            if d:self.current["doi"].add(d)
            if alt:self.current["alt"].add(alt)
        if tag=="span" and "Z3988" in (at.get("class") or "").split():
            val=at.get("title","") or ""
            if "ctx_ver=" not in val:return
            candidate=self.current or self.by_about.get(at.get("about")) or (self.last if not at.get("about") else None)
            if candidate is not None:
                candidate["coins"]=parse.parse_qs(val,keep_blank_values=False)
    def handle_endtag(self,tag):
        if tag in ("script","style") and self.skip:self.skip-=1;return
        if self.skip:return
        if tag=="cite" and self.current is not None:
            c=self.current; self.current=None;self.cites.append(c);self.last=c
            if c["about"]:self.by_about[c["about"]]=c
    def handle_data(self,data):
        if not self.skip and self.current is not None:self.current["parts"].append(data)
def coin(c):
    m=c["coins"]
    def val(*names):
        return next((m[k][0] for k in names if m.get(k)),"")
    title=normalized(val("rft.atitle","rft.btitle","rft.title"))
    author=normalized(val("rft.aulast","rft.au"))
    year=re.search(r"\b(?:1[5-9]\d{2}|20\d{2})\b",val("rft.date"))
    cite=normalized(" ".join(c["parts"]))
    # Short titles are too ambiguous for a bibliographic identity match on their own.
    return {"title":title if len(title.split())>=4 and len(title)>=20 else "",
            "author":author,"year":year.group() if year else "","citation":cite,
            "alternates":c["alt"]}
def units(obj):
    out=[]
    def walk_part(x):
        if isinstance(x,list):
            for v in x:walk_part(v)
        elif isinstance(x,dict):
            if x.get("type") in ("list_item","paragraph","definition","field","table_cell","row") and not any(isinstance(v,dict) and v.get("type") in ("section","list","ordered_list") for v in x.get("has_parts",[]) or []):
                out.append(normalized(" ".join(pilot.walk(x))))
            for v in x.values():
                if isinstance(v,(dict,list)):walk_part(v)
    for ref in obj.get("references") or []:
        if isinstance(ref,dict):out.append(normalized(" ".join(pilot.walk(ref))))
    for k in ("sections","infoboxes","tables"):walk_part(obj.get(k))
    return [s for s in out if s]
def match_work(candidates,raw_leaves,unit_texts):
    flat=normalized(" ".join(raw_leaves))
    # Strong same-object title, author, year or exact substantial cite record.
    for c in candidates:
        title,author,year,cite=c["title"],c["author"],c["year"],c["citation"]
        if title and author and year and any(contains(u,title) and contains(u,author) and contains(u,year) for u in unit_texts):
            return "source_supported_title_author_year"
        if len(cite.split())>=9 and any(contains(u,cite) for u in unit_texts):
            return "source_supported_exact_cite"
        if any(alt_located(k,raw_leaves) for k in c["alternates"]):
            return "source_supported_alternate_identifier"
    if any(c["title"] and contains(flat,c["title"]) for c in candidates):return "title_located_only"
    if any(c["title"] and c["author"] and c["year"] for c in candidates):return "bibliographic_keys_not_located"
    return "insufficient_bibliographic_metadata"
def measure(title,a,b,anchors=None):
    original=batch.measured(title,a,b,anchors or [])
    if original["status"]!="same_revision":return original
    parser=Reader();parser.feed(a["article_body"]["html"]);parser.close()
    grouped={}
    for c in parser.cites:
        for doi in c["doi"]:grouped.setdefault(doi,[]).append(coin(c))
    parts={k:b.get(k) for k in ("abstract",)+pilot.CONTENT_FIELDS}
    leaves=list(pilot.walk(parts)); u=units(parts)
    # Count the same rendered DOI link population as the prior batch and refuse if parser disagreement.
    baseline=batch.Reader();baseline.feed(a["article_body"]["html"]);baseline.close()
    if set(grouped)!=baseline.dois:
        return {"title":title,"status":"doi_parser_disagreement","article_identity":original["article_identity"],"baseline_count":len(baseline.dois),"alternate_count":len(grouped)}
    from collections import Counter
    counts=Counter(); details=[]
    for doi,cs in sorted(grouped.items()):
        status="doi_retained_canonical" if doi_located(doi,leaves) else match_work(cs,leaves,u)
        counts[status]+=1
        if status!="doi_retained_canonical":
            titles=sorted({hashlib.sha256(c["title"].encode()).hexdigest() for c in cs if c["title"]})
            details.append({"doi":doi,"classification":status,"title_key_sha256":titles,"author_year_metadata_available":any(c["author"] and c["year"] for c in cs)})
    assert sum(counts.values())==len(grouped)
    return original|{"doi_source_audit":{"doi_count":len(grouped),"counts":dict(counts),"unlocated_doi_details":details,"bibliographic_unit_count":len(u)}}
def main():
    p=argparse.ArgumentParser();p.add_argument("--panel",required=True);a=p.parse_args()
    raw=Path(a.panel).read_bytes();assert hashlib.sha256(raw).hexdigest()==batch.PANEL_SHA
    panel={v["title"]:v["anchors"] for v in json.loads(raw)}
    assert all(t in panel for t in PANEL)
    token=os.environ.pop("WME_ACCESS_TOKEN","");assert token
    lim=batch.Limit(); rows=[]; start=time.monotonic()
    for title,(group,page,revision) in PANEL.items():
        row={"title":title,"group":group,"expected_page":page,"expected_revision":revision}
        try:
            a,am=batch.get(title,"articles",pilot.FIELDS+("article_body.html",),token,lim);row["article"]=am
            if a is None: row["status"]="article_unavailable"
            else:
                b,bm=batch.get(title,"structured-contents",pilot.FIELDS+pilot.CONTENT_FIELDS,token,lim);row["structured"]=bm
                if b is None:row["status"]="structured_unavailable"
                else:
                    comp=measure(title,a,b,panel[title]);row["comparison"]=comp;row["status"]=comp["status"]
                    row["matches_batch_revision"]=comp.get("article_identity")==["enwiki",page,revision]
        except batch.Halted:row["status"]="halted"
        except Exception:row["status"]="comparison_unavailable"
        rows.append(row)
        print("NGBSE_WME_AUDIT_ROW "+json.dumps(row,ensure_ascii=True,separators=(",",":")),flush=True)
        if lim.stop.is_set():break
    from collections import Counter
    status=Counter(r["status"] for r in rows); groups={}
    for r in rows:
        if r["status"]!="same_revision":continue
        k=r["group"];x=groups.setdefault(k,{"pairs":0,"same_as_batch":0,"doi_count":0,"counts":Counter()})
        x["pairs"]+=1;x["same_as_batch"]+=int(r["matches_batch_revision"]);x["doi_count"]+=r["comparison"]["doi_source_audit"]["doi_count"];x["counts"].update(r["comparison"]["doi_source_audit"]["counts"])
    print("NGBSE_WME_AUDIT_SUMMARY "+json.dumps({"rows":len(rows),"requests":lim.count,"seconds":round(time.monotonic()-start,3),"statuses":dict(status),"groups":groups,"authorization_or_rate_stop":lim.stop.is_set()},separators=(",",":")),flush=True)
    return 0 if status["same_revision"] and not lim.stop.is_set() else 3
if __name__=="__main__":
    try:raise SystemExit(main())
    except Exception:
        print('NGBSE_WME_AUDIT_SUMMARY {"status":"internal_error"}',flush=True)
        raise SystemExit(4)
