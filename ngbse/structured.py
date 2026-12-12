"""Version 1 structured-source inspection. Pure derivation, no network.

All comparisons are of captured representations. Key overlap and a declared
version link are not independently verified identity, causation or chronology.
"""
from __future__ import annotations

import base64
import csv
import hashlib
import io
import json
import re
from collections import Counter
from decimal import Decimal, InvalidOperation

from .document_contract import MAX_RAW_BYTES
from .open_contract import endpoint_for

CHUNK_BYTES = 96 * 1024
MAX_NODES = 100_000
MAX_DEPTH = 32
MAX_TABLES = 64
MAX_FIELDS = 512
MAX_LINKS = 32
DISPLAY_CHANGES = 200
DISPLAY_ROWS = 100


class AnalysisLimit(ValueError):
    pass


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def pointer(parent, value):
    return parent + "/" + str(value).replace("~", "~0").replace("/", "~1")


def stable(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False)


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError("Non-finite JSON number")


def raw_chunks(raw):
    if not isinstance(raw, bytes) or not 1 <= len(raw) <= MAX_RAW_BYTES:
        raise ValueError("Invalid source payload")
    return [base64.b64encode(raw[i:i + CHUNK_BYTES]).decode("ascii")
            for i in range(0, len(raw), CHUNK_BYTES)]


