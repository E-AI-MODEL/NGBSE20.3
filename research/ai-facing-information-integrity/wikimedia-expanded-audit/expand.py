"""Balanced DOI follow-up on every prior gap and matched controls.
Only fixed, reviewed public titles; exact same-revision comparisons; no raw output.
"""
import argparse, concurrent.futures, difflib, hashlib, json, os, re, sys, time
from pathlib import Path
from collections import Counter
HERE=Path(__file__).resolve().parent
for d in ("wikimedia-live-pilot","wikimedia-batch-001","wikimedia-source-audit"):sys.path.insert(0,str(HERE.parent/d))
import pilot,batch,audit
PANEL_SHA="e90cea420a4dc0d90763aba2f788839d4702228c12f7438124ced1ff2c08b5d6"
MAX_REQUESTS=584
STOP={"a","an","the","of","in","and","for","on","to","by","with","from","as","at","is","are","be"}
UNSUPPORTED={"bibliographic_keys_not_located","insufficient_bibliographic_metadata","title_located_only"}
def norm(s):return audit.normalized(s)
def contains(t,phrase):return audit.contains(t,phrase)
def plain_wikitext(s):
    if not isinstance(s,str) or len(s)>1000 or "{{" in s:return ""
    s=re.sub(r"\[\[(?:[^|\]]+\|)?([^\]]+)\]\]",r"\1",s)
    s=re.sub(r"<[^>]{1,100}>"," ",s)
    return norm(s)
def template_metadata(data):
    try:d=json.loads(data)
    except (ValueError,TypeError):return []
    found=[]
    for part in d.get("parts",[]) if isinstance(d,dict) else []:
        if not isinstance(part,dict):continue
        t=part.get("template") or {}
        name=str((t.get("target") or {}).get("wt","")).strip().casefold().replace("_"," ")
        if not (name.startswith("cite ") or name=="citation"):continue
        p=t.get("params") or {}
        def get(*names):
            for k in names:
                if isinstance(p.get(k),dict) and p[k].get("wt"):return p[k]["wt"]
            return ""
        title=plain_wikitext(get("chapter","title"))
        author=plain_wikitext(get("last","last1","surname","author","author1"))
        date=str(get("year","date"));year=re.search(r"\b(?:1[5-9]\d{2}|20\d{2})\b",date)
        if len(title.split())>=4 and len(title)>=20:
            found.append({"title":title,"author":author,"year":year.group() if year else "","citation":"","alternates":set(),"origin":"template"})
    return found
class MetadataReader(audit.Reader):
    def __init__(self):
        super().__init__();self.templates={}
    def handle_starttag(self,tag,attrs):
        at=dict(attrs);about=at.get("about");dm=at.get("data-mw")
        if about and isinstance(dm,str) and len(dm)<=50000:
            vals=template_metadata(dm)
            if vals:self.templates.setdefault(about,[]).extend(vals)
        super().handle_starttag(tag,attrs)
def doi_in_joined(doi,decoded):
    pat=re.compile(re.escape(doi)+r"(?=$|[\s\"'<>;,:!?&#\[\]{}()]|\.(?=$|\s|[\"'<>]))")
    return bool(pat.search(decoded))
def candidate_class(candidates,raw_leaves,units,flat,alt_cache):
    for c in candidates:
        title,author,year,cite=c["title"],c["author"],c["year"],c["citation"]
        if title and author and year and any(contains(u,title) and contains(u,author) and contains(u,year) for u in units):return "source_supported_title_author_year"
        if len(cite.split())>=9 and any(contains(u,cite) for u in units):return "source_supported_exact_cite"
        for key in c["alternates"]:
            if key not in alt_cache:alt_cache[key]=audit.alt_located(key,raw_leaves)
            if alt_cache[key]:return "source_supported_alternate_identifier"
    if any(c["title"] and contains(flat,c["title"]) for c in candidates):return "title_located_only"
    if any(c["title"] and c["author"] and c["year"] for c in candidates):return "bibliographic_keys_not_located"
    return "insufficient_bibliographic_metadata"
def fuzzy_title_match(c,unit):
    title=c["title"].split()
    if len(title)<6 or len(set(title)-STOP)<5 or len(title)>70 or not c["author"] or not c["year"]:return False
    if not contains(unit,c["author"]) or not contains(unit,c["year"]):return False
    words=unit.split()
    if len(words)>500:return False
    # Require ≥90% of ordered exact title tokens in a narrowly bounded unit.
    matcher=difflib.SequenceMatcher(None,title,words,autojunk=False)
    matches=sum(b.size for b in matcher.get_matching_blocks())
    matched_info=set()
    for b in matcher.get_matching_blocks():matched_info.update(title[b.a:b.a+b.size])
    return matches/len(title)>=.90 and len(matched_info-STOP)>=5
def classify(cs,ts,raw_leaves,unit_texts,flat,alt_cache):
    first=candidate_class(cs,raw_leaves,unit_texts,flat,alt_cache)
    # Template candidates are independent explicit metadata; do not combine title from one with author from another.
    enhanced=candidate_class(cs+ts,raw_leaves,unit_texts,flat,alt_cache)
    if enhanced in UNSUPPORTED:
        for c in cs+ts:
            if any(fuzzy_title_match(c,u) for u in unit_texts):
                enhanced="fuzzy_title_author_year_candidate";break
    return first,enhanced
def eligible(title,a,s):
    if a.get("name")!=title or s.get("name")!=title:return "title_mismatch"
    if pilot.identity(a)!=pilot.identity(s) or not a.get("date_modified") or a["date_modified"]!=s.get("date_modified"):return "revision_mismatch"
    if not pilot.licensed(a) or not pilot.licensed(s):return "license_unverified"
    if not isinstance(a.get("article_body",{}).get("html"),str) or not a["article_body"]["html"].strip() or not isinstance(s.get("sections"),list) or not s["sections"]:return "missing_body"
    return "same_revision"
