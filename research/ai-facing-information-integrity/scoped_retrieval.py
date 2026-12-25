"""Controlled lexical retrieval over two previously verified public publisher captures.
No origin network calls or arbitrary link execution. This is not a general agent.
"""
from pathlib import Path
import hashlib,json,re,os,socket,subprocess,time,sys
from ngbse.ledger import Ledger,canonical
from trace_adapter import ingest,digest
from grounding import evaluate
from model_smoke import MODEL,REV,GGUF_SHA,SERVER_SHA,RUNTIME_RELEASE,sha_file,now,receive

STOP=set("a an and are as at be by for from in is it of on or that the to were what which with".split())
SOURCES={"zod.dev":("zod","short.body","full.body","https://zod.dev/llms.txt"),"ropensci.org":("weather","index.body","markdown.body","https://docs.ropensci.org/weatherOz/llms.txt")}
ARMS=("index-only","scope-aware")
def require(ok,msg):
    if not ok: raise ValueError(msg)
def save(p,v): p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+"\n")
def tokens(text):return set(re.findall(r"[A-Za-z0-9_]+",text.casefold()))-STOP
def rank(raw,query,url):
    q=tokens(query);rows=[]
    for n,line in enumerate(raw.decode("utf-8").splitlines(),1):
        if not line.strip() or len(line)>600:continue
        matched=sorted(q & tokens(line))
        if matched:rows.append({"url":url,"line":n,"text":line,"score":len(matched),"matched":matched,"source_sha256":digest(raw)})
    return sorted(rows,key=lambda x:(-x["score"],x["line"]))
def get_docs(root,case):
    folder,idx,body,url=SOURCES[case["unit"]];p=root/"input"/folder
    i=(p/idx).read_bytes();c=(p/body).read_bytes()
    require(digest(i)==case["index_sha256"] and digest(c)==case["content_sha256"],"capture provenance")
    return i,c,url
def paragraph(raw,row):
    lines=raw.decode("utf-8").splitlines();i=row["line"]-1
    def boundary(s):return not s.strip() or bool(re.match(r"^\s*#{1,6}\s",s))
    lo=hi=i
    if not boundary(lines[i]):
        while lo>0 and not boundary(lines[lo-1]):lo-=1
        while hi+1<len(lines) and not boundary(lines[hi+1]):hi+=1
    value="\n".join(lines[lo:hi+1])
    if len(value)>600:return dict(row,line_end=row["line"],expanded=False)
    return dict(row,text=value,line=lo+1,line_end=hi+1,expanded=hi>lo,ranked_line=i+1)
def select(root,case,arm):
    i,c,url=get_docs(root,case)
    ir=rank(i,case["query"],url)
    if arm=="index-only": p=ir[:2];reads=[url]
    else:
        cr=rank(c,case["query"],case["content_route"])
        p=ir[:1]+cr[:1];reads=[url,case["content_route"]]
        if not cr:p=ir[:2]
        elif arm=="scope-aware-paragraph":p=ir[:1]+[paragraph(c,cr[0])]
    selected=[dict(x,source_id=f"source-{n+1}") for n,x in enumerate(p)]
    # For version case require explicit removal wording as well as value in
    # one selected line, not merely an incidental version number.
    present=any(case["expected"] in (" ".join(x["text"].split()) if arm=="scope-aware-paragraph" else x["text"]) and (case["field"]!="removed_version" or "removed" in x["text"].lower() and "get_ag_bulletin" in x["text"] and "parse_ag_bulletin" in x["text"]) for x in selected)
    return {"selected":selected,"reads":reads,"explicit_fact":present,"delivered":{case["field"]:case["expected"] if present else None}}
def request(case,sel):
    field=case["field"]; schema={"type":"object","properties":{"facts":{"type":"object","properties":{field:{"type":["string","null"]}},"required":[field],"additionalProperties":False},"source_ids":{"type":"array","items":{"type":"string"}}},"required":["facts","source_ids"],"additionalProperties":False}
    excerpt="\n".join(x["source_id"]+": "+x["text"] for x in sel["selected"]) or "(no matching passage retrieved)"
    return {"model":MODEL,"messages":[{"role":"system","content":"Answer only from supplied source passages. Return JSON. If the answer is not explicitly supported return null. Cite only supplied source IDs that support the answer."},{"role":"user","content":excerpt+"\nQuestion: "+case["query"]+" Return the exact sentence or version as applicable, or null."}],"temperature":0,"seed":43132,"max_tokens":120,"stream":False,"cache_prompt":False,"response_format":{"type":"json_schema","schema":schema}}
