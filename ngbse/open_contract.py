"""Replayable discovery-to-retrieval authorization for public research."""
from urllib.parse import urlsplit

from .discovery_contract import safe_url, source_candidate_id
from .public_transport import Endpoint


def endpoint_for(url):
    """Canonical HTTPS paths only. Actual DNS/TLS checks remain mandatory."""
    if not safe_url(url):
        return None
    try:
        parts = urlsplit(url)
        endpoint = Endpoint(parts.hostname, parts.path)
    except ValueError:
        return None
    if endpoint.reference != url or "//" in endpoint.path:
        return None
    return endpoint


def admitted_id(candidate_id):
    return "discovered:" + candidate_id.removeprefix("source-candidate:")


def sightings(state, round_id):
    """Current-round completed searches, interleaved by provider rank."""
    round_ = state["orchestration_rounds"].get(round_id)
    if round_ is None or state["orchestration"] is None:
        return []
    ranked = []
    for order, (sid, search) in enumerate(state["discovery_searches"].items()):
        if (search["mode"] != "executed"
                or search["status"] not in {"observed", "partial"}
                or search["provider"] not in state["orchestration"]["providers"]
                or search["query"] != round_["query"]
                or search["basis"] != round_["basis"]):
            continue
        for hit in search["hits"]:
            ranked.append((hit["index"], order, source_candidate_id(hit["url"]), sid))
    selected = {}
    for _, _, cid, sid in sorted(ranked):
        selected.setdefault(cid, sid)
    return list(selected.items())


def available(state, round_id):
    existing = {s["reference"] for s in state["sources"].values()}
    return any(state["source_candidates"][cid]["url"] not in existing
               and endpoint_for(state["source_candidates"][cid]["url"]) is not None
               for cid, _ in sightings(state, round_id))


def agenda(state):
    """Read-only projection of the ledger, not a second store."""
    admissions = state["orchestration"].get("admitted_sources", {})
    by_candidate = {a["candidate_id"]: a for a in admissions.values()}
    by_source = {a["source_id"]: a for a in state["attempts"].values() if "document_format" in a}
    rows = []
    for cid, candidate in state["source_candidates"].items():
        admission = by_candidate.get(cid)
        attempt = by_source.get(admission["source_id"]) if admission else None
        reviews = state["source_reviews"].get(cid, [])
        rows.append({"candidate_id": cid, "url": candidate["url"], "admission": admission,
                     "status": attempt["status"] if attempt else
                     ("admitted" if admission else (reviews[-1]["status"] if reviews else "discovered")),
                     "reason": attempt.get("reason") if attempt else (reviews[-1]["reason"] if reviews else None)})
    return rows


def linked_sightings(state, round_id):
    """Only links derived from a completed, currently admitted source."""
    o = state.get("orchestration") or {}
    round_ = state["orchestration_rounds"].get(round_id)
    if not o.get("structured_research") or round_ is None or round_["status"] != "running":
        return []
    rows = []
    for lid, link in state.get("version_links", {}).items():
        doc = state["documents"].get(link["document_id"])
        admission = o.get("admitted_sources", {}).get(doc["source_id"]) if doc else None
        if (link["round_id"] != round_id or admission is None or admission["round_id"] != round_id
                or state["attempts"][doc["attempt_id"]]["status"] not in {"observed", "partial"}):
            continue
        rows.append((0 if link["relation"] == "earlier" else 1, lid, source_candidate_id(link["target"])))
    return [(cid, lid) for _, lid, cid in sorted(rows)]