def measure(entry,a,b):
    title=entry["title"];status=eligible(title,a,b)
    if status!="same_revision":return {"status":status}
    identity=list(pilot.identity(a))
    parser=MetadataReader();parser.feed(a["article_body"]["html"]);parser.close()
    grouped={}
    for c in parser.cites:
        cs=audit.coin(c); ts=parser.templates.get(c.get("about"),[])
        for doi in c["doi"]:
            target=grouped.setdefault(doi,([],[]));target[0].append(cs);target[1].extend(ts)
    baseline=batch.Reader();baseline.feed(a["article_body"]["html"]);baseline.close()
    if set(grouped)!=baseline.dois:return {"status":"doi_parser_disagreement","prior_reader":len(baseline.dois),"new_reader":len(grouped),"identity":identity}
    parts={k:b.get(k) for k in ("abstract",)+pilot.CONTENT_FIELDS}
    leaves=list(pilot.walk(parts)); decoded="\n".join(audit.decoded(l) for l in leaves)
    units=audit.units(parts);flat=norm(" ".join(leaves))
    strict,enhanced=Counter(),Counter();details=[];changes=Counter();alts={}
    for doi,(cs,ts) in sorted(grouped.items()):
        if doi_in_joined(doi,decoded):
            strict["doi_retained_canonical"]+=1;enhanced["doi_retained_canonical"]+=1;continue
        old,new=classify(cs,ts,leaves,units,flat,alts)
        strict[old]+=1;enhanced[new]+=1
        if old!=new:changes[old+" -> "+new]+=1
        details.append({"doi":doi,"strict":old,"enhanced":new,"coins_title_available":any(x["title"] for x in cs),"template_title_available":any(x["title"] for x in ts)})
    assert sum(strict.values())==sum(enhanced.values())==len(grouped)
    return {"status":"same_revision","identity":identity,"matches_prior_revision":identity==["enwiki",entry["page"],entry["revision"]],
        "revision_date":a["date_modified"],"doi_count":len(grouped),"strict":dict(strict),"enhanced":dict(enhanced),"changes":dict(changes),"unlocated":details,"bibliographic_unit_count":len(units)}
def task(entry,token,lim):
    row={k:entry[k] for k in ("title","group","pair_id","split","page","revision","prior_doi_count","prior_doi_retained")}
    try:
        a,am=batch.get(entry["title"],"articles",pilot.FIELDS+("article_body.html",),token,lim);row["article"]=am
        if a is None:return row|{"status":"article_unavailable"}
        b,bm=batch.get(entry["title"],"structured-contents",pilot.FIELDS+pilot.CONTENT_FIELDS,token,lim);row["structured"]=bm
        if b is None:return row|{"status":"structured_unavailable"}
        comp=measure(entry,a,b)
        return row|{"status":comp["status"],"comparison":comp}
    except batch.Halted:return row|{"status":"halted"}
    except Exception:return row|{"status":"comparison_unavailable"}
def summarize(rows,req_count,seconds):
    bygroup={}
    for r in rows:
        k=r["group"];x=bygroup.setdefault(k,{"status":Counter(),"exact_repeat_pairs":0,"new_revision_pairs":0,"doi_count":0,"strict":Counter(),"enhanced":Counter(),"changes":Counter(),"same_prior_doi_counts":0})
        x["status"][r["status"]]+=1
        if r["status"]!="same_revision":continue
        c=r["comparison"]
        if not c["matches_prior_revision"]:x["new_revision_pairs"]+=1;continue
        x["exact_repeat_pairs"]+=1;x["doi_count"]+=c["doi_count"]
        x["strict"].update(c["strict"]);x["enhanced"].update(c["enhanced"]);x["changes"].update(c["changes"])
        x["same_prior_doi_counts"]+=int(c["doi_count"]==r["prior_doi_count"] and c["strict"].get("doi_retained_canonical",0)==r["prior_doi_retained"])
    return {"format":"ngbse-wme-expanded-doi-v1","rows":len(rows),"requests":req_count,"wall_seconds":round(seconds,3),"groups":bygroup,"panel_sha256":PANEL_SHA}
def main():
    p=argparse.ArgumentParser();p.add_argument("--panel",required=True);a=p.parse_args()
    raw=Path(a.panel).read_bytes();assert hashlib.sha256(raw).hexdigest()==PANEL_SHA;panel=json.loads(raw)
    assert len(panel)==292 and len({r["title"] for r in panel})==292
    token=os.environ.pop("WME_ACCESS_TOKEN","");assert token
    batch.MAX_REQUESTS=MAX_REQUESTS
    lim=batch.Limit(); rows=[];start=time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futures=[pool.submit(task,e,token,lim) for e in panel]
        for fut in concurrent.futures.as_completed(futures):
            row=fut.result();rows.append(row)
            print("NGBSE_WME_EXPAND_ROW "+json.dumps(row,ensure_ascii=True,separators=(",",":")),flush=True)
    s=summarize(rows,lim.count,time.monotonic()-start);s["authorization_or_rate_stop"]=lim.stop.is_set()
    print("NGBSE_WME_EXPAND_SUMMARY "+json.dumps(s,separators=(",",":")),flush=True)
    return 0 if all(g["exact_repeat_pairs"]>0 for g in s["groups"].values()) and not lim.stop.is_set() else 3
if __name__=="__main__":
    try:raise SystemExit(main())
    except Exception:
        print('NGBSE_WME_EXPAND_SUMMARY {"status":"internal_error"}',flush=True)
        raise SystemExit(4)
