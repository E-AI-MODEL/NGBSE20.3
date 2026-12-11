"""Deterministic document and passage contracts; no model or network."""
import hashlib
import json
import re

MAX_TEXT_BYTES = 100_000
MAX_RAW_BYTES = 6 * 1024 * 1024
FORMATS = {"text", "html", "pdf_text"}
EXTRACTORS = {"text": "utf8", "html": "html-static", "pdf_text": "provided-extract",
              "json": "json-text", "csv": "csv-text"}
RELATIONS = {"supports", "contradicts", "insufficient", "context"}
DOC_FAILURES = {"blocked", "unreachable", "rate_limited", "error", "rejected_scope", "not_configured"}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def valid_digest(value):
    return isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value) is not None


def valid_text(value):
    return (isinstance(value, str) and bool(value.strip())
            and len(value.encode("utf-8")) <= MAX_TEXT_BYTES
            and not any(ord(ch) < 32 and ch not in "\t\r\n\f" for ch in value))


def passage_id(doc_id, start, end):
    return "passage:" + sha(json.dumps([doc_id, start, end], ensure_ascii=False,
                                      separators=(",", ":")).encode("utf-8"))


def terms(query):
    if not isinstance(query, str) or not 1 <= len(query) <= 500:
        raise ValueError("Invalid passage query")
    words = set(re.findall(r"\w+", query.casefold()))
    if not 1 <= len(words) <= 32:
        raise ValueError("Use one to 32 distinct search terms")
    return words


def ranked_ranges(text, query, limit):
    """Fixed overlapping character windows, exact word overlap, not semantics."""
    wanted = terms(query)
    if type(limit) is not int or not 1 <= limit <= 20:
        raise ValueError("Invalid passage limit")
    ranked = []
    for start in range(0, len(text), 600):
        end = min(start + 800, len(text))
        segment = text[start:end]
        words = re.findall(r"\w+", segment.casefold())
        coverage = len(wanted.intersection(words))
        if coverage:
            ranked.append((-coverage, -sum(w in wanted for w in words), start, end))
        if end == len(text):
            break
    return [(start, end) for _, _, start, end in sorted(ranked)[:limit]]
