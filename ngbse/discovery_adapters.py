"""Discovery adapters, separate from the research engine.

DataCite executes a keyless public metadata query. Connected search responses
can be imported explicitly; those functions do not invoke external tools.
"""
import json
import re
from urllib.parse import quote

from .collectors import unique_object
from .discovery import SearchResult
from .public_transport import Download, MAX_BYTES, download_datacite, download_wikipedia
from .discovery_contract import safe_url, text_ok
from .structured import doi_reference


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


def datacite_sources(query, limit, *, transport=download_datacite):
    """Use actual metadata landing/content references, not guessed DOI targets."""
    reply = transport(query, limit)
    if not isinstance(reply, Download):
        return SearchResult("error", [])
    if reply.status != "observed":
        return SearchResult(reply.status, [])
    try:
        if not isinstance(reply.body, bytes) or len(reply.body) > MAX_BYTES:
            raise ValueError("Invalid body")
        rows = json.loads(reply.body.decode("utf-8"), object_pairs_hook=unique_object)["data"]
        if not isinstance(rows, list) or len(rows) > limit:
            raise ValueError("Invalid page")
        hits, seen = [], set()
        partial = False
        for row in rows:
            try:
                attr = row["attributes"]
                title = attr["titles"][0]["title"]
                if not text_ok(title, 480):
                    raise ValueError("Invalid title")
                content = attr.get("contentUrl") or []
                if not isinstance(content, list):
                    raise ValueError("Invalid content references")
                urls = [(u, " [content]") for u in content if safe_url(u)]
                if len(urls) != len(content):
                    partial = True
                if safe_url(attr.get("url")):
                    urls.append((attr["url"], " [landing]"))
                if not urls:
                    partial = True
                for url, suffix in urls:
                    if url in seen:
                        continue
                    seen.add(url)
                    if len(hits) >= limit:
                        partial = True
                        break
                    hits.append({"url": url, "title": title + suffix})
            except (KeyError, TypeError, IndexError, ValueError):
                partial = True
        return SearchResult("partial" if partial else ("observed" if hits else "no_result"), hits)
    except (ValueError, KeyError, TypeError, UnicodeError, RecursionError):
        return SearchResult("error", [])


def wikipedia(query, limit, *, transport=download_wikipedia):
    """English Wikipedia's public REST search, not a general web search."""
    reply = transport(query, limit)
    if not isinstance(reply, Download):
        return SearchResult("error", [])
    if reply.status != "observed":
        return SearchResult(reply.status, [])
    try:
        if not isinstance(reply.body, bytes) or len(reply.body) > MAX_BYTES:
            raise ValueError("Invalid body")
        rows = json.loads(reply.body.decode("utf-8"), object_pairs_hook=unique_object)["pages"]
        if not isinstance(rows, list) or len(rows) > limit:
            raise ValueError("Invalid page")
        hits = []
        for row in rows:
            try:
                title, key = row["title"], row["key"]
                if not text_ok(title, 500) or not text_ok(key, 1500):
                    raise ValueError("Invalid title or key")
                hits.append({"url": "https://en.wikipedia.org/wiki/" + quote(key, safe="._~-"),
                             "title": title})
            except (KeyError, TypeError, ValueError):
                hits.append(None)
        return SearchResult("observed" if hits else "no_result", hits)
    except (ValueError, KeyError, TypeError, UnicodeError, RecursionError):
        return SearchResult("error", [])


def datacite_metadata(query, limit, *, transport=download_datacite):
    """Discover actual structured DOI metadata records via the public index."""
    reply = transport(query, limit)
    if not isinstance(reply, Download):
        return SearchResult("error", [])
    if reply.status != "observed":
        return SearchResult(reply.status, [])
    try:
        if not isinstance(reply.body, bytes) or len(reply.body) > MAX_BYTES:
            raise ValueError("Invalid body")
        rows = json.loads(reply.body.decode("utf-8"), object_pairs_hook=unique_object)["data"]
        if not isinstance(rows, list) or len(rows) > limit:
            raise ValueError("Invalid page")
        hits = []
        for row in rows:
            try:
                url = doi_reference(row["id"])
                title = row["attributes"]["titles"][0]["title"]
                if url is None or not text_ok(title, 500):
                    raise ValueError("Invalid record")
                hits.append({"url": url, "title": title})
            except (KeyError, IndexError, TypeError, ValueError):
                hits.append(None)
        return SearchResult("observed" if hits else "no_result", hits)
    except (ValueError, KeyError, TypeError, UnicodeError, RecursionError):
        return SearchResult("error", [])
