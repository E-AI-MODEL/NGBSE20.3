"""Advisory research seed planning, independent of model and search providers.

A selected plan is not execution permission. Only explicit field expectations
have a structured task in this version. All other questions remain visible.
"""
from __future__ import annotations

import argparse
import hashlib
import json

from .gaps import detect
from .ledger import Ledger, canonical


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def candidate_id(payload):
    return "candidate:" + digest(payload)


def require_active(snapshot):
    s = snapshot["state"]
    if s["run"] is None or s["stop"] is not None:
        raise ValueError("Seed planning requires an active run")
    return s


def rule_candidates(gap, state):
    """No generic search fallback: a question without a task stays a question."""
    sources = gap.candidate_sources or (None,)
    expected = [state["expectations"][ref] for ref in gap.basis
                if ref in state["expectations"] and
                gap.type == "expected_" + state["expectations"][ref]["type"]]
    result = []
    for sid in sources:
        exp = expected[0] if len(expected) == 1 and sid in expected[0]["source_ids"] else None
        payload = {
            "origin": "rule", "producer": "gap-engine",
            "gap_id": gap.id, "basis": sorted(set([gap.id, *gap.basis])),
            "question": gap.question, "expected": gap.expected,
            "counter_observation": "A relevant observation that fails to meet the stated expectation or conflicts with the recorded value.",
            "rationale": gap.rationale, "source_id": sid,
            "task": "field_lookup" if exp else "review_question",
            "record": exp["record"] if exp else None,
            "field": exp["field"] if exp else None,
            "query": canonical([exp["record"], exp["field"]]) if exp else None,
        }
        result.append((candidate_id(payload), payload))
    return result


# Explicit planning heuristic, not learned weights or measured utility.
# Within each level, caller preference and availability outrank rule ordering.
RULE_ORDER = {"expected_evidence": 0, "expected_method": 1,
              "expected_observability": 2, "expected_temporal": 3,
              "expected_coverage": 4}


def plan(ledger, *, allowed_sources=(), max_new_calls=0, preferred_gaps=(), deferred_candidates=()):
    snapshot = ledger.read()
    s = require_active(snapshot)
    allowed, preferred = tuple(allowed_sources), tuple(preferred_gaps)
    if (len(set(allowed)) != len(allowed) or set(allowed) - s["sources"].keys()
            or len(set(preferred)) != len(preferred)):
        raise ValueError("Unknown or duplicate planning scope")
    if type(max_new_calls) is not int or max_new_calls < 0:
        raise ValueError("Nonnegative call budget required")
    current = detect(snapshot)
    if set(preferred) - (s["gaps"].keys() | {g.id for g in current}):
        raise ValueError("Unknown preferred gap")
    entries = []
    all_candidates = dict(s["seed_candidates"])
    active = {g.id: g for g in current}
    for gap in current:
        if gap.id not in s["gaps"]:
            entries.append((gap.id, "gap_detected", gap.payload()))
        for cid, payload in rule_candidates(gap, s):
            if cid not in all_candidates:
                entries.append((cid, "seed_candidate_recorded", payload))
                all_candidates[cid] = payload

    deferred = tuple(deferred_candidates)
    if len(set(deferred)) != len(deferred) or any(cid not in all_candidates or all_candidates[cid]["task"] != "field_lookup" or all_candidates[cid]["origin"] != "rule" for cid in deferred):
        raise ValueError("Invalid advisory carry deferral")
    # Deferral follows the exact current source/query even if a changed basis
    # creates another candidate ID during this invocation. It does not mark
    # any question answered; the caller can explicitly revisit next time.
    deferred_keys = {(all_candidates[cid]["source_id"], all_candidates[cid]["query"]) for cid in deferred}
    deferred_set = {cid for cid, seed in all_candidates.items() if seed["origin"] == "rule" and seed["task"] == "field_lookup" and (seed["source_id"], seed["query"]) in deferred_keys}
    remaining = s["run"]["max_calls"] - len(s["attempts"])
    limit = min(max_new_calls, remaining)
    # The first explicit caller preference wins. Otherwise order by rule,
    # topic and source ID. This is a deterministic tie-breaker, not quality.
    # A new observation gives the same question a new gap ID. The preference
    # follows the topic then, as deferral above follows the source and query.
    preference = {gid: i for i, gid in enumerate(preferred)}
    topic_preference = {}
    for gid, i in preference.items():
        gap = active[gid].payload() if gid in active else s["gaps"][gid]
        topic_preference.setdefault(gap["topic_key"], i)

    def rank(item):
        cid, seed = item
        gap = active.get(seed["gap_id"])
        place = preference.get(seed["gap_id"])
        if place is None:
            place = topic_preference.get(gap.topic_key, len(preferred)) if gap else len(preferred)
        return (place,
                RULE_ORDER.get(gap.type, 99) if gap else 99,
                gap.topic_key if gap else "", seed["source_id"] or "", cid)

    decisions, topics = [], set()
    selected = 0
    for cid, seed in sorted(all_candidates.items(), key=rank):
        gid, sid = seed["gap_id"], seed["source_id"]
        old_gap = s["gaps"].get(gid, {})
        if cid in deferred_set:
            status = "carry_review_deferred"
        elif seed["origin"] == "ballm":
            status = "needs_review"
        elif gid not in active:
            status = "historical"
        elif old_gap.get("status", "open") not in {"open", "unresolved"}:
            status = "gap_inactive"
        elif sid is None:
            status = "no_source"
        elif sid not in allowed:
            status = "source_not_allowed"
        elif s["sources"][sid]["kind"] == "generated" or (
                s["sources"][sid]["kind"] == "fixture" and s["run"]["mode"] != "fixture"):
            status = "source_kind_ineligible"
        elif seed["task"] != "field_lookup":
            status = "needs_review"
        elif any(a["source_id"] == sid and a["status"] == "pending" for a in s["attempts"].values()):
            status = "pending_source"
        elif any(a["source_id"] == sid and a["query"] == seed["query"] for a in s["attempts"].values()):
            status = "already_attempted"
        elif active[gid].topic_key in topics:
            status = "same_topic_deferred"
        elif selected >= limit:
            status = "budget_deferred"
        else:
            status = "selected"
            topics.add(active[gid].topic_key)
            selected += 1
        decisions.append({"candidate_id": cid, "status": status})

    body = {"allowed_sources": sorted(allowed), "preferred_gaps": list(preferred),
            "call_limit": limit, "decisions": decisions}
    if deferred:
        body["deferred_candidates"] = sorted(deferred_set)
    pid = "plan:" + digest(body)
    if pid not in s["seed_plans"]:
        entries.append((pid, "seed_plan_recorded", body))
    if entries:
        ledger.append_many(entries, expected_head=snapshot["head"])
    return {"plan_id": pid, "analyzed_head": snapshot["head"],
            "candidates": all_candidates, **body,
            "scope": "Advisory plan; no provider calls, evidence, gap resolution or execution authorization."}


def main():
    parser = argparse.ArgumentParser(description="Prepare an advisory local seed plan.")
    parser.add_argument("journal")
    parser.add_argument("--allow-source", action="append", default=[])
    parser.add_argument("--prefer-gap", action="append", default=[])
    parser.add_argument("--calls", type=int, default=0)
    args = parser.parse_args()
    print(json.dumps(plan(Ledger(args.journal), allowed_sources=args.allow_source,
                          preferred_gaps=args.prefer_gap, max_new_calls=args.calls),
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
