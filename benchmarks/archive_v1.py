"""Frozen questions about public pages that vanished, moved or changed. Written before any archive route existed.

`expect` is a phrase the page is known to have carried; `basis` is an independent public source for what
happened to it. Questions are not added, removed or reworded after a run. Not a held-out set: the author
chose well-documented pages, so this measures whether a route works, not how often it helps in general.
"""
import hashlib
import json

VERSION = "archive-v1"
CASES = (
    {"id": "osvdb", "kind": "vanished", "url": "https://osvdb.org/", "expect": "vulnerability database",
     "question": "What was the Open Sourced Vulnerability Database?",
     "basis": "https://www.theregister.com/2016/04/06/open_source_vuln_database_closes/"},
    {"id": "opengrey", "kind": "vanished", "url": "https://www.opengrey.eu/", "expect": "grey literature in europe",
     "question": "What did the OpenGrey repository of European grey literature offer?",
     "basis": "https://greynet.org/opengreyrepository.html"},
    {"id": "bid-66690", "kind": "vanished", "url": "https://www.securityfocus.com/bid/66690", "expect": "cve-2014-0160",
     "question": "Which CVE did SecurityFocus record 66690 describe?",
     "basis": "https://seclists.org/bugtraq/2021/Jan/0"},
    {"id": "bid-70103", "kind": "vanished", "url": "https://www.securityfocus.com/bid/70103", "expect": "cve-2014-6271",
     "question": "Which CVE did SecurityFocus record 70103 describe?",
     "basis": "https://seclists.org/bugtraq/2021/Jan/0"},
    {"id": "we-the-people", "kind": "redirected", "url": "https://petitions.whitehouse.gov/", "expect": "petition",
     "question": "What could citizens do on the White House petitions site?",
     "basis": "https://en.wikipedia.org/wiki/We_the_People_(petitioning_system)"},
    {"id": "freebase", "kind": "redirected", "url": "https://www.freebase.com/", "expect": "people, places, and things",
     "question": "How did Freebase describe its community database?",
     "basis": "https://groups.google.com/g/freebase-discuss/c/WEnyO8f7xOQ"},
    {"id": "postgresql-versions", "kind": "changed", "url": "https://www.postgresql.org/support/versioning/", "expect": "end of life",
     "question": "Has the PostgreSQL versioning policy page changed over time?",
     "basis": "yearly major releases are added to this page"},
    {"id": "sqlite-changes", "kind": "changed", "url": "https://www.sqlite.org/changes.html", "expect": "release history",
     "question": "Has the SQLite release history page changed over time?",
     "basis": "every release is added to this page"},
    {"id": "rfc-2119", "kind": "control-live", "url": "https://www.rfc-editor.org/rfc/rfc2119.txt", "expect": "requirement levels",
     "question": "Which key words does RFC 2119 define?",
     "basis": "published RFCs are not altered; the live page is expected to answer"},
    {"id": "never-published", "kind": "control-absent", "url": "https://www.iana.org/ngbse-archive-control-never-published",
     "expect": None, "question": "What does this never published control page say?",
     "basis": "address invented for this set"},
)


def digest():
    return hashlib.sha256(json.dumps(CASES, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
