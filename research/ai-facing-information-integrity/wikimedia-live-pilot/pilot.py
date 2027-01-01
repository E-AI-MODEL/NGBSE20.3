"""Bounded same-revision Enterprise Article/Structured Contents comparison.

Only a fixed set of public titles and the official API host are permitted.
No raw article, editor information, response headers, or credentials are output.
"""
import datetime as dt
import hashlib
import html
from html.parser import HTMLParser
import json
import os
import re
import sys
import time
import unicodedata
from urllib import error, parse, request

HOST = "https://api.enterprise.wikimedia.com"
TITLES = ("1113 in Italy", "Bimetallic strip", "Rosa canina")
FIELDS = ("name", "identifier", "is_part_of.identifier", "version.identifier", "date_modified", "license", "abstract")
CONTENT_FIELDS = ("description", "sections", "infoboxes", "references", "tables")
MAX_BYTES = 12 * 1024 * 1024
HISTORICAL = (("Bloch",1986),("Falkenhausen",1989),("Horst",1980),("Hüls",1977))
BODY_ANCHORS = (("Florence", "Montecascioli"), ("Andrew of Gaeta",), ("Gregory of San Grisogono",))

class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

class CitationReader(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip = 0
        self.citation = None
        self.citations = []
        self.text = []
    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1
        if not self.skip and tag == "cite":
            self.citation = []
    def handle_endtag(self, tag):
        if tag in ("script", "style") and self.skip:
            self.skip -= 1
        elif tag == "cite" and self.citation is not None:
            v = normalize(" ".join(self.citation))
            if v:
                self.citations.append(v)
            self.citation = None
    def handle_data(self, data):
        if not self.skip:
            self.text.append(data)
            if self.citation is not None:
                self.citation.append(data)

def normalize(s):
    s = html.unescape(s)
    s = "".join(c for c in unicodedata.normalize("NFKD",s.casefold()) if not unicodedata.combining(c))
    return " ".join(re.findall(r"\w+", s))

def walk(x, depth=0):
    if depth > 64:
        raise ValueError("nesting_limit")
    if isinstance(x,str):
        if x.lstrip().startswith(("{","[")):
            try:
                j=json.loads(x)
            except ValueError:
                pass
            else:
                if isinstance(j,(dict,list)):
                    yield from walk(j,depth+1)
                    return
        yield x
    elif isinstance(x,dict):
        for v in x.values():
            yield from walk(v,depth+1)
    elif isinstance(x,list):
        for v in x:
            yield from walk(v,depth+1)

def norm_leaves(x):
    return [normalize(s) for s in walk(x) if s]

def identity(obj):
    project=obj.get("is_part_of",{}).get("identifier")
    page=obj.get("identifier")
    rev=obj.get("version",{}).get("identifier")
    if project!="enwiki" or type(page) is not int or page<=0 or type(rev) is not int or rev<=0:
        raise ValueError("identity_missing")
    return project,page,rev

def licensed(obj):
    return any(isinstance(i,dict) and str(i.get("identifier","")).upper() == "CC-BY-SA-4.0" for i in obj.get("license",[]))

def has_key(leaves, name, year):
    p=normalize(name)
    return any(p in v and str(year) in v.split() for v in leaves)

def compare(title, article, structured):
    out={"title":title}
    if article.get("name") != title or structured.get("name") != title:
        return out | {"status":"title_mismatch"}
    a,s=identity(article),identity(structured)
    out.update({"article_identity":list(a),"structured_identity":list(s)})
    if a!=s or not article.get("date_modified") or article.get("date_modified")!=structured.get("date_modified"):
        return out | {"status":"revision_mismatch"}
    out["revision_date"]=article["date_modified"]
    if not licensed(article) or not licensed(structured):
        return out | {"status":"license_unverified"}
    body=article.get("article_body",{}).get("html")
    sc=structured.get("sections")
    if not isinstance(body,str) or not body.strip() or not isinstance(sc,list) or not sc:
        return out | {"status":"missing_body"}
    parser=CitationReader()
    parser.feed(body)
    parser.close()
    visible=normalize(" ".join(parser.text))
    sc_content={k:structured.get(k) for k in ("abstract",)+CONTENT_FIELDS}
    leaves=norm_leaves(sc_content)
    flat=" ".join(leaves)
    unique=set(parser.citations)
    # Exact string match is an intentionally conservative lower bound, not a loss metric.
    out.update({"status":"same_revision","license":"CC-BY-SA-4.0",
                "html_bytes":len(body.encode("utf-8")),
                "structured_content_bytes":len(json.dumps(sc_content,ensure_ascii=False,separators=(",",":")).encode("utf-8")),
                "html_cite_elements":len(parser.citations),"html_distinct_cite_strings":len(unique),
                "exact_normalized_cite_strings_in_structured":sum(c in flat for c in unique),
                "structured_reference_array_count":len(structured.get("references") or []) if isinstance(structured.get("references") or [],list) else None,
                "structured_reference_field_null_or_absent":structured.get("references") is None})
    if title==TITLES[0]:
        out["bibliography_keys"]=[{"key":f"{n} {y}","article_cite":has_key(parser.citations,n,y),"article_visible":normalize(n) in visible and str(y) in visible.split(),"structured_same_leaf":has_key(leaves,n,y),"structured_name_any":normalize(n) in flat,"structured_year_any":str(y) in flat.split()} for n,y in HISTORICAL]
        out["body_anchor_checks"]=[{"anchor_id":i,"article":all(normalize(x) in visible for x in group),"structured":all(normalize(x) in flat for x in group)} for i,group in enumerate(BODY_ANCHORS,1)]
    return out

def fetch(opener, title, route, fields, token):
    if route not in ("articles","structured-contents") or title not in TITLES:
        raise ValueError("invalid_scope")
    payload=json.dumps({"filters":[{"field":"is_part_of.identifier","value":"enwiki"}],"fields":list(fields)}).encode("utf-8")
    req=request.Request(HOST+"/v2/"+route+"/"+parse.quote(title,safe=""),data=payload,method="POST",
                        headers={"Authorization":"Bearer "+token,"Content-Type":"application/json","Accept":"application/json","User-Agent":"NGBSE20.3 research comparison (https://github.com/E-AI-MODEL/NGBSE20.3)"})
    start=time.monotonic()
    try:
        with opener.open(req,timeout=25) as resp:
            raw=resp.read(MAX_BYTES+1)
            meta={"route":route,"http":resp.status,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
                  "received_utc":dt.datetime.now(dt.timezone.utc).isoformat(),"seconds":round(time.monotonic()-start,3)}
    except error.HTTPError as e:
        return None,{"route":route,"http":e.code,"status":"http_error"}
    except (OSError,error.URLError):
        return None,{"route":route,"status":"network_error"}
    if len(raw)>MAX_BYTES:
        return None,meta|{"status":"body_limit"}
    try:
        data=json.loads(raw)
    except (ValueError,UnicodeError):
        return None,meta|{"status":"invalid_json"}
    if not isinstance(data,list) or len(data)!=1 or not isinstance(data[0],dict):
        return None,meta|{"status":"expected_one_article"}
    return data[0],meta

def run():
    token=os.environ.pop("WME_ACCESS_TOKEN","")
    if not token:
        print("NGBSE_WME_RESULT "+json.dumps({"status":"secret_missing"}),flush=True)
        return 2
    opener=request.build_opener(NoRedirect())
    measurements=[]
    requests=0
    for title in TITLES:
        a,am=fetch(opener,title,"articles",FIELDS+("article_body.html",),token)
        requests+=1
        if a is None:
            measurements.append({"title":title,"article":am,"status":"blocked"})
            break
        time.sleep(0.25)
        s,sm=fetch(opener,title,"structured-contents",FIELDS+CONTENT_FIELDS,token)
        requests+=1
        if s is None:
            measurements.append({"title":title,"article":am,"structured":sm,"status":"blocked"})
            break
        try:
            comp=compare(title,a,s)
        except (ValueError,TypeError,AttributeError,RecursionError):
            comp={"title":title,"status":"comparison_unavailable"}
        measurements.append({"article":am,"structured":sm,"comparison":comp})
        time.sleep(0.25)
    result={"format":"ngbse-wme-pair-v1","requests":requests,"pair_count":sum(m.get("comparison",{}).get("status")=="same_revision" for m in measurements),"measurements":measurements}
    print("NGBSE_WME_RESULT "+json.dumps(result,ensure_ascii=True,separators=(",",":")),flush=True)
    return 0 if result["pair_count"] else 3

if __name__=="__main__":
    try:
        raise SystemExit(run())
    except Exception:
        # Never include exception strings, payloads, headers or variables in logs.
        print("NGBSE_WME_RESULT "+json.dumps({"status":"internal_error"}),flush=True)
        raise SystemExit(4)
