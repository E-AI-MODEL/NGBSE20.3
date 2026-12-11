"""Discovery adapters, separate from the research engine.

DataCite executes a keyless public metadata query. Connected search responses
can be imported explicitly; those functions do not invoke external tools.
"""
import json
import re
from urllib.parse import quote

from .collectors import unique_object
from .discovery import SearchResult
from .public_transport import Download, MAX_BYTES, download_datacite


def datacite(query, limit, *, transport=download_datacite):
    reply = transport(query, limit)
    if not isinstance(reply, Download):
        return SearchResult("error", [])
    if reply.status != "observed":
        return SearchResult(reply.status, [])
    try:
        if not isinstance(reply.body, bytes) or len(reply.body) > MAX_BYTES:
            raise ValueError("Invalid body")
        doc = json.loads(reply.body.decode("utf-8"), object_pairs_hook=unique_object)
        rows = doc["data"]
        if not isinstance(rows, list) or len(rows) > limit:
            raise ValueError("Invalid page")
        hits = []
        for row in rows:
            try:
                doi = row["id"]
                title = row["attributes"]["titles"][0]["title"]
                if not isinstance(doi, str) or not re.fullmatch(r"10\.\d{4,9}/\S+", doi):
                    raise ValueError("Invalid DOI")
                hits.append({"url": "https://doi.org/" + quote(doi, safe="/._-()"), "title": title})
            except (KeyError, IndexError, TypeError, ValueError):
                hits.append(None)
        return SearchResult("observed", hits)
    except (ValueError, KeyError, TypeError, UnicodeError, RecursionError):
        return SearchResult("error", [])


def firecrawl_receipt(payload):
    """Only ordinary web result metadata; no provider matches or scraped content."""
    if not isinstance(payload, dict) or payload.get("success") is not True:
        return SearchResult("error", [])
    data = payload.get("data")
    if not isinstance(data, dict) or not isinstance(data.get("web"), list):
        return SearchResult("error", [])
    return SearchResult("partial" if payload.get("warning") else "observed",
                        [{"url": row.get("url"), "title": row.get("title")}
                         if isinstance(row, dict) else None for row in data["web"]])


def exa_receipt(payload):
    """Parse the connected Exa tool's text response, not links inside highlights.

    Unknown response shapes fail explicitly rather than being interpreted as no hits.
    """
    if not isinstance(payload, dict) or not isinstance(payload.get("text"), str):
        return SearchResult("error", [])
    blocks = payload["text"].strip().split("\n---\n")
    hits = []
    for block in blocks:
        match = re.match(r"\s*Title: ([^\r\n]+)\r?\nURL: ([^\r\n]+)", block)
        if not match:
            return SearchResult("error", [])
        hits.append({"title": match.group(1).strip(), "url": match.group(2).strip()})
    return SearchResult("observed", hits)
