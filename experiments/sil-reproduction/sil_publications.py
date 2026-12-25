"""What makers and other CVE authorities published, as publications instead of loose identifiers.

The CVE Program commits every update to one public repository, and each commit message lists the identifiers that are new.
One bulletin of a maker often holds many of them. This module reads those commits in the order of time, rebuilds each new
record from the change itself, checks it against the hash that git gives the file, and puts records with the same author and
the same address together. That address is the stable name of the publication; an identifier is only one of its parts.

Pure functions plus two reads. Nothing here says that a publication is urgent: the order below uses facts that the author
states, and is a choice of what to look at first within a small budget. See docs/sil-early/PROTOCOL.md for its measurement.
"""
from __future__ import annotations

import hashlib
import json
import re

REPO = "CVEProject/cvelistV5"
CVE = re.compile(r"CVE-\d{4}-\d{4,}")
NEW = re.compile(r"-\s*\d+ new CVEs?:([^\n]*)")
LISTED, FILES = 100, 100
FILE = re.compile(r"cves/\d{4}/\d+xxx/(CVE-\d{4}-\d{4,})\.json")


def new_in(message):
    """The identifiers that a commit message lists as new."""
    m = NEW.search(message or "")
    return CVE.findall(m[1]) if m else []


def rebuilt(file):
    """The text of an added file, from its patch. None unless git's own hash of the file agrees."""
    patch = file.get("patch")
    if file.get("status") != "added" or not isinstance(patch, str) or not patch.startswith("@@ -0,0 +1"):
        return None
    lines = patch.split("\n")[1:]
    whole = not (lines and lines[-1].startswith("\\"))
    rows = [x[1:] for x in lines if x.startswith("+")]
    if len(rows) != len(lines) - (0 if whole else 1):
        return None
    data = ("\n".join(rows) + ("\n" if whole else "")).encode()
    return data.decode() if hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest() == file.get("sha") else None


def order_of_reading(commits, limit):
    """The commits to read first: most new identifiers, then the newest. More records per request, whoever wrote them."""
    return sorted((c for c in commits if c["new"]), key=lambda c: (-len(c["new"]), _descending(c["date"])))[:limit]


def _descending(text):
    return tuple(-ord(ch) for ch in str(text or ""))


def _name(value):
    return re.sub(r"[^a-z0-9]", "", str(value or "").lower())


def _score(cna):
    """(highest base score, whether that vector is over the network without a login) as the author gives it."""
    best = (0.0, False)
    for m in cna.get("metrics") or []:
        for key in ("cvssV4_0", "cvssV3_1", "cvssV3_0"):
            v = m.get(key) if isinstance(m, dict) else None
            if isinstance(v, dict) and isinstance(v.get("baseScore"), (int, float)) and not isinstance(v["baseScore"], bool):
                parts = str(v.get("vectorString") or "").split("/")
                best = max(best, (float(v["baseScore"]), "AV:N" in parts and "PR:N" in parts))
    return best


def summary(doc, cve):
    """The facts of one new record that say whose it is and what it is about. None when it is not that record."""
    meta, cna = (doc.get("cveMetadata") or {}), ((doc.get("containers") or {}).get("cna") or {})
    if meta.get("cveId") != cve or meta.get("state") != "PUBLISHED":
        return None
    refs = [r for r in cna.get("references") or [] if isinstance(r, dict) and re.match(r"https?://", str(r.get("url")))]
    own = next((r["url"] for r in refs if "vendor-advisory" in (r.get("tags") or [])), refs[0]["url"] if refs else None)
    affected = [a for a in cna.get("affected") or [] if isinstance(a, dict)]
    score, open_ = _score(cna)
    return {"cve": cve, "assigner": str(meta.get("assignerShortName") or "unknown"), "address": own, "published_at": meta.get("datePublished"),
            "vendors": sorted({str(a["vendor"]) for a in affected if a.get("vendor")}), "products": sorted({str(a["product"]) for a in affected if a.get("product")}),
            "score": score, "open": open_}


def by_maker(p):
    """The author writes about a product of its own, by name. A large maker or this role alone says nothing about urgency."""
    a = _name(p["assigner"])
    return len(a) > 1 and any(a in v or (len(v) > 2 and v in a) for v in map(_name, p["vendors"]))


def publications(rows):
    """Records of one author with one address are one publication. A record without an address stands alone."""
    out = {}
    for r in rows:
        key = f"{r['assigner']}|{r['address'] or r['cve']}"
        p = out.setdefault(key, {"id": "publication:" + hashlib.sha256(key.encode()).hexdigest()[:24], "assigner": r["assigner"], "address": r["address"], "records": [],
                                 "vendors": [], "products": [], "score": 0.0, "critical_open": False, "lead": None, "first_at": r["at"], "commits": []})
        if p["lead"] is None or (r["score"], r["cve"]) > (p["score"], p["lead"]):
            p["lead"], p["score"] = r["cve"], r["score"]
        p["records"] = sorted({*p["records"], r["cve"]})
        p["vendors"], p["products"] = sorted({*p["vendors"], *r["vendors"]}), sorted({*p["products"], *r["products"]})
        p["critical_open"] = p["critical_open"] or (r["score"] >= 9.0 and r["open"])
        p["first_at"], p["commits"] = min(p["first_at"], r["at"]), sorted({*p["commits"], r["commit"]})
    for p in out.values():
        p["maker"] = by_maker(p)
    return list(out.values())


def order_to_follow(found):
    """What to look at first. Stated facts in a fixed order, no score of our own and no claim about weight."""
    return sorted(found, key=lambda p: (not p["maker"], not p["critical_open"], -len(p["records"]), _descending(p["first_at"]), p["id"]))


def listing(fetcher, since, until, pages=2):
    """(captures, commits newest first, whether the list was cut off)."""
    caps, commits, cut = [], [], False
    for page in range(1, pages + 1):
        cap = fetcher.get("api.github.com", f"/repos/{REPO}/commits", [("since", since), ("until", until), ("per_page", LISTED), ("page", page)])
        caps.append(cap)
        rows = cap.json() if cap.status == "observed" else []
        if not isinstance(rows, list):
            raise ValueError("Unexpected commit list")
        for c in rows:
            commit = (c or {}).get("commit") or {}
            if re.fullmatch(r"[0-9a-f]{40}", str((c or {}).get("sha"))):
                commits.append({"sha": c["sha"], "date": (commit.get("committer") or {}).get("date"), "new": new_in(commit.get("message"))})
        cut = len(rows) == LISTED
        if not cut:
            break
    return caps, commits, cut


def records_in(cap, commit):
    """(records, unreadable identifiers) of one commit, from its captured answer."""
    doc = cap.json() if cap.status == "observed" else {}
    rows, seen = [], set()
    for file in doc.get("files") or []:
        m = FILE.fullmatch(str((file or {}).get("filename")))
        if not m or m[1] not in commit["new"]:
            continue
        text = rebuilt(file)
        try:
            row = summary(json.loads(text), m[1]) if text else None
        except (ValueError, AttributeError, TypeError, KeyError):
            row = None
        if row:
            rows.append({**row, "at": commit["date"], "commit": commit["sha"]})
            seen.add(m[1])
    return rows, [c for c in commit["new"] if c not in seen]
