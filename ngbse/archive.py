"""Archived copies of public pages, as an explicit second route after a page could not be read.

The archive index is an ordinary discovery search and every copy an ordinary document, in a journal of their
own that names the run it continues. The finished run is never changed. A copy shows what one archive says it
received from one address at one time. It is not the live page, not a version date and not a second,
independent source: it carries the original address as its declared origin.
"""
from __future__ import annotations

import argparse
import json
import re
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit

from . import discovery, documents
from .collectors import unique_object
from .discovery import SearchResult
from .gaps import harvest
from .ledger import Ledger
from .open_contract import endpoint_for
from .public_transport import ArchiveCapture, api_request, download_archive_capture

PROVIDER = "wayback-index"
ROWS = 500               # newest index rows read in one request
VERSIONS = 10            # distinct contents kept from those rows
COPIES = 2               # copies read per page at most
SPACING = 3.0            # seconds between requests to the archive in this process; no retries
TYPES = {"text/html": "html", "application/xhtml+xml": "html", "text/plain": "text"}
TITLE = re.compile(r"copies ([0-9]+); first ([0-9]{14}); last ([0-9]{14}); digest ([A-Z2-7]{32}); type ([a-z/+]+)")
_LOCK, _LAST = threading.Lock(), [-1e9]


def spaced(call, *args, **kwargs):
    with _LOCK:
        wait = SPACING - (time.monotonic() - _LAST[0])
        if wait > 0:
            time.sleep(wait)
        try:
            return call(*args, **kwargs)
        finally:
            _LAST[0] = time.monotonic()


def same_page(url, original):
    """The index may list http, a default port or the www variant of the address that was asked for."""
    def key(value):
        p = urlsplit(value)
        return (p.hostname or "").removeprefix("www."), p.path.rstrip("/")
    try:
        return not urlsplit(original).query and key(url) == key(original)
    except ValueError:
        return False


def download_index(url):
    return spaced(api_request, "GET", "web.archive.org", "/cdx/search/cdx", accept={"application/json"},
                  params=(("url", url), ("output", "json"), ("fl", "timestamp,original,mimetype,digest"),
                          ("filter", "statuscode:200"), ("limit", -ROWS)))


def index(url, limit, *, transport=download_index):
    """One hit per distinct archived content: the newest first, then those the archive received most often."""
    reply = transport(url)
    if reply.status != "observed":
        return SearchResult(reply.status, [])
    try:
        rows = json.loads(reply.body.decode("utf-8"), object_pairs_hook=unique_object)
        if rows == []:
            return SearchResult("no_result", [])
        if rows[0] != ["timestamp", "original", "mimetype", "digest"]:
            raise ValueError("Unexpected archive index")
        found = {}
        for stamp, original, media, digest in rows[1:]:
            if media in TYPES and same_page(url, original):
                try:
                    capture = ArchiveCapture(stamp, original)
                except ValueError:
                    continue         # one row without a plain address does not discard the listing
                found.setdefault((digest, media), []).append((stamp, capture.reference))
        versions = [(sorted(copies), digest, media) for (digest, media), copies in found.items()]
        versions.sort(key=lambda v: v[0][-1], reverse=True)
        versions = versions[:1] + sorted(versions[1:], key=lambda v: -len(v[0]))
        hits = [{"url": copies[-1][1], "title": f"copies {len(copies)}; first {copies[0][0]}; last {copies[-1][0]}; "
                                                f"digest {digest}; type {media}"} for copies, digest, media in versions]
        # More distinct contents than fit is a partial listing, never a complete history.
        return SearchResult("partial" if len(hits) > limit else "observed" if hits else "no_result", hits[:limit])
    except (ValueError, TypeError, IndexError, AttributeError, UnicodeError, RecursionError):
        return SearchResult("error", [])


def unread(state):
    """Pages whose only outcome was 'unreachable'. A refusal, a redirect or a rate limit is left alone."""
    read = {d["source_id"] for d in state["documents"].values()}
    tried = {}
    for a in state["attempts"].values():
        if "document_format" in a and a["source_id"] not in read:
            tried.setdefault(a["source_id"], set()).add(a["status"])
    urls = [state["sources"][sid]["reference"] for sid, statuses in tried.items() if statuses == {"unreachable"}]
    return [u for u in urls if endpoint_for(u) is not None and urlsplit(u).hostname != "web.archive.org"]


def _open(path, question, scope, urls, max_actions):
    ledger = Ledger.create(path)
    ledger.append("run", "run_started", {"question": question, "scope": scope, "max_calls": max_actions, "mode": "unverified"})
    discovery.configure(ledger, providers=[PROVIDER], max_searches=len(urls))
    return ledger


def _left(ledger, max_actions):
    s = ledger.read()["state"]
    return max_actions - len(s["attempts"]) - len(s["discovery_searches"])