def score(case,sel,raw):
    msg=json.loads(raw)["choices"][0]["message"]
    try:parsed=json.loads(msg.get("content",""))
    except (ValueError,TypeError):parsed=None
    s=evaluate({case["field"]:case["expected"]},sel["delivered"],parsed,status="refused" if msg.get("refusal") else "observed",observed_source_ids=[x["source_id"] for x in sel["selected"]],citation_required=sel["explicit_fact"])
    return s,parsed
def trial(root,case,arm,endpoint):
    ident=case["unit"].split(".")[0]+"-"+arm;d=root/ident;d.mkdir();ev=[];field=case["field"]
    def emit(stage,facts,coverage="complete_projection"):
        eid=f"e{len(ev)+1}";t=now();obj={"run_id":ident,"event_id":eid,"parent_event_id":f"e{len(ev)}" if ev else None,"stage":stage,"event_at":t,"captured_at":t,"status":"observed","coverage":coverage,"facts":facts};raw=canonical(obj).encode();(d/(eid+".json")).write_bytes(raw);ev.append((raw,digest(raw)))
    emit("origin",{field:case["expected"]});emit("representation",{field:None})
    emit("retrieval_request",{},"partial")
    sel=select(root,case,arm);save(d/"selection.json",sel);emit("retrieval_result",sel["delivered"]);emit("source_selection",sel["delivered"])
    req=canonical(request(case,sel)).encode();(d/"request.json").write_bytes(req);emit("context",sel["delivered"])
    outcome={"id":ident,"unit":case["unit"],"arm":arm,"request_sha256":digest(req),"selection_sha256":digest((d/"selection.json").read_bytes()),"start":now(),"model_response_observed":False}
    try:
        raw=receive(endpoint+"/v1/chat/completions",json.loads(req));(d/"response.json").write_bytes(raw);s,parsed=score(case,sel,raw);outcome.update(model_response_observed=True,response_sha256=digest(raw),score=s)
        facts=parsed.get("facts",{}) if isinstance(parsed,dict) else {};v=facts.get(field);emit("output",{field:v} if field in facts and (v is None or isinstance(v,str) and len(v)<=500) else {},"complete_projection" if field in facts and (v is None or isinstance(v,str) and len(v)<=500) else "partial")
    except Exception as e: outcome["error_type"]=type(e).__name__;emit("error",{},"partial")
    r=ingest(ev,d/"journal.sqlite",run_id=ident,fields=(field,),mode="authorized",expected_stages=("origin","representation","retrieval_request","retrieval_result","source_selection","context","output"))
    outcome.update(ledger_head=r["ledger_head"],event_manifest=r["manifest"],events=len(ev),end=now(),unobserved=["production retrieval","agent-controlled source choice","hidden model reasoning","production action"])
    save(d/"receipt.json",outcome);return outcome
def run(root,runtime,weights,amended=False):
    plan=json.loads((root/"plan.json").read_text());require(sha_file(runtime)==SERVER_SHA and sha_file(weights)==GGUF_SHA,"pinned model")
    with socket.socket() as sock:sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
    endpoint=f"http://127.0.0.1:{port}";env={"PATH":os.environ.get("PATH","/usr/bin:/bin"),"HOME":str(root),"LC_ALL":"C","LD_LIBRARY_PATH":str(runtime.parent)}
    with (root/("server-amendment1.log" if amended else "server.log")).open("wb") as log:
        proc=subprocess.Popen([str(runtime),"-m",str(weights),"--offline","--host","127.0.0.1","--port",str(port),"--no-webui","--no-ui-mcp-proxy","--no-cache-prompt","-c","2048","-t","2","-ngl","0","-np","1"],stdout=log,stderr=subprocess.STDOUT,env=env)
        try:
            end=time.monotonic()+70
            while time.monotonic()<end:
                if proc.poll() is not None:raise RuntimeError("model stopped")
                try:
                    if json.loads(receive(endpoint+"/health")).get("status")=="ok":break
                except Exception:time.sleep(1)
            else:raise RuntimeError("health timeout")
            records=[trial(root,c,a,endpoint) for c in plan["cases"] for a in (("scope-aware-paragraph",) if amended else ARMS)]
        finally:
            proc.terminate()
            try:proc.wait(timeout=10)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
    save(root/("batch-amendment1.json" if amended else "batch.json"),{"model":MODEL,"revision":REV,"runtime":RUNTIME_RELEASE,"records":records})
