"""Technically enforced freshness for SIL findings.

Five dates are kept apart: original publication, the relevant event, a
verified substantive change, the representation's version time and retrieval.
Only an event or a verified substantive change can make a finding current.
Retrieval time never does; a version timestamp alone is "modification_unverified".
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime, timedelta, timezone

MAX_WINDOW_DAYS = 30
SKEW = timedelta(minutes=10)
CURRENT = {"current_priority", "current"}


def parse(value):
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("Timestamp must be a string")
    text = value.strip()
    if len(text) == 10:
        text += "T00:00:00+00:00"
    dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError("Timezone required")
    return dt.astimezone(timezone.utc)


@dataclass(frozen=True)
class Window:
    reference: datetime          # frozen UTC reference time of the run
    days: int = 30
    priority_days: int = 7

    def __post_init__(self):
        if self.reference.tzinfo is None:
            raise ValueError("Reference time must be timezone-aware")
        if type(self.days) is not int or not 1 <= self.days <= MAX_WINDOW_DAYS:
            raise ValueError("Window must be 1-30 days; it is never widened silently")
        if type(self.priority_days) is not int or not 1 <= self.priority_days <= self.days:
            raise ValueError("Priority window must lie inside the research window")

    @property
    def start(self):
        return self.reference - timedelta(days=self.days)

    @property
    def priority_start(self):
        return self.reference - timedelta(days=self.priority_days)

    def manifest(self):
        return {"reference_utc": self.reference.isoformat(), "window_days": self.days,
                "priority_days": self.priority_days, "window_start_utc": self.start.isoformat(),
                "priority_start_utc": self.priority_start.isoformat()}


@dataclass(frozen=True)
class Dates:
    published_at: str | None = None
    event_at: str | None = None
    change_at: str | None = None      # only set when a dated version comparison showed a substantive change
    version_at: str | None = None
    retrieved_at: str | None = None


def classify(dates: Dates, window: Window):
    """Return status, basis and reasons. Unparseable dates are treated as absent and reported."""
    reasons, parsed = [], {}
    for name, value in asdict(dates).items():
        try:
            parsed[name] = parse(value)
        except (ValueError, TypeError):
            parsed[name] = None
            reasons.append(f"{name}_unparseable")
    limit = window.reference + SKEW
    future = [n for n, v in parsed.items() if n != "retrieved_at" and v is not None and v > limit]
    if future:
        return {"status": "future_rejected", "basis": None, "basis_at": None,
                "reasons": reasons + [f"{n}_after_reference" for n in future]}
    basis_name = "change_at" if parsed["change_at"] else ("event_at" if parsed["event_at"] else None)
    if basis_name is None:
        if parsed["version_at"] and parsed["version_at"] >= window.start:
            return {"status": "modification_unverified", "basis": None, "basis_at": None,
                    "reasons": reasons + ["recent_version_timestamp_without_verified_substantive_change"]}
        return {"status": "undated_review", "basis": None, "basis_at": None,
                "reasons": reasons + ["no_event_or_change_date"]}
    basis = parsed[basis_name]
    if basis < window.start:
        status = "stale_republished" if parsed["published_at"] and parsed["published_at"] >= window.start else "historical"
        return {"status": status, "basis": basis_name, "basis_at": basis.isoformat(),
                "reasons": reasons + ["event_before_window" + ("_recently_republished" if status == "stale_republished" else "")]}
    status = "current_priority" if basis >= window.priority_start else "current"
    return {"status": status, "basis": basis_name, "basis_at": basis.isoformat(), "reasons": reasons}


def in_window(value, window):
    try:
        dt = parse(value)
    except (ValueError, TypeError):
        return False
    return dt is not None and window.start <= dt <= window.reference + SKEW
