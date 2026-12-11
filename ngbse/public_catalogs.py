"""Domain-neutral collector for explicitly registered JSON catalog schemas.

Schemas and endpoints are trusted operator configuration, not model output.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .collectors import CollectionResult, FieldObservation, pointer, unique_object
from .ledger import canonical, utc_time
from .public_transport import Endpoint, Download, MAX_BYTES, download


@dataclass(frozen=True)
class Field:
    name: str
    path: tuple[str, ...]
    kind: str = "text"

    def __post_init__(self):
        if (not self.name or not self.path or any(not isinstance(p, str) or not p for p in self.path)
                or self.kind not in {"text", "integer", "number", "boolean"}):
            raise ValueError("Invalid field mapping")


@dataclass(frozen=True)
class Catalog:
    endpoint: Endpoint
    publisher: str
    origin: str
    rows: tuple[str, ...]
    row_id: tuple[str, ...]
    version: tuple[str, ...]
    version_format: str
    count: tuple[str, ...] | None
    fields: tuple[Field, ...]
    metadata: tuple[Field, ...] = ()
    git_blob: str | None = None

    def __post_init__(self):
        paths = (self.rows, self.row_id, self.version) + ((self.count,) if self.count is not None else ())
        if (not isinstance(self.endpoint, Endpoint) or not self.publisher.strip() or not self.origin.strip()
                or any(not path or any(not isinstance(p, str) or not p for p in path) for path in paths)
                or self.version_format not in {"iso8601", "unix_ms"}
                or any(len({f.name for f in group}) != len(group) for group in (self.fields, self.metadata))
                or (self.git_blob is not None and not re.fullmatch(r"[a-f0-9]{40}", self.git_blob))):
            raise ValueError("Invalid catalog mapping")

    def source(self):
        return {"publisher": self.publisher, "origin": self.origin,
                "reference": self.endpoint.reference, "kind": "external"}


def at_path(obj, path):
    for key in path:
        if not isinstance(obj, dict):
            raise ValueError("Unexpected JSON structure")
        obj = obj[key]
    return obj


def source_version(value, form):
    if form == "iso8601":
        return utc_time(value)
    if type(value) is not int:
        raise ValueError("Expected Unix milliseconds")
    return (datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(milliseconds=value)).isoformat()


def field_value(value, kind):
    if value is None:
        return None
    if kind == "text":
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Expected nonempty text")
        text = value
    else:
        types = {"integer": (int,), "number": (int, float), "boolean": (bool,)}
        if type(value) not in types[kind]:
            raise ValueError("Unexpected field type")
        text = canonical(value)
    if len(text.encode("utf-8")) > 100_000:
        raise ValueError("Field too large")
    return text


def git_blob_id(body):
    return hashlib.sha1(b"blob " + str(len(body)).encode("ascii") + b"\0" + body,
                        usedforsecurity=False).hexdigest()


def decode(spec, raw, record, field):
    if not isinstance(raw, bytes) or not raw or len(raw) > MAX_BYTES:
        raise ValueError("Invalid document size")
    if spec.git_blob is not None and git_blob_id(raw) != spec.git_blob:
        raise ValueError("Pinned archive bytes do not match the reviewed Git object")
    doc = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object,
                     parse_constant=lambda _: (_ for _ in ()).throw(ValueError("Nonfinite JSON")))
    version = source_version(at_path(doc, spec.version), spec.version_format)
    rows = at_path(doc, spec.rows)
    if not isinstance(rows, list) or len(rows) > 100_000:
        raise ValueError("Invalid record collection")
    if spec.count is not None:
        count = at_path(doc, spec.count)
        if type(count) is not int or count != len(rows):
            raise ValueError("Catalog count mismatch")
    index = {}
    for i, row in enumerate(rows):
        rid = at_path(row, spec.row_id)
        if not isinstance(rid, str) or not rid.strip() or rid == "@catalog" or rid in index:
            raise ValueError("Invalid or duplicate record ID")
        index[rid] = (i, row)
    group = spec.metadata if record == "@catalog" else spec.fields
    mapping = next((f for f in group if f.name == field), None)
    if mapping is None:
        raise ValueError("Field mapping not configured")
    if record == "@catalog":
        obj, base = doc, ()
    elif record in index:
        i, obj = index[record]
        base = (*spec.rows, str(i))
    else:
        return None
    try:
        value = field_value(at_path(obj, mapping.path), mapping.kind)
    except KeyError:
        return None
    if value is None:
        return None
    location = "/" + "/".join(pointer(p) for p in (*base, *mapping.path))
    return value, version, location


def capture(directory, body, digest):
    if directory is None:
        return
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    target = directory / (digest + ".json")
    try:
        with target.open("xb") as stream:
            stream.write(body)
    except FileExistsError:
        if target.is_symlink() or not target.is_file() or target.stat().st_size != len(body):
            raise ValueError("Capture collision")
        if target.read_bytes() != body:
            raise ValueError("Capture collision")


class PublicCatalogs:
    """Explicit bindings only; one approved catalog GET per lookup, no retry."""
    def __init__(self, bindings, *, transport=download, capture_dir=None):
        if any(not isinstance(spec, Catalog) for spec in bindings.values()):
            raise ValueError("Only reviewed catalog mappings may be bound")
        self._bindings = dict(bindings)
        self._transport = transport
        self._capture_dir = Path(capture_dir).resolve() if capture_dir is not None else None

    def __call__(self, source_id, source, record, field):
        spec = self._bindings.get(source_id)
        if spec is None:
            return CollectionResult("not_configured")
        if source != spec.source():
            return CollectionResult("rejected_scope")
        group = spec.metadata if record == "@catalog" else spec.fields
        if not isinstance(record, str) or not record.strip() or field not in {f.name for f in group}:
            return CollectionResult("rejected_scope")
        try:
            result = self._transport(spec.endpoint)
            if not isinstance(result, Download):
                return CollectionResult("error")
            if result.status != "observed":
                return CollectionResult(result.status if result.status in
                                        {"blocked", "unreachable", "rate_limited", "error"} else "error")
            observation = decode(spec, result.body, record, field)
            if observation is None:
                return CollectionResult("no_result")
            value, version, location = observation
            digest = hashlib.sha256(result.body).hexdigest()
            capture(self._capture_dir, result.body, digest)
            return CollectionResult("observed", FieldObservation(source_id, record, field, value, version,
                                                                  "sha256:" + digest + "#" + location))
        except (ValueError, KeyError, TypeError, UnicodeError, OSError, OverflowError, RecursionError):
            return CollectionResult("error")
