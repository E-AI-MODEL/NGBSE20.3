"""Replayable public gap-to-search policy. Captures are not resolved gaps."""
from __future__ import annotations

import hashlib
import json
import re
from urllib.parse import urlsplit

from . import absence, structured
from .discovery_contract import text_ok

RULES = {"structured_difference": 0, "structured_alignment": 1,
         "structured_version_unresolved": 2}
DATACITE = "https://api.datacite.org/dois/"


def candidate_id(payload):
    body = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return "candidate:" + hashlib.sha256(body.encode()).hexdigest()


def doi_at(reference):
    if not isinstance(reference, str) or not reference.startswith(DATACITE):
        return None
    doi = reference[len(DATACITE):]
    return doi if len(doi) <= 200 and structured.doi_reference(doi) == reference else None


def parents(state, did):
    doc = state["documents"][did]
    ref = state["sources"][doc["source_id"]]["reference"]
    doi = doi_at(ref)
    if doi is None or doc["format"] != "json":
        return set()
    try:
        data = structured.parse(structured.retained(state, did), "json")["data"]
        if not isinstance(data, dict) or data.get("id", "").lower() != doi:
            return set()
        rows = data["attributes"]["relatedIdentifiers"]
        if not isinstance(rows, list):
            return set()
        found = set()
        for row in rows:
            if (isinstance(row, dict) and row.get("relationType") == "IsVersionOf"
                    and row.get("relatedIdentifierType") == "DOI"):
                ref = structured.doi_reference(row.get("relatedIdentifier"))
                if ref is not None and doi_at(ref) is not None:
                    found.add(doi_at(ref))
        return found
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError, OverflowError):
        return set()


def datacite_query(state, dids):
    refs = [state["sources"][state["documents"][did]["source_id"]]["reference"] for did in dids]
    dois = [doi_at(ref) for ref in refs]
    if not dois or None in dois or "datacite-metadata" not in state["orchestration"]["providers"]:
        return None
    common = set.intersection(*(parents(state, did) for did in dids))
    targets = sorted(common or set(dois))
    clauses = ['relatedIdentifiers.relatedIdentifier:"' + doi + '"' for doi in targets[:8]]
    query = "(" + " OR ".join(clauses) + ")"
    known = sorted({d.split("/", 1)[1] for src in state["sources"].values()
                    if (d := doi_at(src["reference"])) is not None})
    exclusions = []
    for suffix in known:
        clause = 'suffix:"' + suffix + '"'
        if len(query) + len(" AND NOT (" + " OR ".join([*exclusions, clause]) + ")") > 1900:
            break
        exclusions.append(clause)
    if exclusions:
        query += " AND NOT (" + " OR ".join(exclusions) + ")"
    return query if text_ok(query, 2000) else None


def urn_query(state, gap, dids):
    """Use public explicit URNs as search literals, never as fetch addresses."""
    from .gaps import digest
    if gap["type"] != "structured_version_unresolved" or "datacite-metadata" not in state["orchestration"]["providers"]:
        return None
    for link in structured.report(state)["unresolved_links"]:
        if (link.get("resolver") != "datacite-urn" or link.get("document_id") not in dids
                or gap["topic_key"] != "structured_version_unresolved:" + digest([link["id"]])):
            continue
        urn = structured.urn_value(link["target"])
        if urn is None:
            return None
        query = ('(identifiers.identifier:"' + urn + '" OR alternateIdentifiers.alternateIdentifier:"' + urn
                 + '" OR relatedIdentifiers.relatedIdentifier:"' + urn + '")')
        known = sorted({d for src in state["sources"].values() if (d := doi_at(src["reference"])) is not None})
        excluded = []
        for doi in known:
            clause = 'doi:"' + doi + '"'
            if len(query) + len(" AND NOT (" + " OR ".join([*excluded, clause]) + ")") > 1900:
                break
            excluded.append(clause)
        if excluded:
            query += " AND NOT (" + " OR ".join(excluded) + ")"
        return query if text_ok(query, 2000) else None
    return None


