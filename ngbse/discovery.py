"""Source discovery is separate from evidence and execution authority."""
from __future__ import annotations

import uuid
from dataclasses import dataclass

from .discovery_contract import PROVIDER_STATUSES, safe_url, text_ok
from .ledger import Ledger
from .seeds import require_active


@dataclass(frozen=True)
class SearchResult:
    status: str
    hits: list


def configure(ledger, *, providers, max_searches):
    snap = ledger.read()
    require_active(snap)
    ledger.append("discovery-scope", "discovery_configured",
                  {"providers": sorted(providers), "max_searches": max_searches}, expected_head=snap["head"])


def reserve(ledger, *, provider, query, basis, limit=5, mode="executed"):
    snap = ledger.read()
    require_active(snap)
    sid = "search:" + uuid.uuid4().hex
    ledger.append(sid, "discovery_search_started",
                  {"provider": provider, "query": query.strip(), "basis": list(basis),
                   "limit": limit, "mode": mode}, expected_head=snap["head"])
    return sid


def complete(ledger, search_id, result):
    snap = ledger.read()
    s = require_active(snap)
    search = s["discovery_searches"][search_id]
    hits, rejected, seen = [], [], set()
    if (not isinstance(result, SearchResult) or not isinstance(result.status, str) or result.status not in PROVIDER_STATUSES
            or not isinstance(result.hits, list) or len(result.hits) > search["limit"]
            or (result.status not in {"observed", "partial"} and result.hits)):
        result = SearchResult("error", [])
    for i, item in enumerate(result.hits):
        reason = None
        if not isinstance(item, dict) or set(item) != {"url", "title"}:
            reason = "invalid_shape"
        elif not safe_url(item["url"]):
            reason = "invalid_url"
        elif not text_ok(item["title"], 500):
            reason = "invalid_title"
        elif item["url"] in seen:
            reason = "duplicate"
        if reason is not None:
            rejected.append({"index": i, "reason": reason})
        else:
            seen.add(item["url"])
            hits.append({"index": i, **item})
    status = result.status
    if status in {"observed", "partial"}:
        # Distinguish invalid or duplicate rows from a genuinely empty result.
        status = "partial" if rejected or status == "partial" else ("observed" if hits else "no_result")
    body = {"search_id": search_id, "status": status, "received": len(result.hits),
            "hits": hits, "rejected": rejected}
    ledger.append(search_id + ":finish", "discovery_search_finished", body, expected_head=snap["head"])
    return body


def search(ledger, adapter, *, provider, query, basis, limit=5):
    """Trusted adapter callback. No automatic retries or provider fallback."""
    if not callable(adapter):
        raise ValueError("Adapter required")
    sid = reserve(ledger, provider=provider, query=query, basis=basis, limit=limit)
    try:
        result = adapter(query.strip(), limit)
    except Exception:
        result = SearchResult("error", [])
    return complete(ledger, sid, result)


def import_search(ledger, result, *, provider, query, basis, limit=5):
    """Record externally obtained results; budget is accounting, not retroactive enforcement."""
    sid = reserve(ledger, provider=provider, query=query, basis=basis, limit=limit, mode="imported")
    return complete(ledger, sid, result)


def abandon(ledger, search_id, *, worker_stopped=False):
    if worker_stopped is not True:
        raise ValueError("Confirm the original worker has stopped")
    return complete(ledger, search_id, SearchResult("interrupted", []))


def review(ledger, candidate_id, *, status, reason):
    snap = ledger.read()
    require_active(snap)
    rid = "review:" + uuid.uuid4().hex
    ledger.append(rid, "source_candidate_reviewed",
                  {"candidate_id": candidate_id, "status": status, "reason": reason},
                  expected_head=snap["head"])
    return rid


def register_reviewed(ledger, candidate_id, *, source_id, publisher, origin=None):
    """Explicit local registration; neither evidence nor a collector binding."""
    snap = ledger.read()
    s = require_active(snap)
    candidate = s["source_candidates"][candidate_id]
    reviews = s["source_reviews"].get(candidate_id, [])
    if not reviews or reviews[-1]["status"] != "shortlisted":
        raise ValueError("Review and shortlist source first")
    ledger.append_many([
        (source_id, "source_registered", {"publisher": publisher, "reference": candidate["url"],
                                          "origin": origin, "kind": "unverified"}),
        ("link:" + candidate_id, "discovery_source_linked",
         {"candidate_id": candidate_id, "source_id": source_id, "review_id": reviews[-1]["id"]}),
    ], expected_head=snap["head"])
    return source_id


def coverage(state):
    """Report observable search coverage, not an absence or independence claim.

    This is derived from the replayed scope and attempts. No new ledger events,
    formal gap categories, or inferred findings are introduced.
    """
    scope = state["discovery_scope"]
    if scope is None:
        return None
    providers = []
    incomplete = []
    for provider in scope["providers"]:
        searches = [(sid, row) for sid, row in state["discovery_searches"].items()
                    if row["provider"] == provider]
        statuses = {}
        for sid, row in searches:
            status = row["status"]
            statuses[status] = statuses.get(status, 0) + 1
            if status not in {"observed", "no_result"}:
                incomplete.append({"search_id": sid, "provider": provider, "status": status})
        providers.append({"provider": provider, "attempts": len(searches),
                          "statuses": statuses,
                          "not_attempted": not searches})
    return {"providers": providers, "incomplete_searches": incomplete,
            "unsearched_providers": [p["provider"] for p in providers if p["not_attempted"]],
            "coverage_exhaustive": False,
            "scope": "Configured indexes and recorded searches only; empty results are not evidence of absence."}
