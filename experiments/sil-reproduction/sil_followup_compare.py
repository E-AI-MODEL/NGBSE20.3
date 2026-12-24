"""Old and new follow-up of carried seeds on the same recorded questions. Rules: docs/WEIGHTLESS.md, fixed before the run.

    python experiments/sil-reproduction/sil_followup_compare.py plan                 # offline: what each rule would ask
    python experiments/sil-reproduction/sil_followup_compare.py run OUT_DIR          # live, read-only, GitHub only, no token needed
    python experiments/sil-reproduction/sil_followup_compare.py score OUT_DIR        # offline, from the captured bytes

Both rules get the seeds that travelled into the recorded run EVIDENCE and the observations of that run. The old rule is
what that run did: its recorded searches. The new rule is Pipeline.carry_reassess itself. Nothing is written to a pilot run.
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), str(HERE)]

from ngbse.public_transport import ApiReply, api_request  # noqa: E402
import sil_pipeline as P  # noqa: E402
import sil_seed_lives as L  # noqa: E402
import sil_sources as S  # noqa: E402

PREVIOUS, EVIDENCE = "20261221T031819Z-ngbse", "20261221T040143Z-ngbse"
PRACTICE = {"GHSA-q92j-grw3-h492"}      # looked at while the rule was written: not scored
SINCE = "2026-11-21"                    # the date limit that the recorded searches used
REACHABLE = {"cve-history", "history"}  # lookups that need GitHub only


class Replay:
    """The recorded state for reading; assessments are kept aside, not journaled."""
    def __init__(self, state):
        self.state, self.events = state, []

    def read(self):
        return {"state": self.state}

    def append(self, *event):
        self.events.append(event)


def plan(pilot=HERE / "pilot"):
    state = L.load(pilot / EVIDENCE)["state"]
    with tempfile.TemporaryDirectory() as tmp:
        pipe = P.Pipeline(P.load_config(HERE / "sil-config.json"), Path(tmp) / "x", previous=str(pilot / PREVIOUS), sleep=lambda s: None)
        carry, unreadable = pipe.carry, [n for n in pipe.negatives if n["kind"] == "carried_question_unreadable"]
    pipe.ledger = Replay(state)
    tasks = pipe.carry_reassess()
    by_gap = {i["gap_id"]: i for i in carry.values()}
    old = [{"query": r["query"], "seeds": sorted(set(r["basis"]) & by_gap.keys())}
           for r in state["discovery_searches"].values() if set(r["basis"]) & by_gap.keys()]
    order = sorted(tasks, key=lambda t: (t.get("provider", t.get("route", "")), str(t.get("query", t.get("target")))))  # as run_tasks does
    questions = {}
    for item in carry.values():
        q = item.get("inquiry") or {}
        if q.get("type") == "temporal_change" and q["origin"] == "github-advisory-database" and not set(q["records"]) & PRACTICE:
            values = changed_values(pilot, state_of(pilot, item), item["origin_gap"])
            if values:
                row = questions.setdefault(f"{q['records'][0]}@{q['versions'][-1]}", {"record": q["records"][0], "cve": q["cve"],
                                           "after": q["versions"][0], "until": q["versions"][-1], "values": []})
                row["values"] = sorted(set(row["values"]) | values)
    return {"seeds": len(carry), "unreadable": sum(len(n["keys"]) for n in unreadable), "old": sorted(old, key=lambda r: r["query"]),
            "new": [{k: t[k] for k in ("kind", "route", "provider", "target", "query", "path", "gap_id", "reason") if k in t} for t in order],
            "inquiries": {i["gap_id"]: i.get("inquiry") for i in carry.values()}, "questions": questions}


def state_of(pilot, item, cache={}):
    if item["origin_run"] not in cache:
        cache[item["origin_run"]] = L.load(pilot / item["origin_run"])["state"]
    return cache[item["origin_run"]]


def changed_values(pilot, state, gap_id):
    """Exact addresses or version ranges that differ between the two captured advisory files behind a gap."""
    docs = []
    for oid in state["gaps"][gap_id]["basis"]:
        o = state["observations"].get(oid)
        m = re.search(r"#sha256=([0-9a-f]{64})", o["locator"]) if o else None
        blob = next((b for b in pilot.glob(f"*/captures/{m.group(1)}.bin")), None) if m else None
        if blob:
            d = json.loads(blob.read_bytes())
            docs.append({r["url"] for r in d.get("references") or []}
                        | {str(v) for a in d.get("affected") or [] for v in (a.get("database_specific") or {}).values()})
    return docs[0] ^ docs[1] if len(docs) == 2 else set()


def commits_from_git(directory):
    """Transport that answers one call from a local clone: GitHub's list of commits for a cvelistV5 file. All else goes out as usual."""
    def call(method, host, path, **kw):
        q = dict(kw.get("params") or ())
        if host != "api.github.com" or path != "/repos/CVEProject/cvelistV5/commits":
            return api_request(method, host, path, **kw)
        log = subprocess.run(["git", "-C", str(directory), "log", "-n", str(q["per_page"]), "--format=%H%x09%cI%x09%s", *([f"--until={q['until']}"] if "until" in q else []),
                              "origin/main", "--", q["path"]], capture_output=True, text=True, check=True).stdout
        rows = [dict(zip(("sha", "date", "message"), line.split("\t", 2))) for line in log.splitlines()]
        return ApiReply("observed", json.dumps([{"sha": x["sha"], "commit": {"committer": {"date": x["date"]}, "message": x["message"]}} for x in rows]).encode(),
                        "application/json", (), 200)
    return call


