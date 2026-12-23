"""Opt-in live comparison on questions drawn by hash from two public sets (see docs/HELDOUT.md).

Both arms get the same question, the same six actions and, within a question, the same responses: a request that
both arms make is sent once. No model and no human judgement in the scoring.
"""
import argparse
import hashlib
import json
import re
import string
import time
from pathlib import Path

from ngbse.explore import PROVIDERS
from ngbse.ledger import Ledger
from ngbse.orchestrator import Policy, execute
from ngbse.public_transport import download_open_document

DATA = Path(__file__).with_name("heldout_v1.json")
ARMS = {"before": ("datacite-metadata", "wikipedia"),
        "after": ("datacite-metadata", "wikipedia", "pubmed", "crossref")}
POLICY = Policy(max_actions=6, max_rounds=1, hits_per_search=5)


def plain(text):
    """Lower case, no punctuation, no articles, single spaces: the usual open question answering comparison."""
    text = "".join(" " if c in string.punctuation else c for c in text.casefold())
    return " ".join(w for w in text.split() if w not in {"a", "an", "the"})


def score(case, state):
    """found: the known article stands among the leads. read: a captured document holds the known answer or article."""
    texts = {did: plain(d["text"]) for did, d in state["documents"].items()}
    if "pmid" in case:
        url, title = f"https://pubmed.ncbi.nlm.nih.gov/{case['pmid']}/", plain(case["question"])
        leads = [h for s in state["discovery_searches"].values() for h in s["hits"]]
        return {"found": any(h["url"] == url or title in plain(h["title"]) for h in leads),
                "read": any(title in t or state["sources"][state["documents"][d]["source_id"]]["reference"] == url
                            for d, t in texts.items())}
    wanted = [f" {plain(a)} " for a in case["answers"] if plain(a)]
    return {"found": None, "read": any(w in f" {t} " for w in wanted for t in texts.values())}


def compare(split, directory):
    directory.mkdir(parents=True, exist_ok=False)
    data = json.loads(DATA.read_text())
    rows = []
    for name, group in data["sets"].items():
        for i, case in enumerate(group[split]):
            seen = {}

            def once(key, call):
                if key not in seen:
                    time.sleep(0.5)
                    seen[key] = call()
                return seen[key]
            row = {"set": name, "question": case["question"]}
            for arm, providers in ARMS.items():
                ledger = Ledger.create(directory / f"{name}-{i}-{arm}.sqlite")
                execute(ledger, case["question"], scope="Held-out question", policy=POLICY, open_discovery=True,
                        providers={p: (lambda q, n, p=p: once((p, q, n), lambda: PROVIDERS[p](q, n))) for p in providers},
                        open_transport=lambda e: once(e, lambda: download_open_document(e)))
                s = ledger.read()["state"]
                row[arm] = {**score(case, s), "actions": len(s["attempts"]) + len(s["discovery_searches"]),
                            "searches": {x["provider"]: f"{x['status']}:{len(x['hits'])}" for x in s["discovery_searches"].values()},
                            "documents": [f"{s['sources'][a['source_id']]['publisher']}:{a.get('reason')}" for a in s["attempts"].values()]}
            rows.append(row)
    totals = {}
    for name in data["sets"]:
        for what in ("found", "read"):
            mine = [r for r in rows if r["set"] == name and r["before"][what] is not None]
            if mine:
                totals[f"{name} {what}"] = {
                    "questions": len(mine), "before": sum(r["before"][what] for r in mine), "after": sum(r["after"][what] for r in mine),
                    "gained": sum(r["after"][what] > r["before"][what] for r in mine),
                    "lost": sum(r["after"][what] < r["before"][what] for r in mine)}
    return {"split": split, "data_sha256": hashlib.sha256(DATA.read_bytes()).hexdigest(), "totals": totals, "results": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("split", choices=["practice", "test"])
    parser.add_argument("directory", type=Path, help="New directory for the journals")
    args = parser.parse_args()
    print(json.dumps(compare(args.split, args.directory), indent=1, ensure_ascii=False))
