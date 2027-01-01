"""Reproducibly choose unique article titles and eight SQuAD answer spans per title.
Only temporary runner file carries licensed anchor text; logs never include it.
"""
import argparse, hashlib, json, os, re, unicodedata
from pathlib import Path
from urllib import request

SOURCE={
"train":("https://rajpurkar.github.io/SQuAD-explorer/dataset/train-v2.0.json","68dcfbb971bd3e96d5b46c7177b16c1a4e7d4bdef19fb204502738552dede002",442),
"dev":("https://rajpurkar.github.io/SQuAD-explorer/dataset/dev-v2.0.json","80a5225e94905956a6446d296ca1093975c4d3b3260f1d6c8f68bc2ab77182d8",35)}
def norm(s):
    return " ".join(re.findall(r"\w+","".join(c for c in unicodedata.normalize("NFKD",s.casefold()) if not unicodedata.combining(c))))
def rank(title,x):
    return hashlib.sha256((title+"\0"+x).encode()).hexdigest()
def build(data):
    panel=[]
    for split,raw in data.items():
        url,digest,n=SOURCE[split]
        assert hashlib.sha256(raw).hexdigest()==digest,"source hash mismatch"
        doc=json.loads(raw); assert len(doc["data"])==n and doc["version"]=="v2.0"
        for a in doc["data"]:
            title=a["title"].replace("_"," ")
            assert 0<len(title)<=160 and "\n" not in title and "\r" not in title
            choices=set()
            for p in a["paragraphs"]:
                ctx=p["context"]
                for qa in p["qas"]:
                    if qa.get("is_impossible"): continue
                    for answer in qa.get("answers",[]):
                        text=answer["text"]; start=answer["answer_start"]
                        s=norm(text)
                        if type(start) is int and ctx[start:start+len(text)]==text and 3<=len(s.split())<=12 and len(s)<=120: choices.add(s)
            nums=sorted((x for x in choices if re.search(r"\d",x)),key=lambda x:rank(title,x))
            general=sorted((x for x in choices if x not in set(nums)),key=lambda x:rank(title,x))
            selected=nums[:4]+general[:4]
            selected+=sorted(choices-set(selected),key=lambda x:rank(title,x))[:max(0,8-len(selected))]
            panel.append({"title":title,"split":split,"anchors":selected})
    assert len(panel)==477 and len({p["title"] for p in panel})==477
    return sorted(panel,key=lambda p:rank("ngbse-2027-01-01-v1",p["title"]))
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",required=True);p.add_argument("--offline-dir",type=Path);a=p.parse_args()
    raws={}
    for k,(url,_,_) in SOURCE.items():
        if a.offline_dir: raw=(a.offline_dir/(k+".json")).read_bytes()
        else:
            with request.urlopen(request.Request(url,headers={"User-Agent":"NGBSE20.3 public benchmark research"}),timeout=60) as r:
                raw=r.read(60_000_001)
                if len(raw)>60_000_000: raise ValueError("download_limit")
        raws[k]=raw
    panel=build(raws)
    f=os.open(a.out,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(f,"w") as out: json.dump(panel,out,ensure_ascii=False)
    print(json.dumps({"titles":len(panel),"anchors":sum(len(p["anchors"]) for p in panel),"panel_sha256":hashlib.sha256(Path(a.out).read_bytes()).hexdigest(),"source_sha256":{k:v[1] for k,v in SOURCE.items()}}))
if __name__=="__main__":main()
