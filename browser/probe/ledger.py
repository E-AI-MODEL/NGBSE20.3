"""Local synthetic-only workload for the exact existing request/receipt exchange."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from ngbse.ledger import Ledger
from ngbse.documents import retrieve_local, find_passages
from ngbse.model_exchange import configure, issue, submit

def emit(value):
    print(json.dumps(value, ensure_ascii=False))

def prepare(directory, models):
    fixtures = json.loads(Path(__file__).with_name("cases.json").read_text())
    directory.mkdir(parents=True, exist_ok=True)
    jobs = []
    for case in fixtures:
        base = directory / (case["id"] + "-base.sqlite")
        ledger = Ledger.create(base)
        ledger.append("run", "run_started", {"question":case["question"],
            "scope":"Synthetic passages only; local offline model evaluation", "max_calls":3, "mode":"fixture"})
        pids = []
        for i, passage in enumerate(case["passages"]):
            s = f"fixture-{i}"
            ledger.append(s, "source_registered", {"publisher":"Synthetic fixture",
                "reference":f"fixture:{case['id']}-{i}", "origin":None, "kind":"fixture"})
            p = directory / (case["id"] + f"-{i}.txt")
            p.write_text(passage)
            did = retrieve_local(ledger, s, p, format="text", basis=["run"], allowed_sources=[s])["document_id"]
            pids.append(find_passages(ledger, did, "fixture", persist=True)["hits"][0]["id"])
        ledger.append("claim", "claim_recorded", {"statement":case["claim"],"type":"hypothesis"})
        configure(ledger, max_jobs=1)
        for task in ("ballm","semantic"):
            for model in models:
                tag = "-".join((model,case["id"],task))
                path = directory / (tag + ".sqlite")
                shutil.copyfile(base,path)
                j = issue(Ledger(path), task=task, runtime="webllm", model=model, passage_ids=pids,
                    claim_id="claim" if task=="semantic" else None, max_output_tokens=256)
                # The model id and random request id are not part of the messages actually sent.
                prompt = {k:j["request"][k] for k in ("instruction","context","response_schema","max_output_tokens")}
                sha = hashlib.sha256(json.dumps(prompt,sort_keys=True).encode()).hexdigest()
                jobs.append({"case":case["id"], "task":task, "model":model, "tag":tag, "job":j, "promptHash":sha})
    for case in fixtures:
        for task in ("ballm","semantic"):
            assert len({j["promptHash"] for j in jobs if j["case"]==case["id"] and j["task"]==task}) == 1
    (directory/"jobs.json").write_text(json.dumps(jobs,ensure_ascii=False))

def assess(directory, browser_result):
    rows = json.loads(Path(browser_result).read_text())["jobs"]
    for row in rows:
        rec = row.get("receipt")
        if not rec:
            continue
        ledger=Ledger(directory/(row["tag"]+".sqlite"))
        res=submit(ledger, rec)
        state=ledger.read()["state"]  # existing event replay validation
        assert not state["links"] and not state["observations"] and not state["document_reviews"]
        assert set(state["claims"])=={"claim"}
        after=set(state["seed_candidates"])|set(state["document_assessments"])
        assert set(res["accepted_ids"])==after
        emit({"tag":row["tag"],"ledgerStatus":res["status"],"proposals":len(after),
            "candidateType":"review-only", "evidenceLinks":len(state["links"]),"outputSha256":res["output_sha256"]})

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("action", choices=("prepare","assess"))
    p.add_argument("directory",type=Path)
    p.add_argument("args",nargs="+")
    a=p.parse_args()
    if a.action=="prepare": prepare(a.directory.resolve(),a.args)
    else: assess(a.directory.resolve(),a.args[0])
