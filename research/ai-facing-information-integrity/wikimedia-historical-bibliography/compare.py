"""Review one complete historical Enterprise viewer row against a manually checked reader revision.
No web fetching. A reviewer must inspect the pinned Wikipedia revision independently.
Usage: python compare.py hf_row.json
"""
import hashlib, json, sys, unicodedata
from pathlib import Path

def normalize(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s.casefold()) if not unicodedata.combining(c))

def leaves(x):
    if isinstance(x,str):
        try:
            v=json.loads(x)
        except (ValueError,TypeError):
            yield x
        else:
            if isinstance(v,(dict,list)):
                yield from leaves(v)
            else:
                yield x
    elif isinstance(x,dict):
        for v in x.values():
            yield from leaves(v)
    elif isinstance(x,list):
        for v in x: yield from leaves(v)

def main(path):
    raw=Path(path).read_bytes()
    source=json.loads(raw)
    assert source["partial"] is False
    assert len(source["rows"])==1
    entry=source["rows"][0]
    assert entry["row_idx"]==1 and not entry["truncated_cells"]
    row=entry["row"]
    assert (row["is_part_of"]["identifier"],row["identifier"],row["version"]["identifier"])==("enwiki",50319244,1249907381)
    assert row["name"]=="1113 in Italy" and row["date_modified"]=="2024-10-07T13:20:34"
    sections=json.loads(row["sections"])
    assert [s["name"] for s in sections]==["Abstract","Events","Deaths","Sources"]
    bibliography=next(s for s in sections if s["name"]=="Sources")
    entries=[i for p in bibliography["has_parts"] if p["type"]=="list" for i in p["has_parts"] if i["type"]=="list_item"]
    assert len(entries)==1
    # Compare public bibliographic keys, not editor identities or original prose.
    representation={k:row.get(k) for k in ("abstract","description","sections","infoboxes","references","tables")}
    content=normalize(" ".join(leaves(representation)))
    events=normalize(" ".join(leaves(next(s for s in sections if s["name"]=="Events"))))
    deaths=normalize(" ".join(leaves(next(s for s in sections if s["name"]=="Deaths"))))
    references=[]
    for name,year in [("Bloch",1986),("Falkenhausen",1989),("Horst",1980),("Hüls",1977)]:
        hit=any(normalize(name) in normalize(v) and str(year) in v for v in leaves(representation))
        references.append({"bibliographic_key":f"{name} {year}","reader_present":True,"structured_present":hit})
    results={"row_sha256":hashlib.sha256(raw).hexdigest(),"row_bytes":len(raw),"viewer_partial":source["partial"],"truncated_cells":entry["truncated_cells"],"identity":{"project":"enwiki","page":50319244,"revision":1249907381,"modified":"2024-10-07T13:20:34Z"},"reader_bibliography_count":4,"structured_bibliography_count":len(entries),"structured_references_null":row["references"] is None,"bibliography_checks":references,"body_checks":{"Florence_and_Montecascioli":all(x in events for x in ["florence","montecascioli"]),"Andrew_of_Gaeta":"andrew of gaeta" in deaths,"Gregory_of_San_Grisogono":"gregory of san grisogono" in deaths},"manual_comparator_limitation":"Reader revision and REST metadata manually inspected; not a saved byte-exact HTML file."}
    assert [r["structured_present"] for r in references]==[False,True,False,False]
    assert all(results["body_checks"].values())
    assert all(normalize(n) not in content for n in ["Bloch","Horst","Hüls"])
    print(json.dumps(results,indent=2,ensure_ascii=False,sort_keys=True))
if __name__=="__main__":
    main(sys.argv[1])
