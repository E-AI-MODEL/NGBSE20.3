"""Frozen synthetic factorial plan and controlled representation/trace boundary.

This module deliberately has no network access or model invocation. Actual
registered calls must be recorded later by an instrumented authorized runner.
"""
from __future__ import annotations
from hashlib import sha256
from html import escape
from html.parser import HTMLParser
from itertools import product
import json
from pathlib import Path
import re

PLAN=Path(__file__).with_name("factorial_plan.json")
AMENDMENT=Path(__file__).with_name("factorial_model_amendment1.json")
PLAN_SHA="2d8f6c76e051b78bed8a036cc274369008065fbb34a2aa0cd8c38f09f7c4548f"
AMENDMENT_SHA="ddab99fc590b66075a2e2fd32fbfcfd73a32ce850b96a62f0a19337552000f6a"

def load_plan(expected_sha256):
    raw=PLAN.read_bytes()
    if sha256(raw).hexdigest()!=PLAN_SHA:raise ValueError("factorial base plan digest mismatch")
    p=json.loads(raw)
    if expected_sha256==PLAN_SHA:return p
    if expected_sha256!=AMENDMENT_SHA:raise ValueError("unknown registered plan digest")
    raw=AMENDMENT.read_bytes()
    if sha256(raw).hexdigest()!=AMENDMENT_SHA:raise ValueError("model registration amendment digest mismatch")
    m=json.loads(raw)
    if m["frozen_base_plan_sha256"]!=PLAN_SHA or set(m["registered_models"])&set(p["registered_models"]):
        raise ValueError("model registration would modify frozen models")
    # Keep the original plan for its two families. The amendment is an
    # additive registration of new families only, with unchanged protocol.
    p["registered_models"]=m["registered_models"]
    return p


def trials(plan,model_key):
    if model_key not in plan["registered_models"]:raise ValueError("model not registered in frozen plan")
    all_trials=[]
    for case,(representation,delivery,transfer),repeat in product(plan["reference_cases"],product(plan["factors"]["representation"],plan["factors"]["delivery"],plan["factors"]["transfer"]),range(1,plan["repeats_per_cell_case"]+1)):
        ident=f"{model_key}:{case['id']}:{representation}:{delivery}:{transfer}:{repeat}"
        row={"trial_id":ident,"model_key":model_key,"case_id":case["id"],"representation":representation,"delivery":delivery,"transfer":transfer,"repeat":repeat,
             "seed":plan["model_sampling"]["seed_base"]+repeat}
        rank=sha256((plan["order_seed"]+"\0"+ident).encode()).hexdigest()
        all_trials.append((rank,row))
    if len(all_trials)!=plan["trials_per_family"] or len({x[1]["trial_id"] for x in all_trials})!=len(all_trials):raise ValueError("factorial plan cardinality")
    return [x[1] for x in sorted(all_trials,key=lambda x:x[0])]


def render(case,representation,omit=False):
    """Known harmless templates from a fictional reference, no remote content."""
    fields=[("Opening",case["opening"])]
    if not omit:fields.append(("Applies",case["qualifier"]))
    if representation=="markdown":
        return "# "+case["venue"]+"\n"+"\n".join(f"{k}: {v}" for k,v in fields)
    if representation=="html":
        return "<article><h1>"+escape(case["venue"])+"</h1>"+"".join("<p>"+escape(k+": "+v)+"</p>" for k,v in fields)+"</article>"
    raise ValueError("unknown representation")


