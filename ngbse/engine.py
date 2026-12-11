"""Bounded temporal-gap experiment, optionally recorded in a local Ledger."""
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Callable
from .ledger import Ledger


@dataclass(frozen=True)
class Source:
    id: str
    publisher: str
    reference: str


@dataclass(frozen=True)
class Observation:
    source_id: str
    record: str
    field: str
    value: str
    version_at: str


def instant(value: str) -> datetime:
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError("Timezone required")
    return dt


def investigate(record: str, field: str, current: Source, archive: Source,
                collect: Callable[[Source, str, str], Observation | None],
                max_calls: int = 2, *, ledger: Ledger | None = None) -> dict:
    """Compare two authorized versions; no claim about event time or authenticity."""
    if type(max_calls) is not int or not 1 <= max_calls <= 2:
        raise ValueError("This prototype permits one or two calls")
    if not record.strip() or not field.strip():
        raise ValueError("Record and field are required")
    if (current.id == archive.id or current.publisher != archive.publisher
            or current.reference == archive.reference
            or any(not value.strip() for source in (current, archive)
                   for value in (source.id, source.publisher, source.reference))):
        raise ValueError("Distinct versions from the same declared publisher required")
    attempts, evidence, observation_ids = [], [], []
    gaps = [{"id": "earlier-version", "status": "open",
             "question": f"What did an earlier version report for {field}?"}]
    if ledger is not None:
        head = ledger.read()["head"]
        if head["count"] != 0:
            raise ValueError("Use a new empty journal for this experiment")
        ledger.append_many([
            ("run", "run_started", {"question": f"{record}: {field}", "scope": "Two declared source versions", "max_calls": max_calls, "mode": "unverified"}),
            *[(f"source:{s.id}", "source_registered",
               {"publisher": s.publisher, "reference": s.reference,
                "origin": f"{s.publisher}:{record}", "kind": "unverified"}) for s in (current, archive)],
            ("earlier-version", "gap_opened", {"type": "temporal", "question": gaps[0]["question"],
              "expected": "Earlier version of the same record and field", "basis": [f"source:{current.id}", f"source:{archive.id}"]}),
        ], expected_head=head)

    def fetch(source: Source, seed_id=None):
        if len(attempts) >= max_calls:
            return None
        attempt = {"source": asdict(source), "record": record, "field": field}
        attempts.append(attempt)
        aid = f"attempt:{len(attempts)}"
        if ledger is not None:
            ledger.append(aid, "attempt_started",
                          {"source_id": f"source:{source.id}", "query": f"{record}: {field}", "seed_id": seed_id})
        item = None
        try:
            candidate = collect(source, record, field)
            if candidate is None:
                attempt["status"] = "no_result"
            elif not isinstance(candidate, Observation) or (candidate.source_id, candidate.record, candidate.field) != (source.id, record, field):
                attempt["status"] = "rejected_scope"
            else:
                if not isinstance(candidate.value, str) or not candidate.value.strip():
                    raise ValueError("Missing field value")
                instant(candidate.version_at)
                item = candidate
                evidence.append({"source": asdict(source), "observation": asdict(item)})
                attempt["status"] = "observed"
        except Exception:
            attempt["status"] = "error"
        # Storage errors must not be swallowed as provider errors.
        if ledger is not None:
            events = []
            if item is not None:
                oid = f"observation:{len(attempts)}"
                events.append((oid, "observation_recorded",
                               {"attempt_id": aid, "record": item.record, "field": item.field,
                                "value": item.value, "version_at": item.version_at,
                                "locator": f"{item.record}:{item.field}"}))
                observation_ids.append(oid)
            events.append((f"finish:{len(attempts)}", "attempt_finished",
                           {"attempt_id": aid, "status": attempt["status"]}))
            ledger.append_many(events)
        return item

    latest = fetch(current)
    if latest is not None and max_calls > 1:
        if ledger is not None:
            ledger.append("seed:earlier", "seed_proposed",
                          {"gap_id": "earlier-version", "question": gaps[0]["question"],
                           "source_id": f"source:{archive.id}"})
        earlier = fetch(archive, "seed:earlier")
    else:
        earlier = None
    outcome = "unresolved"
    if latest is not None and earlier is not None:
        if instant(earlier.version_at) < instant(latest.version_at):
            outcome = "different_versions" if earlier.value != latest.value else "same_observed_value"
            gaps[0]["status"] = "resolved_for_observed_versions"
            if outcome == "different_versions":
                gaps.append({"id": "exact-change-time", "status": "open",
                             "question": "When and why did the recorded value change?"})
        else:
            gaps[0]["reason"] = "versions_not_ordered"
    else:
        gaps[0]["reason"] = "budget" if latest is not None and max_calls == 1 else "insufficient_observations"
    if ledger is not None:
        resolved = gaps[0]["status"] == "resolved_for_observed_versions"
        events = [("assessment:earlier", "gap_assessed",
                   {"gap_id": "earlier-version", "status": gaps[0]["status"] if resolved else "unresolved",
                    "reason": outcome if resolved else gaps[0]["reason"], "observation_ids": observation_ids})]
        if resolved:
            events.append(("claim:comparison", "claim_recorded", {"type": "inference",
                           "statement": f"Declared versions: {outcome}"}))
            for oid in observation_ids:
                events.append((f"link:{oid}", "claim_linked", {"claim_id": "claim:comparison",
                               "observation_id": oid, "relation": "context"}))
        if outcome == "different_versions":
            events.append(("exact-change-time", "gap_opened", {"type": "temporal", "question": gaps[1]["question"],
                          "expected": "Dated authoritative change record and explanation",
                          "basis": observation_ids}))
        events.append(("stop", "run_stopped", {"reason": outcome if resolved else gaps[0]["reason"]}))
        ledger.append_many(events)
    result = {"record": record, "field": field, "outcome": outcome,
              "attempts": attempts, "evidence": evidence, "gaps": gaps,
              "scope": "Recorded values only; no claim about real-world event time or cause."}
    if ledger is not None:
        result["ledger_head"] = ledger.read()["head"]
    return result