def lexical_query(state, gap, dids):
    # Public question, host labels, simple field identifiers; never raw values,
    # excerpts, full generic source paths or arbitrary provider commands.
    words = list(dict.fromkeys(re.findall(r"[A-Za-z0-9_]{2,40}", state["run"]["question"])))[:12]
    hosts = sorted({urlsplit(state["sources"][state["documents"][did]["source_id"]]["reference"]).hostname
                    for did in dids})
    fields = []
    if gap["type"] == "structured_difference":
        for comparison in structured.report(state)["comparisons"]:
            if set(dids) != {comparison["before_document"], comparison["after_document"]}:
                continue
            changes = sorted(comparison["changes"], key=lambda c: (
                not bool(re.search(r"/\d+/", c.get("before_locator") or c.get("after_locator") or "")),
                c["field"]))
            for change in changes:
                name = change["field"].rsplit("/", 1)[-1]
                if re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{1,39}", name):
                    fields.append(name)
                if len(set(fields)) >= 3:
                    break
    purpose = {"structured_difference": "version change documentation",
               "structured_alignment": "schema record identifier documentation",
               "structured_version_unresolved": "version history documentation"}[gap["type"]]
    return " ".join(dict.fromkeys([*words, *hosts, *fields, *purpose.split()]))[:1000].strip()


def absence_seed(state, gid, gap):
    """A weightless seed: it may word one search from what is absent, and nothing else."""
    from .gaps import detect
    found = absence.find(state, gap["topic_key"]) if absence.on(state) else None
    if (found is None or gap.get("status") not in {"open", "unresolved"}
            or not any(g.id == gid for g in detect({"state": state}))):
        return None
    query = found[1][6]
    if not text_ok(query, 2000) or query == state["run"]["question"]:
        return None
    return {"origin": "rule", "producer": "weightless-" + gap["type"].replace("_", "-") + "-v1", "gap_id": gid,
            "basis": sorted({gid, *gap["basis"]}), "question": gap["question"], "expected": gap["expected"],
            "counter_observation": "The words or records are met after all: the absence was only in what had been read so far.",
            "rationale": gap["rationale"], "source_id": None, "task": "gap_discovery",
            "query": query, "record": None, "field": None}


def derive(state, gid):
    """Reconstruct exact task from a current gap and admitted public captures."""
    from .gaps import detect
    o = state.get("orchestration") or {}
    if not o.get("productive_research"):
        return None
    gap = state["gaps"].get(gid)
    if gap is not None and gap["type"] in absence.RULES:
        return absence_seed(state, gid, gap)
    if (gap is None or gap["type"] not in RULES or gap.get("status") not in {"open", "unresolved"}):
        return None
    found = next((g for g in detect({"state": state}) if g.id == gid), None)
    if found is None or any(gap.get(k) != v for k, v in found.payload().items()):
        return None
    dids = sorted(ref for ref in gap["basis"] if ref in state["documents"])
    if not dids:
        return None
    for did in dids:
        doc = state["documents"][did]
        if (doc["source_id"] not in o["admitted_sources"] or doc["mode"] != "public"
                or doc["format"] not in {"json", "csv"}
                or state["attempts"][doc["attempt_id"]]["status"] not in {"observed", "partial"}):
            return None
    query = urn_query(state, gap, dids)
    if query is not None:
        producer = "productive-datacite-urn-v1"
    else:
        query = datacite_query(state, dids)
        producer = "productive-datacite-v1" if query else "productive-lexical-v1"
    if query is None:
        query = lexical_query(state, gap, dids)
    if not text_ok(query, 2000):
        return None
    return {"origin": "rule", "producer": producer, "gap_id": gid,
            "basis": sorted(set([gid, *gap["basis"]])), "question": gap["question"],
            "expected": gap["expected"],
            "counter_observation": "A captured source that disputes the version relationship, candidate record mapping, or interpretation of the difference.",
            "rationale": gap["rationale"], "source_id": None, "task": "gap_discovery",
            "query": query, "record": None, "field": None}


def providers_for(state, seed):
    if seed is not None and seed.get("producer") == "weightless-index-silent-v1":
        return tuple(sorted({state["discovery_searches"][b]["provider"] for b in seed["basis"] if b in state["discovery_searches"]}))
    if seed is not None and seed.get("task") == "gap_discovery" and seed.get("producer") in {"productive-datacite-v1", "productive-datacite-urn-v1"}:
        return ("datacite-metadata",)
    return tuple(state["orchestration"]["providers"])