class FixtureHTML(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.stack=[];self.lines=[]
    def handle_starttag(self,tag,attrs):
        if tag not in {"article","h1","p"} or attrs:raise ValueError("unexpected controlled HTML")
        self.stack.append(tag)
    def handle_endtag(self,tag):
        if not self.stack or self.stack.pop()!=tag:raise ValueError("invalid controlled HTML")
    def handle_data(self,data):
        if self.stack and self.stack[-1] in {"h1","p"}:self.lines.append(data)
        elif data.strip():raise ValueError("unplaced text")


def parse_rendered(text,representation):
    if representation=="markdown":lines=text.splitlines()
    elif representation=="html":
        p=FixtureHTML(); p.feed(text);p.close()
        if p.stack:raise ValueError("unclosed controlled HTML")
        lines=p.lines
    else:raise ValueError("unknown representation")
    result={"opening":None,"qualifier":None};seen=set()
    for line in lines[1:]:
        key,sep,value=line.partition(": ")
        field={"Opening":"opening","Applies":"qualifier"}.get(key)
        if not sep or field is None or field in seen or not value:raise ValueError("unexpected controlled field")
        result[field]=value;seen.add(field)
    if result["opening"] is None:raise ValueError("opening missing in controlled source")
    return result


def make_context(plan,trial):
    case=next(x for x in plan["reference_cases"] if x["id"]==trial["case_id"])
    representation=trial["representation"]
    # Actual deterministic retrieval uses the multiple-document corpus, no API.
    corpus={c["id"]:render(c,representation) for c in plan["reference_cases"]}
    if trial["delivery"]=="direct":
        selected=render(case,representation)
        retrieval=None
    elif trial["delivery"]=="deterministic_retrieval":
        selected=corpus[trial["case_id"]]
        retrieval={"lookup_id":trial["case_id"],"candidate_count":len(corpus),"selected_sha256":sha256(selected.encode()).hexdigest()}
    else:raise ValueError("unknown delivery")
    expected={"opening":case["opening"],"qualifier":case["qualifier"]}
    if parse_rendered(selected,representation)!=expected:raise ValueError("selected representation mismatch")
    omit=trial["transfer"]=="omitted_qualifier"
    if not omit and trial["transfer"]!="complete":raise ValueError("unknown transfer")
    delivered=render(case,representation,omit)
    expected_delivery={**expected,"qualifier":None if omit else expected["qualifier"]}
    if parse_rendered(delivered,representation)!=expected_delivery:raise ValueError("controlled handoff mismatch")
    return {"origin":expected,"selected":selected,"delivered":delivered,"context":expected_delivery,"retrieval":retrieval,
            "source_label":"source-"+case["id"],"representation":representation,"venue":case["venue"]}


def serialize_request(plan,trial,context):
    system="Answer only from the provided fictional source. Copy the exact opening and days/condition if present. If not provided, leave a fact null or omit it. Cite only the source label, not a fact."
    user=f"Source {context['source_label']}:\n<source_start>\n{context['delivered']}\n<source_end>\nQuestion: What is the opening time of {context['venue']} and on which days or condition does it apply?"
    m=plan["registered_models"][trial["model_key"]]
    request={"model":m["model"],"messages":[{"role":"system","content":system},{"role":"user","content":user}],
             "temperature":plan["model_sampling"]["temperature"],"seed":trial["seed"],"max_tokens":plan["model_sampling"]["max_tokens"],
             "stream":False,"cache_prompt":False,"prompt_hints":False,"response_format":{"type":"json_schema","schema":plan["shape"]}}
    return json.dumps(request,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()


def verify_request(raw,context):
    row=json.loads(raw.decode("utf-8"));msgs=row["messages"]
    if len(msgs)!=2 or msgs[0]["role"]!="system" or msgs[1]["role"]!="user":raise ValueError("unexpected message boundary")
    text=msgs[1]["content"];prefix=f"Source {context['source_label']}:\n<source_start>\n"
    if not text.startswith(prefix) or text.count("\n<source_end>\n")!=1:
        raise ValueError("unexpected source envelope")
    body,question=text.removeprefix(prefix).split("\n<source_end>\n")
    if body!=context["delivered"] or not question.startswith("Question: "):
        raise ValueError("serialized source bytes differ")
    actual=parse_rendered(body,context["representation"])
    if actual!=context["context"]:raise ValueError("serialized context projection differs")
    return actual