def run(out, cvelist=None):
    out = Path(out)
    out.mkdir(parents=True)
    p = plan()
    fetch = S.Fetcher(out / "captures", max_requests=200, use_tokens=False, transport=commits_from_git(cvelist) if cvelist else api_request)
    routes, log = S.Routes(fetch), {"old": [], "new": []}
    limit = len(p["old"])  # equal number of steps
    for t in p["new"][:limit]:
        before, status, captures = fetch.requests, "not_run", []
        if t["kind"] == "lookup" and t["route"] in REACHABLE:
            ident, _, until = t["target"].partition("@")
            cap, commits, reps = (routes.cve_history(ident, until=until) if t["route"] == "cve-history"
                                  else routes.advisory_history(ident, None, path=t["path"]))
            status, captures = cap.status, [{"sha256": r.capture_sha256, "version_at": r.version_at, "commit": r.meta["commit"]} for r in reps]
        elif t["kind"] == "search":
            cap, _ = routes.search({"github-prs": "prs", "github-commits": "commits"}[t["provider"]], t["query"], None, 5)
            status, captures = cap.status, [{"sha256": cap.sha256}]
        log["new"].append({**t, "status": status, "captures": captures, "requests": fetch.requests - before})
    for r in p["old"]:
        before = fetch.requests
        cap, _ = routes.search("issues", r["query"], SINCE, 5)
        log["old"].append({**r, "status": cap.status, "captures": [{"sha256": cap.sha256}], "requests": fetch.requests - before})
    fetch.write_manifest()
    (out / "log.json").write_text(json.dumps({**{k: p[k] for k in ("seeds", "unreadable", "questions")}, **log,
                                              "planned_new": len(p["new"]), "commit_lists_from": "git clone" if cvelist else "GitHub API"}, indent=1, ensure_ascii=False))


def score(out):
    """Per question: pages that name the record; that hold an exact changed value; and that are also dated inside the change interval."""
    out = Path(out)
    log = json.loads((out / "log.json").read_text())
    body = lambda c: json.loads((out / "captures" / f"{c['sha256']}.bin").read_bytes())
    table = {}
    for key, q in log["questions"].items():
        inside = lambda at: q["after"] < at <= q["until"]
        row = {}
        for arm in ("old", "new"):
            asked, names, holds, dated = False, 0, 0, 0
            for step in log[arm]:
                about = step.get("query") or step["target"]
                if not (q["record"] in about or (q["cve"] and q["cve"] in about and q["until"] in about)):
                    continue
                asked = asked or step["status"] in {"observed", "no_result"}
                if step.get("route") == "cve-history":
                    docs = [(c["version_at"], set(S.cve5_references(body(c)))) for c in sorted(step["captures"], key=lambda c: c["version_at"])]
                    names += len(docs)
                    holds += sum(bool(refs & set(q["values"])) for _, refs in docs)
                    dated += sum(bool((b - a) & set(q["values"])) and inside(at) for (_, a), (at, b) in zip(docs, docs[1:]))  # gained here
                elif step["status"] == "observed" and step.get("route") is None:
                    for it in body(step["captures"][0])["items"]:
                        text = f"{it.get('title') or ''}\n{it.get('body') or ''}"
                        hit = any(v in text for v in q["values"])
                        names += q["record"] in text or bool(q["cve"] and q["cve"] in text)
                        holds += hit
                        dated += hit and inside(S.iso(it["created_at"]))
            row[arm] = {"asked": asked, "names_record": names, "holds_changed_value": holds, "answer_candidates": dated}
        table[key] = row
    arms = {arm: {"steps": len(log[arm]), "requests": sum(s["requests"] for s in log[arm]),
                  "statuses": {x: sum(s["status"] == x for s in log[arm]) for x in sorted({s["status"] for s in log[arm]})},
                  **{f"questions_{k}": sum(bool(r[arm][k]) for r in table.values()) for k in ("asked", "names_record", "holds_changed_value", "answer_candidates")}}
            for arm in ("old", "new")}
    return {"questions": len(table), "seeds": log["seeds"], "unreadable": log["unreadable"], "commit_lists_from": log["commit_lists_from"], "planned_new": log["planned_new"], "arms": arms, "table": table}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("action", choices=("plan", "run", "score"))
    parser.add_argument("out", nargs="?")
    parser.add_argument("--cvelist-git", help="local clone of CVEProject/cvelistV5, for when the shared GitHub API limit is used up")
    args = parser.parse_args()
    if args.action == "plan":
        out = plan()
        print(json.dumps({k: v for k, v in out.items() if k != "inquiries"}, indent=1))
    elif args.action == "run":
        run(args.out, args.cvelist_git)
    else:
        print(json.dumps(score(args.out), indent=1))
