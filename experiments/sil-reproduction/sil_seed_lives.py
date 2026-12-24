"""What became of the seeds that travelled between runs. Read-only: journals are verified and never written.

    python experiments/sil-reproduction/sil_seed_lives.py RUN_DIR [RUN_DIR ...]      # oldest first, one carry chain

Counts events that the journals hold, no scores. A seed 'reached' a page when a search based on that seed listed it
and nothing earlier in the chain, nor another search in the same run, had listed it. Whether the page matters is not judged.
A run in which no search at all leads to a citation cannot show that seeds do not: read the last column first.
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), str(HERE)]

from ngbse.ledger import Ledger  # noqa: E402

WEIGHT = 0        # no step of the pipeline gives a carried seed more
FINDINGS = ("new_current_findings", "candidate_findings", "confirmed_prior_findings", "nuanced_or_refuted_prior_findings")


def load(directory):
    """One run whose journal replays and equals the head that its result names."""
    directory = Path(directory)
    result = json.loads((directory / "result.json").read_text())
    snap = Ledger(directory / "journal.sqlite").read()
    if snap["head"] != result["ledger"]["head_after_stop"]:
        raise ValueError(f"Journal of {directory.name} does not match its result")
    return {"id": directory.name, "state": snap["state"], "result": result, "previous": (result["carry"]["previous"] or {}).get("previous_run")}


def urls(value):
    """Every address inside a finding."""
    if isinstance(value, dict):
        return set().union(*map(urls, value.values())) if value else set()
    if isinstance(value, list):
        return set().union(*map(urls, value)) if value else set()
    return {value} if isinstance(value, str) and value.startswith("https://") and " " not in value else set()


def explained(finding):
    """Observations behind the possible origins that a finding names."""
    return {oid for x in finding.get("explanations") or [] for oid in x["observations"]}


def lives(directories):
    runs = [load(d) for d in directories]
    for before, after in zip(runs, runs[1:]):
        if after["previous"] != before["id"]:
            raise ValueError(f"{after['id']} did not carry from {before['id']}")
    seen, seeds, table, asked = set(), {}, [], set()
    for run in runs:
        s = run["state"]
        carried = {gid: g for gid, g in s["gaps"].items() if g["type"] == "carried_seed"}
        by_seed, own = {}, {}
        for row in s["discovery_searches"].values():
            hits = {h["url"] for h in row["hits"]}
            target = by_seed if set(row["basis"]) & carried.keys() else own
            for ref in (set(row["basis"]) & carried.keys()) or {None}:
                target.setdefault(ref, []).append((row, hits))
        elsewhere = {u for rows in own.values() for _, hits in rows for u in hits}
        read = {s["sources"][a["source_id"]]["reference"] for a in s["attempts"].values() if a["status"] in {"observed", "partial"}}
        cited = set().union(*(urls(run["result"]["categories"].get(k, [])) for k in FINDINGS))
        repeats = urls(run["result"]["categories"].get("previously_reported", []))
        # A seed can also look a record up. That lists no pages, so it is counted by itself.
        looked = {}
        for aid, a in s["attempts"].items():
            gap_id = (s["seeds"].get(a.get("seed_id")) or {}).get("gap_id")
            if gap_id in carried:
                looked.setdefault(gap_id, []).append(aid)
        in_findings = {s["observations"][o]["attempt_id"] for k in FINDINGS for f in run["result"]["categories"].get(k, []) for o in explained(f)}
        in_repeats = {s["observations"][o]["attempt_id"] for f in run["result"]["categories"].get("previously_reported", []) for o in explained(f)}
        in_older = {s["observations"][o]["attempt_id"] for f in run["result"].get("carried_explanations") or [] for o in explained(f)}
        lookups = {aid for ids in looked.values() for aid in ids}
        reached_all, queries = set(), set()
        for gid, gap in carried.items():
            life = seeds.setdefault(gid, {"question": gap["question"], "weight": WEIGHT, "runs": []})
            last = gap["assessments"][-1] if gap["assessments"] else {}
            state = ("first_asked" if last.get("status") == "open" and not last["observation_ids"] else
                     "reactivated" if last.get("status") == "open" else "dormant" if last.get("status") == "unresolved"
                     else "expired" if last.get("status") == "dismissed" else "not_assessed")
            reached = {u for _, hits in by_seed.get(gid, []) for u in hits} - elsewhere - seen
            reached_all |= reached
            for row, _ in by_seed.get(gid, []):
                queries.add((row["provider"], row["query"]))
            life["runs"].append({"run": run["id"], "state": state, "searches": len(by_seed.get(gid, [])), "lookups": len(looked.get(gid, [])), "reached": len(reached),
                                 "read": len(reached & read), "cited": len(reached & cited)})
        repeated = len(queries & asked)
        states = [life["runs"][-1]["state"] for life in seeds.values() if life["runs"][-1]["run"] == run["id"]]
        table.append({"run": run["id"], "carried_in": len(carried), **{k: states.count(k) for k in ("reactivated", "first_asked", "dormant", "expired")},
                      "searches": len(queries), "same_search_as_earlier_run": repeated, "pages_reached": len(reached_all),
                      "pages_read": len(reached_all & read), "pages_cited_in_findings": len(reached_all & cited),
                      "pages_cited_in_repeated_findings": len(reached_all & repeats),
                      "pages_of_other_searches_cited_in_findings": len(elsewhere & cited),
                      "lookups": len(lookups), "lookups_observed": sum(s["attempts"][a]["status"] == "observed" for a in lookups),
                      "lookups_cited_in_findings": len(lookups & in_findings), "lookups_cited_in_repeated_findings": len(lookups & in_repeats),
                      "lookups_naming_an_origin_of_an_older_change": len(lookups & in_older)})
        asked |= {(r["provider"], r["query"]) for r in s["discovery_searches"].values()}
        seen |= elsewhere | {u for rows in by_seed.values() for _, hits in rows for u in hits}
    all_runs = [r for x in seeds.values() for r in x["runs"]]
    return {"runs": table, "seeds": len(seeds), "weight": WEIGHT,
            "ever_worded_a_search": sum(any(r["searches"] for r in x["runs"]) for x in seeds.values()),
            "ever_reached_a_page": sum(any(r["reached"] for r in x["runs"]) for x in seeds.values()),
            "ever_cited_in_a_finding": sum(any(r["cited"] for r in x["runs"]) for x in seeds.values()),
            "woken_without_a_search": sum(r["state"] == "reactivated" and not r["searches"] and not r["lookups"] for r in all_runs),
            "lives": seeds}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("runs", nargs="+", type=Path)
    parser.add_argument("--summary", action="store_true", help="Leave out the life of each single seed")
    args = parser.parse_args()
    out = lives(args.runs)
    if args.summary:
        del out["lives"]
    print(json.dumps(out, indent=1, ensure_ascii=False))