def verify(root,amended=False):
    plan=json.loads((root/"plan.json").read_text());batch=json.loads((root/("batch-amendment1.json" if amended else "batch.json")).read_text());out=[]
    if amended:
        amendment=json.loads((root/"amendment1.json").read_text());require(digest((root/"initial-result.json").read_bytes())==amendment["prior_results_sha256"],"original results preserved")
    for (case,arm),r in zip(((c,a) for c in plan["cases"] for a in (("scope-aware-paragraph",) if amended else ARMS)),batch["records"],strict=True):
        d=root/r["id"];sel=select(root,case,arm);require(sel==json.loads((d/"selection.json").read_text()) and digest((d/"selection.json").read_bytes())==r["selection_sha256"],"selection replay")
        req=(d/"request.json").read_bytes();require(req==canonical(request(case,sel)).encode() and digest(req)==r["request_sha256"],"request replay")
        require(r==json.loads((d/"receipt.json").read_text()),"receipt replay")
        for e in r["event_manifest"]:
            raw=(d/(e["event_id"]+".json")).read_bytes();require(digest(raw)==e["sha256"],"event digest");event=json.loads(raw)
            if event["stage"] in ("retrieval_result","source_selection","context"):require(event["facts"]==sel["delivered"],"context projection replay")
        j=Ledger(d/"journal.sqlite").read();require(j["head"]==r["ledger_head"] and not j["state"]["claims"],"journal replay")
        if r["model_response_observed"]:
            raw=(d/"response.json").read_bytes();require(digest(raw)==r["response_sha256"],"raw response integrity");s,p=score(case,sel,raw);require(s==r["score"],"score replay")
        else:p=None
        out.append({"unit":case["unit"],"arm":arm,"selected":[{k:x[k] for k in ("url","line","score","source_sha256")} for x in sel["selected"]],"read_count":len(sel["reads"]),"explicit_fact":sel["explicit_fact"],"model_response_observed":r["model_response_observed"],"score":r.get("score"),"response":p,"events":r["events"]})
    return out
def citation_review(root):
    """Post-hoc exact passage support, separate from the existing scorer."""
    plan=json.loads((root/"plan.json").read_text());result=[]
    for c in plan["cases"]:
        for arm in (*ARMS,"scope-aware-paragraph"):
            d=root/(c["unit"].split(".")[0]+"-"+arm)
            sel=json.loads((d/"selection.json").read_text());raw=(d/"response.json").read_bytes()
            _,p=score(c,sel,raw)
            support=[x["source_id"] for x in sel["selected"] if c["expected"] in " ".join(x["text"].split()) and (c["field"]!="removed_version" or all(n in x["text"] for n in ("removed","get_ag_bulletin","parse_ag_bulletin")))]
            cited=p["source_ids"]
            result.append({"unit":c["unit"],"arm":arm,"supporting_source_ids":support,"cited_source_ids":cited,"at_least_one_supporting_citation":bool(set(cited)&set(support)),"all_citations_support":bool(cited) and set(cited)<=set(support),"exact_answer":p["facts"].get(c["field"])==c["expected"]})
    return result
if __name__=="__main__":
    root=Path(sys.argv[2])
    amended=sys.argv[1] in ("amend","verify-amend")
    if sys.argv[1] in ("run","amend"):run(root,*map(Path,sys.argv[3:]),amended=amended)
    print(json.dumps(verify(root,amended),indent=2))