def validate_chunk(value, index, size):
    if (type(index) is not int or index < 0 or index * CHUNK_BYTES >= size
            or not isinstance(value, str) or len(value) > (CHUNK_BYTES // 3 + 1) * 4):
        raise ValueError("Invalid structured raw chunk")
    try:
        raw = base64.b64decode(value, validate=True)
    except (ValueError, TypeError):
        raise ValueError("Invalid structured raw chunk") from None
    if (len(raw) != min(CHUNK_BYTES, size - index * CHUNK_BYTES)
            or base64.b64encode(raw).decode("ascii") != value):
        raise ValueError("Invalid structured raw chunk size or encoding")


def retained(state, document_id):
    doc = state["documents"][document_id]
    chunks = state.get("structured_raw", {}).get(document_id)
    if not chunks:
        raise ValueError("Original structured payload not retained")
    raw = b"".join(base64.b64decode(chunk, validate=True) for chunk in chunks)
    if len(raw) != doc["raw_size"] or sha(raw) != doc["raw_sha256"]:
        raise ValueError("Original structured payload hash mismatch")
    return raw


def validate_tree(root):
    count = 0
    stack = [(root, 0)]
    while stack:
        obj, depth = stack.pop()
        count += 1
        if count > MAX_NODES or depth > MAX_DEPTH:
            raise AnalysisLimit("Node/depth limit")
        if isinstance(obj, dict):
            if len(obj) > MAX_FIELDS:
                raise AnalysisLimit("Object field limit")
            for key, value in obj.items():
                key.encode("utf-8")
                if len(key) > 256:
                    raise AnalysisLimit("Field name length limit")
                stack.append((value, depth + 1))
        elif isinstance(obj, list):
            if len(obj) > MAX_NODES:
                raise AnalysisLimit("Array length limit")
            stack.extend((v, depth + 1) for v in obj)
        elif isinstance(obj, str):
            obj.encode("utf-8")
    return count


def parse(raw, format):
    if not isinstance(raw, bytes) or not 1 <= len(raw) <= MAX_RAW_BYTES:
        raise ValueError("Invalid input bytes")
    text = raw.decode("utf-8-sig")
    if format == "json":
        root = json.loads(text, object_pairs_hook=unique, parse_float=Decimal, parse_constant=reject_constant)
    elif format == "csv":
        reader = csv.reader(io.StringIO(text, newline=""), strict=True)
        header = next(reader, None)
        if not header or any(not h for h in header) or len(set(header)) != len(header):
            raise ValueError("CSV requires distinct nonempty headers")
        if len(header) > MAX_FIELDS:
            raise AnalysisLimit("CSV header limit")
        root = []
        for row in reader:
            if len(row) != len(header):
                raise ValueError("CSV row width mismatch")
            if (len(root) + 1) * (len(header) + 1) > MAX_NODES:
                raise AnalysisLimit("CSV cell limit")
            root.append(dict(zip(header, row)))
    else:
        raise ValueError("Not a structured format")
    validate_tree(root)
    return root


def kind(value):
    return {type(None): "null", str: "string", bool: "boolean", int: "integer",
            Decimal: "decimal", dict: "object", list: "array"}[type(value)]


def typed(value):
    tag = kind(value)
    if isinstance(value, dict):
        return [tag, {k: typed(v) for k, v in value.items()}]
    if isinstance(value, list):
        return [tag, [typed(v) for v in value]]
    if isinstance(value, Decimal):
        return [tag, str(value)]
    return [tag, value]


def signature(value):
    return stable(typed(value))


def preview(value):
    tag = kind(value)
    if tag in {"object", "array"} or (tag == "string" and len(value) > 240) or (
            tag in {"integer", "decimal"} and len(str(value)) > 240):
        encoded = signature(value).encode("ascii")
        return {"state": "present", "type": tag, "sha256": sha(encoded),
                "representation_bytes": len(encoded), "value_omitted": True}
    return {"state": "present", "type": tag, "value": str(value) if tag == "decimal" else value}


def flatten(obj, path="", out=None):
    if out is None:
        out = {}
    if isinstance(obj, dict) and obj:
        for key, value in sorted(obj.items()):
            flatten(value, pointer(path, key), out)
    else:
        out[path] = obj
        if len(out) > MAX_FIELDS:
            raise AnalysisLimit("Flattened field limit")
    return out


def key_index(rows, field):
    values = {}
    for index, row in enumerate(rows):
        if field not in row:
            return None
        value = row[field]
        if type(value) not in {str, int} or (isinstance(value, str) and not value.strip()):
            return None
        key = signature(value)
        if key in values:
            return None
        values[key] = index
    return values


def layout(root):
    tables, metadata = {}, {}

    def visit(value, path):
        if isinstance(value, list) and value and all(isinstance(row, dict) for row in value):
            if len(tables) >= MAX_TABLES:
                raise AnalysisLimit("Table limit")
            rows = [flatten(row) for row in value]
            names = set().union(*(row.keys() for row in rows))
            if len(names) > MAX_FIELDS:
                raise AnalysisLimit("Table field limit")
            common = set(rows[0]).intersection(*(set(r) for r in rows[1:]))
            keys = {f: index for f in sorted(common) if len(rows) >= 2
                    and (index := key_index(rows, f)) is not None}
            tables[path] = {"rows": rows, "keys": keys}
        elif isinstance(value, dict) and value:
            for k, v in sorted(value.items()):
                visit(v, pointer(path, k))
        else:
            metadata[path] = value
            if len(metadata) > MAX_FIELDS:
                raise AnalysisLimit("Metadata field limit")

    visit(root, "")
    return tables, metadata


def profile(tables, metadata, format):
    result = []
    for path, table in sorted(tables.items()):
        counts = {}
        for row in table["rows"]:
            for f, v in row.items():
                counts.setdefault(f, Counter())[kind(v)] += 1
        result.append({"path": path, "rows": len(table["rows"]),
                       "fields": [{"path": f, "types": dict(sorted(c.items())),
                                   "present": sum(c.values()), "missing": len(table["rows"]) - sum(c.values())}
                                  for f, c in sorted(counts.items())],
                       "candidate_keys": sorted(table["keys"])})
    return {"status": "inspected", "format": format,
            "locator": "JSON Pointer" if format == "json" else "CSV logical record index (0-based, header excluded), header names",
            "tables": result, "metadata_fields": [{"path": p, "type": kind(v)} for p, v in sorted(metadata.items())]}


def inspect(state, did):
    doc = state["documents"][did]
    try:
        root = parse(retained(state, did), doc["format"])
        tables, metadata = layout(root)
        return profile(tables, metadata, doc["format"]), root, tables, metadata
    except AnalysisLimit:
        status = "analysis_limit"
    except (ValueError, TypeError, UnicodeError, RecursionError, InvalidOperation, OverflowError, csv.Error):
        status = "invalid_or_unretained"
    return {"status": status, "format": doc["format"]}, None, {}, {}


def doi_reference(value):
    if not isinstance(value, str) or not re.fullmatch(r"10\.\d{4,9}/[A-Za-z0-9._~/-]+", value):
        return None
    url = "https://api.datacite.org/dois/" + value.lower()
    return url if endpoint_for(url) else None


def version_links(state, did):
    """Recognize explicit version metadata only, never guess a version URL."""
    doc = state["documents"][did]
    if doc["format"] != "json":
        return {"status": "not_json", "links": []}
    try:
        root = parse(retained(state, did), "json")
    except AnalysisLimit:
        return {"status": "analysis_limit", "links": []}
    except (ValueError, TypeError, UnicodeError, RecursionError, InvalidOperation, OverflowError):
        return {"status": "invalid_or_unretained", "links": []}
    reference = state["sources"][doc["source_id"]]["reference"]
    links = []
    seen = set()

    def add(target, relation, locator, resolver):
        if not isinstance(target, str) or target == reference:
            return
        if endpoint_for(target) is None:
            return
        key = (target, relation, locator)
        if key in seen:
            return
        seen.add(key)
        if len(links) < MAX_LINKS:
            links.append({"id": "version-link:" + sha(stable([did, *key]).encode("ascii")),
                          "target": target, "relation": relation, "locator": locator,
                          "resolver": resolver})

    if isinstance(root, dict):
        # Plain JSON manifest conventions; explicit root/metadata fields only.
        containers = [("", root)]
        for name in ("metadata", "meta", "links"):
            if isinstance(root.get(name), dict):
                containers.append((pointer("", name), root[name]))
        roles = {"previousVersion": "earlier", "previous_version": "earlier",
                 "nextVersion": "later", "next_version": "later",
                 "isNewVersionOf": "earlier", "isPreviousVersionOf": "later",
                 "dcterms:replaces": "earlier", "dcterms:isReplacedBy": "later"}
        for path, obj in containers:
            for key, relation in roles.items():
                value = obj.get(key)
                items = value if isinstance(value, list) else [value]
                for i, item in enumerate(items):
                    locator = pointer(path, key)
                    if isinstance(value, list):
                        locator = pointer(locator, i)
                    if isinstance(item, dict):
                        for field in ("@id", "url"):
                            if field in item:
                                add(item[field], relation, pointer(locator, field), "literal")
                    else:
                        add(item, relation, locator, "literal")
        # DataCite's documented ordered DOI relations, only in its API record.
        data = root.get("data")
        if isinstance(data, dict) and doi_reference(data.get("id")) == reference:
            attr = data.get("attributes")
            rows = attr.get("relatedIdentifiers") if isinstance(attr, dict) else None
            if isinstance(rows, list):
                for i, row in enumerate(rows):
                    if not isinstance(row, dict):
                        continue
                    relation = {"IsNewVersionOf": "earlier", "IsPreviousVersionOf": "later"}.get(
                        row.get("relationType")) if isinstance(row.get("relationType"), str) else None
                    if relation and row.get("relatedIdentifierType") == "DOI":
                        add(doi_reference(row.get("relatedIdentifier")), relation,
                            f"/data/attributes/relatedIdentifiers/{i}/relatedIdentifier", "datacite-doi")
    return {"status": "limited" if len(seen) > MAX_LINKS else "inspected", "links": links}


def urn_value(value):
    """Deliberately narrow search-safe URN subset; no resolution or normalization."""
    if (isinstance(value, str) and len(value) <= 200
            and re.fullmatch(r"urn:[A-Za-z0-9][A-Za-z0-9-]{0,31}:[A-Za-z0-9][A-Za-z0-9._~:-]*", value)):
        return value
    return None


def datacite_attributes(state, did):
    """Only captured DataCite API records with matching declared DOI."""
    doc = state["documents"][did]
    if doc["format"] != "json":
        return None
    ref = state["sources"][doc["source_id"]]["reference"]
    try:
        root = parse(retained(state, did), "json")
        data = root.get("data") if isinstance(root, dict) else None
        if not isinstance(data, dict) or doi_reference(data.get("id")) != ref:
            return None
        attrs = data.get("attributes")
        return attrs if isinstance(attrs, dict) else None
    except (ValueError, TypeError, UnicodeError, RecursionError, InvalidOperation, OverflowError):
        return None


def version_scan(state, did):
    """New scan extension. The original scan remains available for legacy replay."""
    scan = version_links(state, did)
    attrs = datacite_attributes(state, did)
    rows = attrs.get("relatedIdentifiers") if attrs else None
    if not isinstance(rows, list):
        return scan
    identifiers = []
    count = 0
    for i, row in enumerate(rows):
        if not isinstance(row, dict) or row.get("relatedIdentifierType") != "URN":
            continue
        role = row.get("relationType")
        relation = {"IsNewVersionOf": "earlier", "IsPreviousVersionOf": "later"}.get(role) if isinstance(role, str) else None
        target = urn_value(row.get("relatedIdentifier"))
        if not relation or target is None:
            continue
        count += 1
        if len(identifiers) >= MAX_LINKS:
            continue
        locator = f"/data/attributes/relatedIdentifiers/{i}/relatedIdentifier"
        identifiers.append({"id": "version-identifier:" + sha(stable([did, target, relation, locator]).encode("ascii")),
                            "target": target, "relation": relation, "locator": locator,
                            "resolver": "datacite-urn"})
    if identifiers:
        scan["identifiers"] = identifiers
        if count > len(identifiers):
            scan["status"] = "limited"
    return scan


def own_urns(state, did):
    """A relatedIdentifier is NOT an identifier of the record itself."""
    attrs = datacite_attributes(state, did)
    result = set()
    if not attrs:
        return result
    for name, value_key, type_key in (("identifiers", "identifier", "identifierType"),
                                        ("alternateIdentifiers", "alternateIdentifier", "alternateIdentifierType")):
        rows = attrs.get(name)
        if not isinstance(rows, list):
            continue
        for row in rows:
            if isinstance(row, dict) and row.get(type_key) == "URN":
                value = urn_value(row.get(value_key))
                if value is not None:
                    result.add(value)
    return result


def compare(old, new):
    """Structural differences under declared version order, not semantic proof."""
    old_tables, old_meta = old
    new_tables, new_meta = new
    changes = []
    count = 0

    def change(field, a, b, old_path, new_path):
        nonlocal count
        ap, bp = field in a, field in b
        if ap and bp and signature(a[field]) == signature(b[field]):
            return
        count += 1
        if len(changes) < DISPLAY_CHANGES:
            changes.append({"field": field, "before_locator": old_path + field if ap else None,
                            "after_locator": new_path + field if bp else None,
                            "before": preview(a[field]) if ap else {"state": "missing"},
                            "after": preview(b[field]) if bp else {"state": "missing"}})

    for f in sorted(old_meta.keys() | new_meta.keys()):
        change(f, old_meta, new_meta, "", "")
    alignments = []
    for path in sorted(old_tables.keys() | new_tables.keys()):
        a, b = old_tables.get(path), new_tables.get(path)
        if a is None or b is None:
            alignments.append({"path": path, "status": "table_only_in_one_snapshot",
                               "before_rows": None if a is None else len(a["rows"]),
                               "after_rows": None if b is None else len(b["rows"])})
            continue
        mappings = {}
        for field in sorted(a["keys"].keys() & b["keys"].keys()):
            ai, bi = a["keys"][field], b["keys"][field]
            common = ai.keys() & bi.keys()
            # A single coincidental value is not a defensible record mapping.
            if len(common) < 2 or len(common) * 2 < min(len(ai), len(bi)):
                continue
            pairs = tuple(sorted((ai[k], bi[k]) for k in common))
            mappings.setdefault(pairs, []).append(field)
        if len(mappings) != 1:
            alignments.append({"path": path, "status": "ambiguous_alignment" if mappings else "no_stable_key",
                               "candidate_key_groups": sorted(mappings.values()),
                               "before_rows": len(a["rows"]), "after_rows": len(b["rows"])})
            continue
        pairs, keys = next(iter(mappings.items()))
        only_a = sorted(set(range(len(a["rows"]))) - {i for i, _ in pairs})
        only_b = sorted(set(range(len(b["rows"]))) - {j for _, j in pairs})
        alignments.append({"path": path, "status": "candidate_alignment", "keys": keys,
                           "matched": len(pairs), "before_rows": len(a["rows"]), "after_rows": len(b["rows"]),
                           "before_only_count": len(only_a), "after_only_count": len(only_b),
                           "before_only": [pointer(path, i) for i in only_a[:DISPLAY_ROWS]],
                           "after_only": [pointer(path, j) for j in only_b[:DISPLAY_ROWS]]})
        for i, j in pairs:
            ar, br = a["rows"][i], b["rows"][j]
            for f in sorted(ar.keys() | br.keys()):
                change(f, ar, br, pointer(path, i), pointer(path, j))
    return {"status": "candidate_structural_comparison", "changes_count": count,
            "changes_truncated": count > len(changes), "changes": changes, "alignments": alignments,
            "limitations": "Declared source relation and candidate record alignment only. No verified identity, chronology, semantics, causation or record deletion."}


def report(state):
    profiles, parsed = {}, {}
    for did, doc in state["documents"].items():
        if doc["format"] not in {"json", "csv"}:
            continue
        if state["attempts"][doc["attempt_id"]]["status"] not in {"observed", "partial"}:
            continue
        summary, _, tables, metadata = inspect(state, did)
        profiles[did] = {**summary, "raw_sha256": doc["raw_sha256"], "raw_size": doc["raw_size"]}
        if summary["status"] == "inspected":
            parsed[did] = (tables, metadata)
    references = {state["sources"][state["documents"][did]["source_id"]]["reference"]: did for did in profiles}
    pairs, unresolved = {}, []
    for link in state.get("version_links", {}).values():
        did, target = link["document_id"], references.get(link["target"])
        if did not in parsed or target not in parsed:
            unresolved.append({**link, "reason": "Version payload unavailable or not fully inspectable"})
            continue
        old, new = (target, did) if link["relation"] == "earlier" else (did, target)
        if state["documents"][old]["format"] != state["documents"][new]["format"]:
            unresolved.append({**link, "reason": "Different structured formats; no implicit equivalence"})
            continue
        pairs.setdefault((old, new), []).append(link["id"])
    # Non-URL identifiers are never admitted for direct fetching. They are
    # matched only to already captured, inspected records with an explicit
    # own-identifier declaration, and only when that match is unambiguous.
    urn_scans = [({**link, "document_id": did, "round_id": scan["round_id"]})
                 for did, scan in state.get("version_link_scans", {}).items()
                 for link in scan.get("identifiers", [])]
    if urn_scans:
        wanted = {link["target"] for link in urn_scans}
        index = {}
        for did in parsed:
            for urn in own_urns(state, did) & wanted:
                index.setdefault(urn, []).append(did)
        for link in urn_scans:
            did = link["document_id"]
            matches = index.get(link["target"], [])
            if did not in parsed or len(matches) != 1 or matches[0] == did:
                reason = ("Ambiguous or self-referential URN identity" if len(matches) > 1 or did in matches
                          else "Declared URN has no captured matching DOI metadata record")
                unresolved.append({**link, "reason": reason})
                continue
            target = matches[0]
            old, new = (target, did) if link["relation"] == "earlier" else (did, target)
            pairs.setdefault((old, new), []).append(link["id"])
    comparisons = []
    for (old, new), ids in sorted(pairs.items()):
        if (new, old) in pairs:
            unresolved.append({"before_document": old, "after_document": new, "link_ids": ids,
                               "reason": "Contradictory declared version directions"})
            continue
        comparisons.append({"before_document": old, "after_document": new, "link_ids": sorted(ids),
                            "scope": "metadata_only" if all(state["sources"][state["documents"][x]["source_id"]]["reference"].startswith(
                                "https://api.datacite.org/dois/") for x in (old, new)) else "captured_payload",
                            **compare(parsed[old], parsed[new])})
    return {"contract": "structured-v1", "profiles": profiles, "comparisons": comparisons,
            "unresolved_links": unresolved, "link_scans": state.get("version_link_scans", {})}
