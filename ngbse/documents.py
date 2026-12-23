"""Bounded document intake, exact passages and local lexical retrieval.

Raw bytes are not retained by default. The stored text is an extraction,
not the original HTML/PDF layout. No document text can issue a tool call.
"""
from __future__ import annotations

import hashlib
import uuid
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

from .document_contract import (FORMATS, EXTRACTORS, DOC_FAILURES, MAX_RAW_BYTES, MAX_TEXT_BYTES,
                                valid_text, passage_id, ranked_ranges, sha)
from .ledger import canonical, utc_time
from .public_transport import Endpoint, Download, OPEN_DOCUMENT_TYPES, download_document, download_open_document
from .open_contract import endpoint_for, admitted_id, sightings, linked_sightings
from . import structured
from .seeds import require_active


class StaticText(HTMLParser):
    SKIP = {"head", "script", "style", "template", "noscript", "svg", "iframe", "object"}
    BLOCK = {"p", "div", "section", "article", "main", "li", "tr", "br",
             "h1", "h2", "h3", "h4", "h5", "h6", "pre", "blockquote", "td", "th"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.hidden = []
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.hidden.append(tag)
        elif not self.hidden and tag in self.BLOCK:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if self.hidden:
            if tag == self.hidden[-1]:
                self.hidden.pop()
        elif tag in self.BLOCK:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def extract(raw, format):
    if not isinstance(raw, bytes) or not 1 <= len(raw) <= MAX_RAW_BYTES or format not in EXTRACTORS:
        raise ValueError("Invalid document bytes or format")
    text = raw.decode("utf-8-sig")
    extractor = EXTRACTORS[format]
    if format == "html":
        parser = StaticText()
        parser.feed(text)
        parser.close()
        text = "".join(parser.parts)
    encoded = text.encode("utf-8")
    truncated = len(encoded) > MAX_TEXT_BYTES
    if truncated:
        text = encoded[:MAX_TEXT_BYTES].decode("utf-8", errors="ignore")
    if not valid_text(text):
        raise ValueError("No usable text or unsupported control characters")
    return text, extractor, truncated


def reserve(ledger, source_id, format, mode, basis, allowed_sources):
    snap = ledger.read()
    require_active(snap)
    if source_id not in allowed_sources:
        raise ValueError("Source not explicitly allowed")
    aid = "document-attempt:" + uuid.uuid4().hex
    ledger.append(aid, "document_attempt_started",
                  {"source_id": source_id, "format": format, "mode": mode, "basis": list(basis)},
                  expected_head=snap["head"])
    return aid


def finish(ledger, aid, result, *, version_at=None):
    """Complete an attempt with extracted text or an explicit failure."""
    snap = ledger.read()
    s = require_active(snap)
    attempt = s["attempts"][aid]
    if attempt["status"] != "pending" or "document_format" not in attempt:
        raise ValueError("No pending document attempt")
    did = aid + ":document"
    entries = []
    status, reason = "error", "invalid_result"
    if isinstance(result, Download):
        if result.status == "observed":
            try:
                auto = attempt["document_format"] == "auto"
                format = OPEN_DOCUMENT_TYPES.get(result.media_type) if auto else attempt["document_format"]
                text, extractor, truncated = extract(result.body, format)
                payload = {"attempt_id": aid, "raw_sha256": sha(result.body),
                           "raw_size": len(result.body), "text": text,
                           "text_sha256": sha(text.encode("utf-8")),
                           "captured_at": datetime.now(timezone.utc).isoformat(),
                           "version_at": utc_time(version_at) if version_at is not None else None,
                           "extractor": extractor, "truncated": truncated}
                if auto:
                    payload["media_type"] = result.media_type
                entries.append((did, "document_recorded", payload))
                if (auto and format in {"json", "csv"}
                        and (s.get("orchestration") or {}).get("structured_research")):
                    entries.extend((did + ":raw:" + str(i), "structured_raw_chunk",
                                    {"document_id": did, "index": i, "data": chunk})
                                   for i, chunk in enumerate(structured.raw_chunks(result.body)))
                status = "partial" if truncated or extractor != "utf8" else "observed"
                reason = "text_truncated" if truncated else ("limited_extraction" if status == "partial" else "text_captured")
            except (ValueError, TypeError, UnicodeError, RecursionError, OverflowError):
                reason = "text_extraction_failed"
        elif result.status in DOC_FAILURES:
            status = result.status
            reason = "retrieval_" + ("redirected" if status == "blocked" and result.detail == "redirected" else status)
    entries.append((aid + ":finish", "document_attempt_finished",
                    {"attempt_id": aid, "status": status, "reason": reason}))
    ledger.append_many(entries, expected_head=snap["head"])
    return {"attempt_id": aid, "document_id": did if entries[0][1] == "document_recorded" else None,
            "status": status, "reason": reason}


def retrieve_local(ledger, source_id, path, *, format, basis, allowed_sources=(), version_at=None):
    aid = reserve(ledger, source_id, format, "local", basis, allowed_sources)
    try:
        path = Path(path).resolve()
        if not path.is_file():
            result = Download("unreachable")
        else:
            with path.open("rb") as stream:
                raw = stream.read(MAX_RAW_BYTES + 1)
            result = Download("observed", raw)
    except OSError:
        result = Download("unreachable")
    return finish(ledger, aid, result, version_at=version_at)


def retrieve_public(ledger, source_id, endpoint, *, format, basis, allowed_sources=(),
                    version_at=None, transport=download_document):
    snap = ledger.read()
    source = require_active(snap)["sources"].get(source_id)
    if (source is None or not isinstance(endpoint, Endpoint)
            or source["reference"] != endpoint.reference or format not in {"text", "html"}):
        raise ValueError("Use the exact reviewed endpoint and supported document format")
    aid = reserve(ledger, source_id, format, "public", basis, allowed_sources)
    try:
        result = transport(endpoint, format)
    except Exception:
        result = Download("error")
    return finish(ledger, aid, result, version_at=version_at)


def retrieve_discovered(ledger, candidate_id, search_id, round_id, *, transport=download_open_document, link_id=None):
    """Atomically register, link, admit and reserve a current discovery."""
    snap = ledger.read()
    s = require_active(snap)
    candidate = s["source_candidates"].get(candidate_id, {})
    endpoint = endpoint_for(candidate.get("url"))
    if endpoint is None or ((candidate_id, link_id) not in linked_sightings(s, round_id)
                            if link_id is not None else (candidate_id, search_id) not in sightings(s, round_id)):
        raise ValueError("No current retrievable discovery")
    sid = admitted_id(candidate_id)
    rid = "review:open:" + uuid.uuid4().hex
    aid = "document-attempt:" + uuid.uuid4().hex
    basis = s["orchestration_rounds"][round_id]["basis"]
    ledger.append_many([
        (rid, "source_candidate_reviewed",
         {"candidate_id": candidate_id, "status": "shortlisted",
          "reason": ("Explicit version metadata in a captured source; relationship not verified" if link_id
                     else "Current public discovery selected by provider rank; relevance and identity unverified")}),
        (sid, "source_registered",
         {"publisher": endpoint.host, "reference": endpoint.reference, "origin": None, "kind": "unverified"}),
        ("link:" + candidate_id, "discovery_source_linked",
         {"candidate_id": candidate_id, "source_id": sid, "review_id": rid}),
        ("admission:" + candidate_id, "orchestration_source_admitted",
         {"candidate_id": candidate_id, "source_id": sid, "round_id": round_id,
          **({"link_id": link_id} if link_id is not None else {"search_id": search_id})}),
        (aid, "document_attempt_started",
         {"source_id": sid, "format": "auto", "mode": "public", "basis": basis}),
    ], expected_head=snap["head"])
    try:
        result = transport(endpoint)
    except Exception:
        result = Download("error")
    receipt = finish(ledger, aid, result)
    fresh = ledger.read()
    did = receipt["document_id"]
    if (did is not None and fresh["state"]["documents"][did]["format"] == "json"
            and fresh["state"]["orchestration"].get("structured_research")):
        scan = structured.version_scan(fresh["state"], did)
        ledger.append(did + ":version-links", "document_version_links_recorded",
                      {"document_id": did, "round_id": round_id, **scan}, expected_head=fresh["head"])
    return receipt


def import_pdf_text(ledger, source_id, extracted_bytes, *, basis, allowed_sources=(), version_at=None):
    """Import caller-provided UTF-8 PDF extraction, not original PDF bytes."""
    aid = reserve(ledger, source_id, "pdf_text", "imported", basis, allowed_sources)
    return finish(ledger, aid, Download("observed", extracted_bytes), version_at=version_at)


def abandon(ledger, aid, *, worker_stopped=False):
    if worker_stopped is not True:
        raise ValueError("Confirm the original worker has stopped")
    return finish(ledger, aid, Download("error"))


def find_passages(ledger, document_id, query, *, limit=5, persist=False):
    snap = ledger.read()
    s = snap["state"]
    doc = s["documents"][document_id]
    if s["attempts"][doc["attempt_id"]]["status"] not in {"observed", "partial"}:
        raise ValueError("Document not completed")
    hits = [{"id": passage_id(document_id, start, end), "document_id": document_id,
             "start": start, "end": end, "quote": doc["text"][start:end]}
            for start, end in ranked_ranges(doc["text"], query, limit)]
    if persist:
        require_active(snap)
        entries = [(hit["id"], "passage_recorded", {k: v for k, v in hit.items() if k != "id"})
                   for hit in hits]
        body = {"document_id": document_id, "query": query, "limit": limit,
                "passage_ids": [hit["id"] for hit in hits]}
        entries.append(("passage-search:" + sha(canonical(body).encode("utf-8")), "passage_search_recorded", body))
        ledger.append_many(entries, expected_head=snap["head"])
    return {"document_id": document_id, "query": query, "hits": hits,
            "truncated": doc["truncated"], "extractor": doc["extractor"],
            "scope": "Lexical matches in captured text only; no semantic or absence conclusion."}
