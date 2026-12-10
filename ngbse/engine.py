"""Deterministic, bounded temporal-gap experiment, independent of providers."""
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Callable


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
                max_calls: int = 2) -> dict:
    """Compare two explicitly authorized source versions; never infer event time."""
    if type(max_calls) is not int or not 1 <= max_calls <= 2:
        raise ValueError("This prototype permits one or two calls")
    if not record.strip() or not field.strip():
        raise ValueError("Record and field are required")
    if (current.id == archive.id or current.publisher != archive.publisher
            or current.reference == archive.reference
            or any(not value.strip() for source in (current, archive)
                   for value in (source.id, source.publisher, source.reference))):
        raise ValueError("Distinct versions from the same declared publisher required")
    attempts, evidence = [], []
    gaps = [{"id": "earlier-version", "status": "open",
             "question": f"What did an earlier version report for {field}?"}]

    def fetch(source: Source):
        if len(attempts) >= max_calls:
            return None
        attempt = {"source": asdict(source), "record": record, "field": field}
        attempts.append(attempt)
        try:
            item = collect(source, record, field)
            if item is None:
                attempt["status"] = "no_result"
                return None
            if not isinstance(item, Observation) or (item.source_id, item.record, item.field) != (source.id, record, field):
                attempt["status"] = "rejected_scope"
                return None
            if not isinstance(item.value, str) or not item.value.strip():
                raise ValueError("Missing field value")
            instant(item.version_at)
            evidence.append({"source": asdict(source), "observation": asdict(item)})
            attempt["status"] = "observed"
            return item
        except Exception:
            attempt["status"] = "error"
            return None

    latest = fetch(current)
    earlier = fetch(archive) if latest is not None else None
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
    return {"record": record, "field": field, "outcome": outcome,
            "attempts": attempts, "evidence": evidence, "gaps": gaps,
            "scope": "Recorded values only; no claim about real-world event time or cause."}
