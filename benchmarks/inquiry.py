"""Opt-in live comparison: do weightless seeds leave less open than reading on or ordinary notes? See docs/WEIGHTLESS.md."""
import argparse
import hashlib
import json
import re
import time
from collections import Counter
from itertools import combinations
from pathlib import Path

from ngbse import absence
from ngbse.explore import PROVIDERS
from ngbse.ledger import Ledger
from ngbse.orchestrator import Policy, execute
from ngbse.public_transport import download_open_document

HERE = Path(__file__).parent
FILES = {"practice": HERE / "heldout_v1.json", "test": HERE / "inquiry_v1.json"}
ACTIONS, ROUNDS = 12, 3


def notes(question):
    """The control memory: after each round, the three words the read texts use most, next to the question's first two."""
    own, asked = absence.terms(question), set()

    def propose(context):
        words = Counter(w.casefold() for p in context["passages"] for w in re.findall(r"[^\W\d_]{4,}", p["quote"])
                        if w.casefold() not in absence.COMMON and absence.stem(w) not in dict(own))
        fresh = [w for w, _ in sorted(words.items(), key=lambda kv: (-kv[1], kv[0])) if w not in asked][:3]
        asked.update(fresh)
        if not fresh:
            return []
        return [{"gap_id": None, "basis": [context["passages"][-1]["id"]], "question": " ".join([w for _, w in own[:2]] + fresh),
                 "expected": "more on what was read most", "counter_observation": "nothing new", "rationale": "ordinary note",
                 "source_id": None}]
    return {"proposer": propose, "approve_followup": lambda seed: True}


def arms(question):
    return {"reading on": (Policy(max_actions=ACTIONS, max_rounds=1, hits_per_search=10), {}),
            "notes": (Policy(max_actions=ACTIONS, max_rounds=ROUNDS, hits_per_search=5), notes(question)),
            "seeds": (Policy(max_actions=ACTIONS, max_rounds=ROUNDS, hits_per_search=5),
                      {"structured_research": True, "productive_research": True, "weightless_seeds": True})}


def left_open(state):
    """The same reading for every arm: question words never met, and pairs of them never met in one passage."""
    words = [s for s, _ in absence.terms(state["run"]["question"])]
    seen = [w for d in absence.read_documents(state).values() for w in absence.windows(d["text"])]
    return {"words": len(words), "words_open": sum(not any(w in x for x in seen) for w in words),
            "pairs": len(words) * (len(words) - 1) // 2,
            "pairs_open": sum(not any(a in x and b in x for x in seen) for a, b in combinations(words, 2))}


def compare(split, directory):
    directory.mkdir(parents=True, exist_ok=False)
    data, rows = json.loads(FILES[split].read_text()), []
    for name, group in data["sets"].items():
        for i, case in enumerate(group[split]):
            seen = {}

            def once(key, call):
                if key not in seen:
                    time.sleep(0.5)
                    seen[key] = call()
                return seen[key]
            row = {"set": name, "question": case["question"]}
            for arm, (policy, extra) in arms(case["question"]).items():
                ledger = Ledger.create(directory / f"{name}-{i}-{arm.replace(' ', '-')}.sqlite")
                r = execute(ledger, case["question"], scope="Open inquiry comparison", policy=policy, open_discovery=True,
                            providers={p: (lambda q, n, p=p: once((p, q, n), lambda: PROVIDERS[p](q, n))) for p in PROVIDERS if p != "datacite"},
                            open_transport=lambda e: once(e, lambda: download_open_document(e)), **extra)
                s = ledger.read()["state"]
                row[arm] = {**left_open(s), "actions": r["actions"], "sources_read": len(absence.read_documents(s)),
                            "queries": [x["query"] for x in s["orchestration_rounds"].values()][1:]}
                if arm == "seeds":
                    row[arm]["seeds"] = [{k: x[k] for k in ("type", "query", "state", "outcome")} for x in r["weightless_seeds"]]
            rows.append(row)
    keys = ("words", "words_open", "pairs", "pairs_open", "actions", "sources_read")
    names = list(arms("question"))
    lives = [s for r in rows for s in r["seeds"]["seeds"]]
    return {"split": split, "data_sha256": hashlib.sha256(FILES[split].read_bytes()).hexdigest(), "questions": len(rows),
            "totals": {a: {k: sum(r[a][k] for r in rows) for k in keys} for a in names},
            "seeds_versus": {a: {"less_open": sum(r["seeds"]["pairs_open"] < r[a]["pairs_open"] for r in rows),
                                 "more_open": sum(r["seeds"]["pairs_open"] > r[a]["pairs_open"] for r in rows)} for a in names if a != "seeds"},
            "seed_lives": dict(Counter(s["outcome"] or s["state"] for s in lives)), "seed_types": dict(Counter(s["type"] for s in lives)),
            "results": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("split", choices=sorted(FILES))
    parser.add_argument("directory", type=Path, help="New directory for the journals")
    args = parser.parse_args()
    print(json.dumps(compare(args.split, args.directory), indent=1, ensure_ascii=False))
