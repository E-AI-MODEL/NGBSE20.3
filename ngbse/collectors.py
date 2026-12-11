"""Read-only local snapshot collector. No network, keys or source-driven paths."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from .ledger import utc_time

MAX_BYTES = 1_048_576


@dataclass(frozen=True)
class FieldObservation:
    source_id: str
    record: str
    field: str
    value: str
    version_at: str
    locator: str


@dataclass(frozen=True)
class CollectionResult:
    status: str
    observation: FieldObservation | None = None


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def pointer(value):
    return value.replace("~", "~0").replace("/", "~1")


class LocalSnapshots:
    """Trusted caller binds each source ID to one explicitly chosen local file.

    File contents and lookup fields cannot select paths or execute commands.
    A matching source reference is a declared identity, not authentication.
    """
    def __init__(self, bindings):
        self._bindings = {sid: Path(path).resolve() for sid, path in bindings.items()}

    def __call__(self, source_id, source, record, field):
        path = self._bindings.get(source_id)
        if path is None:
            return CollectionResult("not_configured")
        try:
            if not path.is_file():
                return CollectionResult("unreachable")
            with path.open("rb") as stream:
                raw = stream.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                return CollectionResult("error")
            doc = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
            if not isinstance(doc, dict) or set(doc) != {"source_reference", "version_at", "records"}:
                return CollectionResult("error")
            if doc["source_reference"] != source["reference"]:
                return CollectionResult("rejected_scope")
            version = utc_time(doc["version_at"])
            records = doc["records"]
            if not isinstance(records, dict):
                return CollectionResult("error")
            if record not in records:
                return CollectionResult("no_result")
            row = records[record]
            if not isinstance(row, dict):
                return CollectionResult("error")
            if field not in row:
                return CollectionResult("no_result")
            value = row[field]
            if not isinstance(value, str) or not value.strip() or len(value.encode("utf-8")) > 100_000:
                return CollectionResult("error")
            locator = "sha256:" + hashlib.sha256(raw).hexdigest() + "#/records/" + pointer(record) + "/" + pointer(field)
            return CollectionResult("observed", FieldObservation(source_id, record, field, value, version, locator))
        except OSError:
            return CollectionResult("unreachable")
        except (ValueError, TypeError, KeyError, UnicodeError, RecursionError):
            return CollectionResult("error")
