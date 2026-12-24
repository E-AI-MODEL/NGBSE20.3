"""Offline, controlled trace ingestion; an observation is not a truth claim."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Iterable

from ngbse.ledger import Ledger, canonical, utc_time
from ngbse.document_contract import valid_digest

STAGES = frozenset(("origin", "representation", "retrieval_request", "retrieval_result",
                    "source_selection", "context", "memory_read", "memory_write",
                    "handoff_sent", "handoff_received", "tool_call", "tool_result",
                    "output", "action", "error"))
STATUSES = frozenset(("observed", "not_recorded", "not_observable", "unknown"))
FIELDS = frozenset(("run_id", "event_id", "parent_event_id", "stage", "event_at",
                    "captured_at", "status", "coverage", "facts"))
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,79}\Z")
LIMIT = 500
MAX_BYTES = 100_000


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _id(value):
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise ValueError("Invalid trace identifier")
    return value


def _pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def _validate(captures, run_id, fields):
    seen = {}
    manifest = []
    for raw, expected_sha in captures:
        if len(manifest) >= LIMIT:
            raise ValueError("Trace event limit; split into separate complete traces")
        if not isinstance(raw, bytes) or len(raw) > MAX_BYTES or not valid_digest(expected_sha):
            raise ValueError("Invalid capture bytes or digest")
        if digest(raw) != expected_sha:
            raise ValueError("Capture digest mismatch")
        try:
            row = json.loads(raw.decode("utf-8"), object_pairs_hook=_pairs)
        except (UnicodeError, ValueError):
            raise ValueError("Invalid captured event JSON") from None
        if not isinstance(row, dict) or set(row) != FIELDS:
            raise ValueError("Unexpected event fields")
        if row["run_id"] != run_id or row["stage"] not in STAGES or row["status"] not in STATUSES:
            raise ValueError("Invalid run, stage or status")
        eid = _id(row["event_id"])
        parent = row["parent_event_id"]
        stamp, captured = utc_time(row["event_at"]), utc_time(row["captured_at"])
        from datetime import datetime
        event_dt, capture_dt = datetime.fromisoformat(stamp), datetime.fromisoformat(captured)
        if capture_dt < event_dt or eid in seen:
            raise ValueError("Duplicate or future event")
        if parent is not None:
            _id(parent)
            if parent not in seen or seen[parent]["_event_dt"] > event_dt:
                raise ValueError("Missing or later parent")
        elif manifest:
            raise ValueError("Trace requires one root")
        if parent is None and row["stage"] != "origin":
            raise ValueError("Trace root must be origin")
        if row["coverage"] not in ("complete_projection", "partial", "none", "unknown"):
            raise ValueError("Invalid coverage")
        status, coverage, facts = row["status"], row["coverage"], row["facts"]
        if not isinstance(facts, dict) or not set(facts) <= fields:
            raise ValueError("Only predeclared projection fields permitted")
        if status != "observed" and facts:
            raise ValueError("Unobserved events cannot contain facts")
        if status == "not_recorded" and coverage != "complete_projection":
            raise ValueError("Not recorded requires explicit coverage")
        if status == "not_observable" and coverage != "none":
            raise ValueError("Not observable requires no coverage")
        if status == "unknown" and coverage != "unknown":
            raise ValueError("Unknown observation requires unknown coverage")
        if status == "observed" and coverage not in ("complete_projection", "partial"):
            raise ValueError("Observed event requires observable projection")
        # Null is explicit absence in the controlled projection, not a missing key.
        for value in facts.values():
            if value is not None and (not isinstance(value, str) or len(value) > 500):
                raise ValueError("Projection values must be short text or explicit null")
            if value is None and coverage != "complete_projection":
                raise ValueError("Explicit absence requires complete field projection")
        seen[eid] = {**row, "sha256": expected_sha, "_event_dt": event_dt}
        manifest.append(seen[eid])
    if not manifest:
        raise ValueError("Empty trace cannot establish observations")
    return manifest


def ingest(captures: Iterable[tuple[bytes, str]], journal_path: Path, *,
           run_id: str, fields: Iterable[str], mode: str,
           expected_stages: Iterable[str] = ()) -> dict:
    """Create one immutable NGBSE journal from authorized, structured capture bytes.

    Input is an externally instrumented projection, not generated model reasoning.
    Fixture and authorized runs stay separate; authorization is the caller's duty.
    Digests are checked, not proof of authenticity. Raw captures remain with caller.
    """
    _id(run_id)
    if mode not in ("fixture", "authorized"):
        raise ValueError("Mode must explicitly be fixture or authorized")
    field_set = frozenset(_id(field) for field in fields)
    if not field_set or len(field_set) > 32:
        raise ValueError("Declare one to 32 controlled fact or qualifier fields")
    expected = frozenset(expected_stages)
    if not expected <= STAGES:
        raise ValueError("Unknown expected stage")
    rows = _validate(captures, run_id, field_set)
    entries = [("run", "run_started", {"question": "Compare the observed controlled trace projections",
              "scope": "Offline controlled event capture", "max_calls": len(rows),
              "mode": "fixture" if mode == "fixture" else "unverified"})]
    observed = {}
    comparisons = []
    for row in rows:
        event_id, parent = row["event_id"], row["parent_event_id"]
        sid, aid = "source:" + event_id, "attempt:" + event_id
        entries.extend([
            (sid, "source_registered", {"publisher": "Controlled trace instrument",
                 "reference": "trace:" + run_id + ":" + event_id, "origin": None,
                 "kind": "fixture" if mode == "fixture" else "unverified"}),
            (aid, "attempt_started", {"source_id": sid, "query": "Read exact captured event", "seed_id": None}),
        ])
        def record(name, value):
            oid = "obs:" + digest(canonical([event_id, name]).encode())
            entries.append((oid, "observation_recorded", {"attempt_id": aid, "record": event_id,
                "field": name, "value": canonical(value), "version_at": row["captured_at"],
                "locator": "sha256:" + row["sha256"] + "#" + name}))
            return oid
        # The recorded status is telemetry about coverage, not an observed underlying event.
        record("capture_metadata", {k: row[k] for k in ("parent_event_id", "stage", "status",
                "coverage", "event_at", "captured_at", "sha256")})
        current = {}
        if row["status"] == "observed":
            for name, value in sorted(row["facts"].items()):
                value_digest = digest(canonical(value).encode())
                oid = record("projection:" + name, {"value_sha256": value_digest, "explicit_null": value is None})
                current[name] = (value_digest, oid, value is None)
        entries.append(("finish:" + event_id, "attempt_finished", {"attempt_id": aid, "status": "observed"}))
        if parent is not None:
            for field in sorted(field_set):
                a, b = observed[parent].get(field), current.get(field)
                if a is None or b is None:
                    outcome, basis = "not_comparable", []
                elif a[0] == b[0]:
                    outcome, basis = "same", [a[1], b[1]]
                else:
                    outcome, basis = "observed_projection_difference", [a[1], b[1]]
                comparisons.append({"from": parent, "to": event_id, "field": field,
                                    "outcome": outcome, "basis": basis})
        observed[event_id] = current
    entries.append(("stop", "run_stopped", {"reason": "Offline trace projection comparison completed"}))
    ledger = Ledger.create(journal_path)
    ledger.append_many(entries)
    replayed = ledger.read()
    return {"schema": "ngbse-controlled-trace/v1", "run_id": run_id, "mode": mode,
            "manifest": [{k: row[k] for k in ("event_id", "parent_event_id", "stage", "status", "coverage",
                           "event_at", "captured_at", "sha256")} for row in rows],
            "unreported_expected_stages": sorted(expected - {r["stage"] for r in rows}),
            "comparisons": comparisons, "ledger_head": replayed["head"],
            "limitations": ["Unreported is not proof of absence.",
                            "Comparisons cover only predeclared observed projections, not hidden reasoning or source truth.",
                            "Capture digest and journal chain do not prove authenticity, independence or completeness."]}
