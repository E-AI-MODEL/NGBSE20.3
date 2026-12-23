"""Opt-in live comparison on the frozen archive questions: one run per question, scored before and after the fallback.

Both arms share the same run and the same total of six actions; the second arm only spends what the first left.
A question counts as answered when the expected phrase stands in a captured document. No model, no judgement.
"""
import argparse
import json
import re
import time
from pathlib import Path

from ngbse import archive
from ngbse.discovery import SearchResult
from ngbse.ledger import Ledger
from ngbse.orchestrator import Policy, execute

from .archive_v1 import CASES, VERSION, digest

ACTIONS = 6


def holds(ledger, phrase):
    texts = [re.sub(r"\s+", " ", d["text"]).casefold() for d in ledger.read()["state"]["documents"].values()]
    return phrase is not None and any(phrase in t for t in texts)


def compare(directory):
    directory.mkdir(parents=True, exist_ok=False)
    rows = []
    for case in CASES:
        ledger = Ledger.create(directory / (case["id"] + ".sqlite"))
        execute(ledger, case["question"], scope="Frozen archive question", open_discovery=True,
                providers={"fixed-address": lambda q, n, c=case: SearchResult("observed", [{"url": c["url"], "title": c["id"]}])},
                policy=Policy(max_actions=ACTIONS, max_rounds=1))
        s = ledger.read()["state"]
        row = {"id": case["id"], "kind": case["kind"], "live": [a.get("reason") for a in s["attempts"].values()],
               "without": holds(ledger, case["expect"]), "actions_without": len(s["attempts"]) + len(s["discovery_searches"])}
        begun, path = time.monotonic(), directory / (case["id"] + ".archive.sqlite")
        result = archive.recover(ledger, path)
        row["fallback"] = result["status"]
        row["with"] = row["without"] or (path.exists() and holds(Ledger(path), case["expect"]))
        row["actions_with"] = row["actions_without"] + result.get("actions", 0)
        row["extra_seconds"] = round(time.monotonic() - begun, 1)
        if path.exists():
            row["replay_equal"] = archive.report(Ledger(path)) == result
        if case["kind"] == "changed":
            result = archive.versions(case["url"], directory / (case["id"] + ".versions.sqlite"))
        row["index"] = [{"status": p["index"], "contents": [{k: c[k] for k in ("copies", "first", "last", "digest", "read")}
                                                              for c in p["contents"][:4]], "listed": len(p["contents"])}
                        for p in result["pages"]]
        rows.append(row)
    return {"set": VERSION, "set_sha256": digest(), "actions_per_question": ACTIONS, "results": rows,
            "answered_without": sum(r["without"] for r in rows), "answered_with": sum(r["with"] for r in rows),
            "scope": "Ten questions chosen for well-documented pages; not a population estimate."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("directory", type=Path, help="New directory for the journals")
    print(json.dumps(compare(parser.parse_args().directory), indent=1))
