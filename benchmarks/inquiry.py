"""Opt-in live comparison: do weightless seeds open more new angles than ordinary notes or reading on? See docs/WEIGHTLESS.md."""
import argparse
import hashlib
import json
import time
from collections import Counter
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

from ngbse import absence
from ngbse.explore import PROVIDERS
from ngbse.ledger import Ledger
from ngbse.orchestrator import Policy, execute
from ngbse.public_transport import download_open_document

HERE = Path(__file__).parent
FILES = {"practice": HERE / "heldout_v1.json", "test": HERE / "inquiry_v1.json"}
ACTIONS, ROUNDS = 12, 3


def common_voices(state):
    """The control: ordinary notes keep what most texts say. Same engine, same budget, opposite choice."""
    texts, found = absence.themes(state)
    if len(texts) < absence.VOICES:
        return texts, []
    rows = [(s, r) for s, r in found.items() if len(r["by"]) > 1 and r["loud"]]
    return texts, sorted(rows, key=lambda x: (-len(x[1]["by"]), -x[1]["passages"], x[0]))


@contextmanager
def arm(name):
    if name == "notes":
        with patch.object(absence, "lone_voices", common_voices):
            yield
    else:
        yield


SEEDED = {"structured_research": True, "productive_research": True, "weightless_seeds": True}
ARMS = {"reading on": (Policy(max_actions=ACTIONS, max_rounds=1, hits_per_search=10), {}),
        "notes": (Policy(max_actions=ACTIONS, max_rounds=ROUNDS, hits_per_search=5), SEEDED),
        "seeds": (Policy(max_actions=ACTIONS, max_rounds=ROUNDS, hits_per_search=5), SEEDED)}


def first_round(state):
    """Texts read before the first follow-up search."""
    rounds = list(state["orchestration_rounds"])
    return {did for did, d in state["documents"].items()
            if state["orchestration"]["admitted_sources"][d["source_id"]]["round_id"] == rounds[0]}


def new_angles(state, base, queries):
    """Themes that at least two texts now connect with the question, at most one of them from the first round.
    Words that a follow-up search asked for do not count, so an arm gets no credit for finding its own word."""
    asked = {absence.stem(w) for q in queries for w in q.split()}
    _, found = absence.themes(state)
    return sorted(s for s, r in found.items() if s not in asked and len(r["by"]) > 1 and len(set(r["by"]) & base) <= 1)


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
            states, reports = {}, {}
            for name_, (policy, extra) in ARMS.items():
                ledger = Ledger.create(directory / f"{name}-{i}-{name_.replace(' ', '-')}.sqlite")
                with arm(name_):
                    reports[name_] = execute(
                        ledger, case["question"], scope="Open inquiry comparison", policy=policy, open_discovery=True,
                        providers={p: (lambda q, n, p=p: once((p, q, n), lambda: PROVIDERS[p](q, n))) for p in PROVIDERS if p != "datacite"},
                        open_transport=lambda e: once(e, lambda: download_open_document(e)), **extra)
                    states[name_] = ledger.read()["state"]
            urls = {a: {states[a]["sources"][states[a]["documents"][d]["source_id"]]["reference"] for d in first_round(states[a])}
                    for a in ("notes", "seeds")}
            row["same_start"] = urls["notes"] == urls["seeds"]
            for a, s in states.items():
                base = {d for d, x in s["documents"].items() if s["sources"][x["source_id"]]["reference"] in urls["seeds"]}
                queries = [x["query"] for x in s["orchestration_rounds"].values()][1:]
                angles = new_angles(s, base, queries)
                row[a] = {"new_angles": len(angles), "examples": angles[:8], "texts_read": len(absence.voices(s)),
                          "sources_read": len(absence.read_documents(s)), "actions": reports[a]["actions"], "queries": queries}
                if a != "reading on":
                    with arm(a):
                        row[a]["seeds"] = [{k: x[k] for k in ("type", "query", "state", "outcome")} for x in absence.report(s)]
            rows.append(row)
    keys = ("new_angles", "texts_read", "sources_read", "actions")
    return {"split": split, "data_sha256": hashlib.sha256(FILES[split].read_bytes()).hexdigest(), "questions": len(rows),
            "same_start": sum(r["same_start"] for r in rows),
            "totals": {a: {k: sum(r[a][k] for r in rows) for k in keys} for a in ARMS},
            "seeds_versus": {a: {"more": sum(r["seeds"]["new_angles"] > r[a]["new_angles"] for r in rows),
                                 "fewer": sum(r["seeds"]["new_angles"] < r[a]["new_angles"] for r in rows)} for a in ARMS if a != "seeds"},
            "searched": {a: dict(Counter(f"{s['type']}: {s['outcome']}" for r in rows for s in r[a]["seeds"] if s["outcome"]))
                         for a in ("notes", "seeds")},
            "results": rows}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("split", choices=sorted(FILES))
    parser.add_argument("directory", type=Path, help="New directory for the journals")
    args = parser.parse_args()
    print(json.dumps(compare(args.split, args.directory), indent=1, ensure_ascii=False))
