"""Deterministic optimal one-dimensional DOI-count matching within SQuAD split."""
import argparse, json, math, hashlib
from pathlib import Path
def cohort(rows):
    assert len(rows)==len({r["title"] for r in rows})==477
    valid=[r for r in rows if r["status"]=="same_revision"]
    assert len(valid)==441
    def dc(r):return r["comparison"]["doi_links_in_html_citations"]
    def retained(r):return r["comparison"]["doi_identifiers_found_in_structured"]
    def key(r):return (dc(r),r["title"])
    gaps=[r for r in valid if dc(r)>retained(r)]
    matched=[r for r in valid if dc(r)>0 and dc(r)==retained(r)]
    assert len(gaps)==146 and len(matched)==234
    panel=[]
    for split in ("train","dev"):
        g=sorted([r for r in gaps if r["split"]==split],key=key)
        c=sorted([r for r in matched if r["split"]==split],key=key)
        n,m=len(g),len(c)
        assert m>=n
        costs=[[float("inf")]*(m+1) for _ in range(n+1)]
        take=[[False]*(m+1) for _ in range(n+1)]
        costs[0]=[0.]*(m+1)
        for i in range(1,n+1):
            for j in range(1,m+1):
                skip=costs[i][j-1]
                use=costs[i-1][j-1]+abs(math.log1p(dc(g[i-1]))-math.log1p(dc(c[j-1])))
                if use<=skip:
                    costs[i][j]=use;take[i][j]=True
                else:costs[i][j]=skip
        matches=[];i,j=n,m
        while i:
            if take[i][j]:matches.append((g[i-1],c[j-1]));i-=1;j-=1
            else:j-=1
        for a,b in reversed(matches):
            pid=hashlib.sha256((a["title"]+"\0"+b["title"]).encode()).hexdigest()[:16]
            for label,r in (("gap",a),("control",b)):
                _,page,rev=r["comparison"]["article_identity"]
                panel.append({"pair_id":pid,"group":label,"title":r["title"],"split":split,"page":page,"revision":rev,"prior_doi_count":dc(r),"prior_doi_retained":retained(r),"prior_html_bytes":r["comparison"]["html_bytes"]})
    assert len(panel)==292 and len({r["title"] for r in panel})==292
    return sorted(panel,key=lambda r:(r["pair_id"],r["group"]))
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",required=True);p.add_argument("inputs",nargs="+");a=p.parse_args()
    rows=[json.loads(line) for path in a.inputs for line in Path(path).read_text().splitlines() if line.strip()]
    panel=cohort(rows)
    raw=(json.dumps(panel,indent=2,ensure_ascii=False)+"\n").encode()
    Path(a.out).write_bytes(raw)
    print(json.dumps({"titles":len(panel),"gap_dois":sum(x["prior_doi_count"] for x in panel if x["group"]=="gap"),"control_dois":sum(x["prior_doi_count"] for x in panel if x["group"]=="control"),"sha256":hashlib.sha256(raw).hexdigest()}))
if __name__=="__main__":main()
