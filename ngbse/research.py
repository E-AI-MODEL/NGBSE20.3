"""Bounded local research loop: plan, reserve, collect, reassess, repeat."""
from __future__ import annotations

import argparse
import json
import uuid
from dataclasses import asdict

from .collectors import CollectionResult, FieldObservation, LocalSnapshots
from .gaps import detect
from .ledger import Ledger, ConflictError, ATTEMPT_STATUSES, expectation_records, utc_time
from .seeds import plan, require_active


def normalize(result, seed):
    if not isinstance(result, CollectionResult) or result.status not in ATTEMPT_STATUSES:
        return CollectionResult("error")
    obs = result.observation
    if result.status not in {"observed", "partial"}:
        return result if obs is None else CollectionResult("error")
    if not isinstance(obs, FieldObservation):
        return CollectionResult("error")
    if (obs.source_id, obs.record, obs.field) != (seed["source_id"], seed["record"], seed["field"]):
        return CollectionResult("rejected_scope")
    try:
        if any(not isinstance(value, str) or not value.strip() or len(value.encode("utf-8")) > 100_000
               for value in (obs.value, obs.locator)):
            raise ValueError("Invalid observation")
        utc_time(obs.version_at)
    except (ValueError, TypeError, UnicodeError, OverflowError):
        return CollectionResult("error")
    return result


def record_check(ledger, aid):
    snap = ledger.read()
    state = snap["state"]
    attempt = state["attempts"][aid]
    exp_id = attempt["expectation_id"]
    exp = state["expectations"][exp_id]
    matches, versions = expectation_records(state, exp)
    payload = {"attempt_id": aid, "expectation_id": exp_id, "observation_ids": sorted(matches),
               "status": "met_in_records" if len(versions) >= exp["min_versions"] else "unmet"}
    ledger.append("check:" + aid, "expectation_checked", payload, expected_head=snap["head"])


def report(ledger, loop_id):
    snap = ledger.read()
    s = snap["state"]
    loop = s["research_loops"][loop_id]
    ids = loop["attempt_ids"]
    return {"loop_id": loop_id, "reason": loop["reason"], "status": loop["status"],
            "attempts": [{"id": aid, **s["attempts"][aid]} for aid in ids],
            "checks": [check for check in s["expectation_checks"].values() if check["attempt_id"] in ids],
            "current_gaps": [{"id": g.id, **g.payload()} for g in detect(snap)],
            "remaining_run_calls": s["run"]["max_calls"] - len(s["attempts"]),
            "head": snap["head"],
            **({"carry_receipt": loop["carry_receipt"]} if "carry_receipt" in loop else {}),
            "scope": "Recorded field observations, not validated truth or completeness."}