def _read(ledger, url, hit, transport):
    cid = next(c for c, row in ledger.read()["state"]["source_candidates"].items() if row["url"] == hit["url"])
    discovery.review(ledger, cid, status="shortlisted", reason="Archived copy of a page that could not be read; not verified")
    sid = discovery.register_reviewed(ledger, cid, source_id="archived:" + cid.removeprefix("source-candidate:"),
                                      publisher="Internet Archive Wayback Machine", origin=url)
    format = TYPES[TITLE.fullmatch(hit["title"])[5]]
    aid = documents.reserve(ledger, sid, format, "public", ["run"], (sid,))
    try:
        result = transport(ArchiveCapture.parse(hit["url"]), format)
    except Exception:
        result = documents.Download("error")
    return documents.finish(ledger, aid, result)     # version_at stays null: a capture time is not a version date


def recover(parent, path, *, max_actions=None, index_transport=download_index, transport=None):
    """Spend what a finished run left of its own budget on archived copies of the pages it could not reach."""
    from .orchestrator import lexical_query
    snap = parent.read()
    s = snap["state"]
    if s["orchestration"] is None or s["orchestration"]["status"] != "finished":
        raise ValueError("Finish the research run before reading archived copies")
    left = s["orchestration"]["max_actions"] - len(s["attempts"]) - len(s["discovery_searches"])
    budget = left if max_actions is None else max_actions
    if type(budget) is not int or budget > 50:
        raise ValueError("Invalid archive budget")
    urls = unread(s)
    if not urls or budget < 2:
        return {"status": "not_needed" if not urls else "no_budget", "pages": [], "unread": urls}
    question = s["run"]["question"]
    urls = urls[:budget // 2]
    ledger = _open(path, question, f"Archived copies after run head {json.dumps(snap['head'], sort_keys=True)}", urls, budget)
    transport = transport or (lambda c, f: spaced(download_archive_capture, c, f))
    found = {}
    for url in urls:
        found[url] = discovery.search(ledger, lambda q, n: index(q, n, transport=index_transport),
                                      provider=PROVIDER, query=url, basis=["run"], limit=VERSIONS)["hits"]
    for turn in range(COPIES):
        for url in urls:
            if turn < len(found[url]) and _left(ledger, budget) > 0:
                _read(ledger, url, found[url][turn], transport)
    for did in ledger.read()["state"]["documents"]:
        documents.find_passages(ledger, did, lexical_query(question), limit=3, persist=True)
    harvest(ledger, persist=True)
    ledger.append("stop", "run_stopped", {"reason": "archived_copies_read"})
    return report(ledger)


def versions(url, path, *, index_transport=download_index):
    """List the distinct contents an archive holds for one address, without reading any copy."""
    if endpoint_for(url) is None:
        raise ValueError("Use a public HTTPS address without a query")
    ledger = _open(path, "Which distinct contents does the archive index list for " + url, "Archive index only", [url], 1)
    discovery.search(ledger, lambda q, n: index(q, n, transport=index_transport),
                     provider=PROVIDER, query=url, basis=["run"], limit=VERSIONS)
    ledger.append("stop", "run_stopped", {"reason": "index_read"})
    return report(ledger)


def report(ledger):
    """Projection of the journal alone; the same journal always gives the same report."""
    snap = ledger.read()
    s = snap["state"]
    by_reference = {row["reference"]: sid for sid, row in s["sources"].items()}
    pages = []
    for search in s["discovery_searches"].values():
        rows = []
        for hit in search["hits"]:
            m = TITLE.fullmatch(hit["title"])
            row = {"url": hit["url"], "copies": int(m[1]), "first": m[2], "last": m[3], "digest": m[4], "read": None}
            for a in s["attempts"].values():
                if a["source_id"] == by_reference.get(hit["url"]):
                    doc = s["documents"].get(a["document_id"]) or {}
                    row["read"] = {"status": a["status"], "document": a["document_id"], "raw_sha256": doc.get("raw_sha256")}
            rows.append(row)
        pages.append({"url": search["query"], "index": search["status"], "contents": rows,
                      "different_contents_listed": len(rows) > 1})
    return {"status": "finished", "run": s["run"]["scope"], "actions": len(s["attempts"]) + len(s["discovery_searches"]),
            "pages": pages, "passages": s["passages"], "head": snap["head"],
            "scope": "What one archive received, not the live page or an independent source. A different digest means "
                     "different bytes, not a different meaning; no listing means only that this index returned none."}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    listing = commands.add_parser("versions", help="List distinct archived contents of one public page")
    listing.add_argument("url")
    listing.add_argument("journal", type=Path)
    listing.add_argument("--public", action="store_true", required=True, help="Authorize sending this address to the archive")
    inspect = commands.add_parser("inspect")
    inspect.add_argument("journal", type=Path)
    args = parser.parse_args()
    result = versions(args.url, args.journal) if args.command == "versions" else report(Ledger(args.journal))
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