def used_topics(state):
    return {state["gaps"][seed["gap_id"]]["topic_key"]
            for row in state["orchestration_rounds"].values()
            if (seed := state["seed_candidates"].get(row["candidate_id"], {})).get("task") == "gap_discovery"}


def eligible(state, cid):
    seed = state["seed_candidates"].get(cid)
    rounds = list(state["orchestration_rounds"].values())
    if (seed is None or seed.get("task") != "gap_discovery"
            or not state["orchestration"].get("productive_research")
            or not rounds or rounds[-1]["status"] != "finished"
            or cid not in rounds[-1]["candidate_ids"]
            or seed["query"] in {row["query"] for row in rounds}
            or state["gaps"][seed["gap_id"]]["topic_key"] in used_topics(state)):
        return False
    if absence.expired(state, state["gaps"][seed["gap_id"]]["topic_key"]) and seed["producer"].startswith("weightless-"):
        return False
    return derive(state, seed["gap_id"]) == seed


def candidate_entries(state):
    rows = []
    used = used_topics(state)
    for gid, gap in state["gaps"].items():
        if gap.get("topic_key") in used:
            continue
        if gap["type"] in absence.RULES:
            place = absence.find(state, gap["topic_key"])
            if place is None or absence.expired(state, gap["topic_key"]):
                continue
            rank = (absence.RULES[gap["type"]], place[0])
        elif gap["type"] in RULES:
            rank = (RULES[gap["type"]], 0)
        else:
            continue
        payload = derive(state, gid)
        if payload is not None:
            rows.append((rank, gap["topic_key"], candidate_id(payload), payload))
    rows.sort(key=lambda row: row[:3])
    return [(cid, "seed_candidate_recorded", payload) for _, _, cid, payload in rows]


def has_untried_query(state):
    """Check if current gaps can use a reserved search/retrieval opportunity."""
    used = {row["query"] for row in state["orchestration_rounds"].values()}
    return any(payload["query"] not in used for _, _, payload in candidate_entries(state))


def report(state):
    output, seen_hashes = [], set()
    for rid, row in state["orchestration_rounds"].items():
        sources = {a["source_id"] for a in state["orchestration"]["admitted_sources"].values()
                   if a["round_id"] == rid}
        captures = []
        for did, doc in state["documents"].items():
            if doc["source_id"] not in sources:
                continue
            novel = doc["raw_sha256"] not in seen_hashes
            seen_hashes.add(doc["raw_sha256"])
            captures.append({"document_id": did, "source_id": doc["source_id"],
                             "reference": state["sources"][doc["source_id"]]["reference"],
                             "raw_sha256": doc["raw_sha256"], "raw_size": doc["raw_size"],
                             "status": state["attempts"][doc["attempt_id"]]["status"],
                             "new_bytes": novel, "passage_ids": sorted(pid for pid, p in state["passages"].items()
                                                   if p["document_id"] == did)})
        seed = state["seed_candidates"].get(row["candidate_id"], {})
        if seed.get("task") != "gap_discovery":
            continue
        searches = [{"id": sid, "provider": s["provider"], "status": s["status"], "hits": len(s["hits"])}
                    for sid, s in state["discovery_searches"].items() if s["basis"] == [row["candidate_id"]]]
        output.append({"round_id": rid, "candidate_id": row["candidate_id"],
                       "gap_id": seed["gap_id"], "gap_type": state["gaps"][seed["gap_id"]]["type"],
                       "query": row["query"], "approval": row["approval"],
                       "searches": searches, "captures": captures,
                       "attempts": [{"id": aid, "source_id": a["source_id"], "status": a["status"]}
                                    for aid, a in state["attempts"].items() if a["source_id"] in sources],
                       "new_capture_count": sum(c["new_bytes"] for c in captures),
                       "outcome": ("pending" if row["status"] == "running" else
                                   "new_capture" if any(c["new_bytes"] for c in captures) else "no_new_capture"),
                       **({"seed_outcome": row["seed_outcome"]} if "seed_outcome" in row else {}),
                       "gap_status": state["gaps"][seed["gap_id"]]["status"],
                       "limitation": "New captured bytes and lexical passages do not establish relevance, independence or gap resolution."})
    return output