def run(ledger, collector, *, allowed_sources=(), max_new_calls=0, preferred_gaps=(), deferred_candidates=(), expected_head=None, carry_receipt=None):
    """One local synchronous invocation. Each iteration reserves one attempt.

    collector is a trusted caller-supplied read-only capability, not a model
    or a sandbox. No automatic retries, external writes, or network client.
    """
    snap = ledger.read()
    if expected_head is not None and snap["head"] != expected_head:
        raise ConflictError("Journal changed since carry preparation")
    s = require_active(snap)
    allowed, preferred = tuple(allowed_sources), tuple(preferred_gaps)
    if (len(set(allowed)) != len(allowed) or set(allowed) - s["sources"].keys()
            or len(set(preferred)) != len(preferred)
            or set(preferred) - (s["gaps"].keys() | {g.id for g in detect(snap)})):
        raise ValueError("Unknown or duplicate research scope")
    if type(max_new_calls) is not int or max_new_calls < 0:
        raise ValueError("Nonnegative call budget required")
    if not callable(collector):
        raise ValueError("Collector must be callable")
    deferred = tuple(deferred_candidates)
    if len(set(deferred)) != len(deferred) or any(cid not in s["seed_candidates"] or s["seed_candidates"][cid]["origin"] != "rule" or s["seed_candidates"][cid]["task"] != "field_lookup" for cid in deferred):
        raise ValueError("Invalid advisory carry deferral")
    limit = min(max_new_calls, s["run"]["max_calls"] - len(s["attempts"]))
    loop_id = "loop:" + uuid.uuid4().hex
    opening = {"allowed_sources": sorted(allowed), "call_limit": limit}
    if carry_receipt is not None:
        if (expected_head is None or carry_receipt.get("current_head") != expected_head
                or carry_receipt.get("deferred_candidates") != list(deferred)
                or carry_receipt.get("preferred_gaps") != list(preferred)):
            raise ValueError("Carry receipt does not match prepared planning options")
        opening["carry_receipt"] = carry_receipt
    ledger.append(loop_id, "research_loop_started", opening, expected_head=snap["head"])
    reason = "invocation_budget"
    for index in range(limit):
        advisory = plan(ledger, allowed_sources=allowed, max_new_calls=1, preferred_gaps=preferred, deferred_candidates=deferred)
        selected = [row["candidate_id"] for row in advisory["decisions"] if row["status"] == "selected"]
        if not selected:
            reason = "no_eligible_candidates"
            break
        cid, = selected
        # Re-read after planning, and derive current rule candidates again.
        # The transaction checks the actual current head and replayed eligibility.
        fresh = ledger.read()
        state = fresh["state"]
        seed = state["seed_candidates"][cid]
        if seed["gap_id"] not in {g.id for g in detect(fresh)}:
            raise ConflictError("Selected gap changed before execution")
        aid = loop_id + ":attempt:" + str(index + 1)
        ledger.append(aid, "planned_attempt_started",
                      {"loop_id": loop_id, "plan_id": advisory["plan_id"], "candidate_id": cid},
                      expected_head=fresh["head"])
        try:
            result = normalize(collector(seed["source_id"], dict(state["sources"][seed["source_id"]]),
                                         seed["record"], seed["field"]), seed)
        except Exception:
            # Never include raw provider errors; BaseException leaves a pending attempt.
            result = CollectionResult("error")
        events = []
        if result.observation is not None:
            payload = asdict(result.observation)
            del payload["source_id"]
            events.append((aid + ":observation", "observation_recorded", {"attempt_id": aid, **payload}))
        events.append((aid + ":finish", "attempt_finished", {"attempt_id": aid, "status": result.status}))
        ledger.append_many(events)
        record_check(ledger, aid)
    # Refresh the candidate inventory even when no calls remain.
    plan(ledger, allowed_sources=allowed, max_new_calls=0, preferred_gaps=preferred, deferred_candidates=deferred)
    final = ledger.read()
    if len(final["state"]["attempts"]) >= final["state"]["run"]["max_calls"]:
        reason = "run_budget"
    ledger.append(loop_id + ":stop", "research_loop_finished",
                  {"loop_id": loop_id, "reason": reason}, expected_head=final["head"])
    return report(ledger, loop_id)


def abandon_interrupted(ledger, loop_id, *, worker_stopped=False):
    """Explicit local recovery only after the operator confirms the worker stopped.

    Does not retry calls, infer their outcome, or pretend pending work succeeded.
    """
    if worker_stopped is not True:
        raise ValueError("Confirm that the original worker has stopped")
    snap = ledger.read()
    s = require_active(snap)
    loop = s["research_loops"].get(loop_id)
    if loop is None or loop["status"] != "running":
        raise ValueError("No matching interrupted loop")
    events = []
    for aid in loop["attempt_ids"]:
        if s["attempts"][aid]["status"] == "pending":
            if s["attempts"][aid]["observations"]:
                # Preserve recorded partial data; ordinary runtime commits observation+finish atomically.
                status = "partial"
            else:
                status = "error"
            events.append((aid + ":abandon", "attempt_finished", {"attempt_id": aid, "status": status}))
    events.append((loop_id + ":stop", "research_loop_finished", {"loop_id": loop_id, "reason": "interrupted"}))
    ledger.append_many(events, expected_head=snap["head"])
    return report(ledger, loop_id)


def main():
    parser = argparse.ArgumentParser(description="Run explicitly scoped local snapshot research.")
    parser.add_argument("journal")
    parser.add_argument("--bind", action="append", default=[], metavar="SOURCE_ID=FILE")
    parser.add_argument("--calls", type=int, default=0)
    args = parser.parse_args()
    bindings = {}
    for item in args.bind:
        sid, sep, path = item.partition("=")
        if not sep or not sid or not path or sid in bindings:
            parser.error("Use a unique SOURCE_ID=FILE binding")
        bindings[sid] = path
    print(json.dumps(run(Ledger(args.journal), LocalSnapshots(bindings),
                         allowed_sources=tuple(bindings), max_new_calls=args.calls),
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
