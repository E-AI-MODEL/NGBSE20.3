"""Replays the first step of Discovery on the public history of the CVE list, for docs/sil-early/PROTOCOL.md.

    sil_early_replay.py CVELIST_GIT NCSC_JSON CACHE_DIR --out RESULT_JSON

CVELIST_GIT is a clone of CVEProject/cvelistV5 (history alone is enough); records are read at their own commit. This is a
reconstruction: it shows what a run could have read at a moment, not that anything was signalled then.
"""
import argparse, hashlib, json, subprocess, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

import sil_publications as B

UTC = timezone.utc
when = lambda t: datetime.fromisoformat(t.replace("Z", "+00:00"))


def history(git):
    raw = subprocess.run(["git", "-C", git, "log", "--format=%H%x1f%cI%x1f%B%x1e"], capture_output=True, text=True, check=True).stdout
    rows = [x.strip().split("\x1f") for x in raw.split("\x1e") if x.strip()]
    return [{"sha": h, "date": when(d).astimezone(UTC).isoformat(), "new": B.new_in(m), "message": m} for h, d, m in rows]


def fetch(cache, sha, path):
    f = Path(cache) / hashlib.sha256(f"{sha}/{path}".encode()).hexdigest()
    if not f.exists():
        try:
            with urllib.request.urlopen(f"https://raw.githubusercontent.com/{B.REPO}/{sha}/{path}", timeout=60) as r:
                f.write_bytes(r.read())
        except OSError:
            return None
    return json.loads(f.read_bytes())


def main():
    p = argparse.ArgumentParser()
    p.add_argument("git"); p.add_argument("ncsc"); p.add_argument("cache"); p.add_argument("--out", required=True)
    p.add_argument("--reads", type=int, default=12); p.add_argument("--follow", type=int, default=2)
    a = p.parse_args()
    Path(a.cache).mkdir(parents=True, exist_ok=True)
    commits, cases = history(a.git), json.loads(Path(a.ncsc).read_text())["advisories"]
    first = {}
    for c in reversed(commits):
        for cve in c["new"]:
            first.setdefault(cve, c["date"])
    pool, runs, t = ThreadPoolExecutor(24), [], datetime(2026, 12, 11, tzinfo=UTC)
    while t <= datetime(2026, 12, 24, 12, tzinfo=UTC):
        known = [c for c in commits if when(c["date"]) <= t]
        window = [c for c in known if when(c["date"]) > t - timedelta(hours=12)]
        delta = fetch(a.cache, known[0]["sha"], "cves/delta.json") or {}
        listed = [r["cveId"] for r in delta.get("new") or []] or [r["cveId"] for r in delta.get("updated") or []]
        old = list(dict.fromkeys(listed))[:2]
        read = B.order_of_reading(window, a.reads)
        jobs = [(c, cve) for c in read for cve in c["new"]]
        docs = pool.map(lambda j: fetch(a.cache, j[0]["sha"], "cves/{}/{}xxx/{}.json".format(j[1].split("-")[1], j[1].split("-")[2][:-3], j[1])), jobs)
        rows = [{**s, "at": c["date"], "commit": c["sha"]} for (c, cve), d in zip(jobs, docs) if d and (s := B.summary(d, cve))]
        found = B.publications(rows)
        new = B.order_to_follow(found)[:a.follow]
        chance = sorted(found, key=lambda x: hashlib.sha256(f"{t.isoformat()}|{x['id']}".encode()).hexdigest())[:a.follow]
        runs.append({"at": t.isoformat(), "commits": len(window), "new_identifiers": sum(len(c["new"]) for c in window), "read_commits": len(read), "read_records": len(rows), "unreadable": len(jobs) - len(rows), "publications": len(found),
                     "requests": {"old": 1, "new": -(-len(window) // B.LISTED) + len(read)},
                     "old": {"seen": old, "followed": old}, "new": {"seen": sorted(r["cve"] for r in rows), "followed": sorted({c for x in new for c in x["records"]}), "leads": [{k: x[k] for k in ("lead", "assigner", "address", "products", "score", "maker", "critical_open")} | {"n": len(x["records"]), "records": x["records"]} for x in new]},
                     "hash": {"seen": sorted(r["cve"] for r in rows), "followed": sorted({c for x in chance for c in x["records"]}), "leads": [{"lead": x["lead"], "assigner": x["assigner"]} for x in chance]}})
        print(t.isoformat(), runs[-1]["new_identifiers"], runs[-1]["read_records"], [x["lead"] + " " + x["assigner"] for x in new], flush=True)
        t += timedelta(hours=12)
    named = {c for x in cases for c in x["cves"]}
    out = []
    for x in cases:
        at, row = when(x["at"]), {"id": x["id"], "at": x["at"], "numbers": len(x["cves"]), "apart": bool(x.get("known_before"))}
        times = [first[c] for c in x["cves"] if c in first]
        row["first_public"] = min(times) if times else None
        row["older_than_history"] = bool(x["cves"]) and len(times) < len(x["cves"])
        row["available"] = bool(times) and when(min(times)) < at
        row["hours_before"] = round((at - when(min(times))).total_seconds() / 3600, 1) if row["available"] else None
        for arm in ("old", "new", "hash"):
            for what in ("seen", "followed"):
                hits = [r["at"] for r in runs if when(r["at"]) < at and set(r[arm][what]) & set(x["cves"])]
                row[f"{arm}_{what}"] = min(hits) if hits else None
        out.append(row)
    counted = [r for r in out if not r["apart"] and r["numbers"]]
    total = {"cases": len(counted), "without_number": sum(not r["numbers"] for r in out), "available": sum(r["available"] for r in counted), **{f"{arm}_{w}": sum(bool(r[f"{arm}_{w}"]) for r in counted) for arm in ("old", "new", "hash") for w in ("seen", "followed")}}
    leads = [x for r in runs for x in r["new"]["leads"]]
    result = {"runs": runs, "cases": out, "totals": total, "requests": {k: sum(r["requests"][k] for r in runs) for k in ("old", "new")},
              "followed_without_ncsc": sum(not named & set(x["records"]) for x in leads), "publications_behind_followed": len({x["lead"] for r in runs for x in r["new"]["leads"] if named & set(x["records"])}), "followed": len(leads),
              "decision": {"seen_more": total["new_seen"] > total["old_seen"], "followed_not_less": total["new_followed"] >= max(total["old_followed"], total["hash_followed"])}}
    Path(a.out).write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps({k: result[k] for k in ("totals", "requests", "followed", "followed_without_ncsc", "publications_behind_followed", "decision")}, indent=1))
    for r in out:
        print(r["id"], r["at"], "public", r["first_public"], r["hours_before"], "| old", r["old_seen"], "| new", r["new_seen"], r["new_followed"], "| hash", r["hash_followed"], "APART" if r["apart"] else "")


main()
