"""Readable, verifiable SIL run reports.

The report is derived only from result.json and the captured bytes in captures/. For every
advisory revision the before/after difference is recomputed here from the two captured file
versions; the pipeline's own change list is then checked against that recomputation. A reader
can repeat each step: every finding names the commit, both raw file URLs and the SHA-256 of
the captured bytes.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path

LEVEL_WORDS = {
    "observed_information_difference": "observed difference between two recorded versions (not established loss)",
    "established_relevant_information_loss": "established relevant information loss",
    "possible_operational_consequence": "possible operational consequence",
    "observed_decision": "observed decision",
    "executed_action": "executed action",
    "verified_security_outcome": "verified security outcome",
}
FRESHNESS_WORDS = {"current_priority": "within the last 7 days", "current": "within the 30-day window",
                   "historical": "older than the window", "undated_review": "date unknown",
                   "modification_unverified": "modification date not verified"}
NAMES = {"summary": "Summary", "details": "Description", "aliases": "Aliases", "references": "References",
         "severity": "CVSS scores", "withdrawn": "Withdrawn", "published": "Published",
         "database_specific.severity": "Severity label", "database_specific.cwe_ids": "CWE IDs",
         "database_specific.nvd_published_at": "NVD publication date",
         "database_specific.github_reviewed": "Reviewed by GitHub",
         "database_specific.github_reviewed_at": "GitHub review date"}
# Normalized pipeline fields -> raw OSV paths that carry them.
FIELD_PATHS = {
    "affected_db_specific": lambda p: p.startswith("affected[") and ".database_specific" in p,
    "affected_events": lambda p: p.startswith("affected[") and (p.endswith(".ranges") or p.endswith(".versions")),
    "nvd_published_at": lambda p: p == "database_specific.nvd_published_at",
    "references": lambda p: p == "references",
    "references_count": lambda p: p == "references",
    "severity": lambda p: p == "database_specific.severity",
    "cvss_v3_vector": lambda p: p == "severity",
    "cvss_v4_vector": lambda p: p == "severity",
    "cwes": lambda p: p == "database_specific.cwe_ids",
    "aliases": lambda p: p == "aliases",
    "cve_id": lambda p: p == "aliases",
    "summary": lambda p: p == "summary",
    "details_sha": lambda p: p == "details",
    "withdrawn_at": lambda p: p == "withdrawn",
    "github_reviewed_at": lambda p: p == "database_specific.github_reviewed_at",
    "published_at": lambda p: p == "published",
}
IGNORED = {"modified", "schema_version"}


def canon(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def flatten(doc):
    """OSV document -> {path: value}; lists become sorted lists of readable strings."""
    out = {}
    for key, value in (doc or {}).items():
        if key in IGNORED:
            continue
        if key == "references":
            out[key] = sorted(f"{r.get('type', '')} {r.get('url', '')}".strip() for r in value or [])
        elif key == "severity":
            out[key] = sorted(f"{s.get('type', '')} {s.get('score', '')}".strip() for s in value or [])
        elif key == "affected":
            for a in value or []:
                pkg = a.get("package") or {}
                base = f"affected[{pkg.get('ecosystem', '?')}/{pkg.get('name', '?')}]"
                ranges = []
                for r in a.get("ranges") or []:
                    events = ", ".join(f"{k} {v}" for e in r.get("events") or [] for k, v in e.items())
                    ranges.append(f"{r.get('type', '')}: {events}")
                out[base + ".ranges"] = sorted(ranges)
                if a.get("versions"):
                    out[base + ".versions"] = sorted(map(str, a["versions"]))
                for sub in ("database_specific", "ecosystem_specific"):
                    for k, v in (a.get(sub) or {}).items():
                        out[f"{base}.{sub}.{k}"] = v
        elif key == "database_specific" and isinstance(value, dict):
            for k, v in value.items():
                out[f"database_specific.{k}"] = sorted(map(str, v)) if isinstance(v, list) else v
        elif isinstance(value, list):
            out[key] = sorted(canon(v) if not isinstance(v, str) else v for v in value)
        else:
            out[key] = value
    return out


def diff(before, after):
    a, b = flatten(before), flatten(after)
    rows = []
    for path in sorted(set(a) | set(b)):
        va, vb = a.get(path), b.get(path)
        if va == vb:
            continue
        row = {"path": path}
        if isinstance(va, list) or isinstance(vb, list):
            la, lb = va or [], vb or []
            row.update(kind="list", added=[x for x in lb if x not in la], removed=[x for x in la if x not in lb])
        elif path in a and path not in b:
            row.update(kind="removed", before=va)
        elif path in b and path not in a:
            row.update(kind="added", after=vb)
        else:
            row.update(kind="changed", before=va, after=vb)
        rows.append(row)
    return rows


def label(path):
    if path in NAMES:
        return NAMES[path]
    if path.startswith("affected["):
        pkg, _, rest = path[len("affected["):].partition("]")
        rest = rest.lstrip(".").replace("database_specific.", "").replace("ecosystem_specific.", "").replace("_", " ")
        return f"{pkg.split('/', 1)[-1]} ({pkg.split('/', 1)[0]}): {rest or 'affected'}"
    return path.replace("database_specific.", "").replace("_", " ")


def short(value, limit=160):
    text = value if isinstance(value, str) else canon(value)
    return text if len(text) <= limit else text[:limit] + f"… ({len(text)} characters)"


def describe(row):
    name = label(row["path"])
    if row["kind"] == "list":
        parts = []
        if row["added"]:
            parts.append(f"added {len(row['added'])}: " + "; ".join(f"`{short(x)}`" for x in row["added"][:8])
                         + (f"; and {len(row['added']) - 8} more" if len(row["added"]) > 8 else ""))
        if row["removed"]:
            parts.append(f"removed {len(row['removed'])}: " + "; ".join(f"`{short(x)}`" for x in row["removed"][:8])
                         + (f"; and {len(row['removed']) - 8} more" if len(row["removed"]) > 8 else ""))
        return f"**{name}**: " + "; ".join(parts)
    if row["kind"] == "removed":
        return f"**{name}**: removed (was `{short(row['before'])}`)"
    if row["kind"] == "added":
        return f"**{name}**: added `{short(row['after'])}`"
    if row["path"] in {"details", "summary"}:
        return f"**{name}**: text changed ({len(str(row['before']))} → {len(str(row['after']))} characters)"
    return f"**{name}**: `{short(row['before'])}` → `{short(row['after'])}`"


def when(iso):
    if not iso:
        return "unknown time"
    try:
        d = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except ValueError:
        return iso
    return f"{d.day} {d.strftime('%b %Y %H:%M')} UTC"


class Captures:
    def __init__(self, run_dir):
        self.dir = Path(run_dir) / "captures"
        path = self.dir / "manifest.json"
        self.by_url = {}
        if path.is_file():
            for m in json.loads(path.read_text()):
                if m.get("status") == "observed":
                    self.by_url.setdefault(m["url"], m)

    def load(self, url):
        """(sha256, parsed JSON, problem) for a captured URL; the bytes are re-hashed on every read."""
        m = self.by_url.get(url)
        if not m:
            return None, None, "not captured"
        blob = self.dir / f"{m['sha256']}.bin"
        if not blob.is_file():
            return m["sha256"], None, "capture file missing"
        data = blob.read_bytes()
        if hashlib.sha256(data).hexdigest() != m["sha256"]:
            return m["sha256"], None, "capture hash mismatch"
        try:
            return m["sha256"], json.loads(data), None
        except ValueError:
            return m["sha256"], None, "capture is not JSON"


def revision_urls(f):
    after = f["source_urls"][0]
    commit, prev = f["source_versions"].get("commit"), f["source_versions"].get("previous_commit")
    before = after.replace(f"/{commit}/", f"/{prev}/") if commit and prev else None
    return before, after


def recompute(f, caps):
    """Recompute a revision finding from the two captured file versions and check the pipeline's change list."""
    before_url, after_url = revision_urls(f)
    sha_a, doc_a, err_a = caps.load(before_url) if before_url else (None, None, "previous version unknown")
    sha_b, doc_b, err_b = caps.load(after_url)
    out = {"before_url": before_url, "after_url": after_url, "before_sha256": sha_a, "after_sha256": sha_b}
    if err_a or err_b:
        out.update(status="not_verifiable", problem="; ".join(x for x in (err_a and f"before: {err_a}", err_b and f"after: {err_b}") if x))
        return out
    rows = diff(doc_a, doc_b)
    claimed = sorted((f.get("observed_change") or {}).keys())
    confirmed, unconfirmed, unmapped = [], [], []
    for field in claimed:
        pred = FIELD_PATHS.get(field)
        if pred is None:
            unmapped.append(field)
        elif any(pred(r["path"]) for r in rows):
            confirmed.append(field)
        else:
            unconfirmed.append(field)
    covered = {r["path"] for r in rows if any(FIELD_PATHS[c](r["path"]) for c in confirmed)}
    out.update(rows=rows, claimed=claimed, confirmed=confirmed, unconfirmed=unconfirmed, unmapped=unmapped,
               also_changed=[r["path"] for r in rows if r["path"] not in covered],
               status="confirmed" if claimed and not unconfirmed and not unmapped else "mismatch")
    return out


def finding_block(f, caps, n):
    lines = []
    if f.get("type") == "source_revision_with_propagation_check":
        ident = f.get("identifier") or f["event"].split(" ", 1)[0]
        sv = f["source_versions"]
        lines.append(f"### {n}. {ident} — record changed {when(f.get('event_date'))}")
        lines.append("")
        lines.append(f"`{f['id']}` · GitHub Advisory Database · commit `{(sv.get('previous_commit') or '?')[:10]}` → "
                     f"`{(sv.get('commit') or '?')[:10]}` · published {when(f.get('published_at'))}")
        lines.append("")
        v = recompute(f, caps)
        if v.get("rows"):
            lines.append("What changed (recomputed from the two captured file versions):")
            lines.append("")
            lines += [f"- {describe(r)}" for r in v["rows"]]
        else:
            lines.append(f"What changed (pipeline record; recomputation not possible: {v.get('problem')}): "
                         + "; ".join(sorted((f.get("observed_change") or {}).keys())))
        lines.append("")
        controls, related = f.get("positive_controls") or [], f.get("downstream") or []
        down = []
        if controls:
            down.append(f"{len(controls)} downstream copies already carry the new values")
        for d in related:
            down.append(f"{d['upstream']} → {d['downstream']} differs on {d['field']} ({d['timing'].replace('_', ' ')})")
        lines.append("Downstream check: " + ("; ".join(down) if down else "none completed in this run") + ".")
        lines.append(f"Level: {LEVEL_WORDS.get(f['review']['level'], f['review']['level'])}. "
                     f"Change type: {', '.join(f.get('change_classes') or ['unclassified'])}. "
                     f"Freshness: {FRESHNESS_WORDS.get(f['review']['freshness']['status'], f['review']['freshness']['status'])}.")
        lines.append("")
        lines.append("Verify:")
        lines.append("")
        if sv.get("commit"):
            lines.append(f"- Commit: https://github.com/github/advisory-database/commit/{sv['commit']}")
        lines.append(f"- Before: {v['before_url']}" + (f" (captured, SHA-256 `{v['before_sha256']}`)" if v.get("before_sha256") else ""))
        lines.append(f"- After: {v['after_url']}" + (f" (captured, SHA-256 `{v['after_sha256']}`)" if v.get("after_sha256") else ""))
        if v["status"] == "confirmed":
            note = "every field in the pipeline's change list is present in the recomputed difference"
            if v["also_changed"]:
                note += f"; also changed, not normalized by the pipeline: {', '.join(label(p) for p in v['also_changed'])}"
        elif v["status"] == "mismatch":
            note = (f"MISMATCH: not found in the recomputed difference: {', '.join(v['unconfirmed'] + v['unmapped'])}")
        else:
            note = f"not verifiable: {v.get('problem')}"
        lines.append(f"- Check against the captured bytes: {note}.")
        lines.append("")
        lines.append("Not established: " + "; ".join(x.rstrip(".") for x in f.get("evidence_limits", [])[:3]) + ".")
        lines.append("")
        return lines, v
    # lineage differences and other types
    lines.append(f"### {n}. {f.get('identifier', '')} — {f.get('field', '')} differs between "
                 f"{f.get('upstream')} and {f.get('downstream')}")
    lines.append("")
    lines.append(f"`{f['id']}` · {f.get('upstream')} → {f.get('downstream')} {f.get('timing', '')}".rstrip())
    lines.append("")
    lines.append(f"- {f.get('upstream')}: `{short(f.get('upstream_value'))}` (since {when(f.get('upstream_adopted_at'))})")
    lines.append(f"- {f.get('downstream')}: `{short(f.get('downstream_value'))}` (version {when(f.get('downstream_version_at'))})")
    for u in f.get("urls", []):
        lines.append(f"- Source: {u}")
    lines.append(f"- Level: {LEVEL_WORDS.get(f['review']['level'], f['review']['level'])}. Documentation of this route: {f.get('documentation', 'n/a')}")
    lines.append("")
    return lines, None


def summarize_negatives(items):
    groups = {}
    for it in items:
        if it.get("kind") == "positive_control":
            continue
        groups.setdefault(it.get("kind", "other"), []).append(it)
    rows = []
    for kind, xs in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        ex = xs[0]
        example = ex.get("detail") or ex.get("target") or ex.get("query") or ex.get("identifier") or ""
        rows.append(f"- {kind.replace('_', ' ')}: {len(xs)}" + (f" (e.g. {short(str(example), 120)})" if example else ""))
    return rows


def render(r, run_dir=None):
    caps = Captures(run_dir) if run_dir else Captures("/nonexistent")
    c = r["categories"]
    w = r["window"]
    b = r["budgets"]
    new, cand, rep = c["new_current_findings"], c["candidate_findings"], c.get("previously_reported", [])
    lines = [f"# SIL run {r['run_id']}", ""]
    levels = {f["review"]["level"] for f in new + cand if f.get("review")}
    lines.append(f"**In short.** {len(new)} new finding(s) with a completed downstream check, {len(cand)} candidate(s) with a check "
                 f"still missing, and {len(rep)} repeat(s) of findings reported by an earlier run. "
                 + ("None is established information loss: each is a recorded difference between two dated versions of a public record. "
                    if levels <= {"observed_information_difference"} else "")
                 + "No decision, action or security outcome was observed. The pipeline reviewed its own output; nobody validated it independently.")
    lines += ["", "| | |", "|---|---|",
              f"| Arm | {r['arm']} |",
              f"| Window | {when(w['window_start_utc'])} to {when(w['reference_utc'])} (priority from {when(w['priority_start_utc'])}) |",
              f"| Stopped | {r['stop_reason'].replace('_', ' ')} after {r['rounds']} round(s); {b['actions_used']}/{b['actions_max']} actions, "
              f"{b['requests_used']}/{b['requests_max']} requests, {b['runtime_seconds']:.0f} s |",
              f"| Requests by host | " + ", ".join(f"{h} " + "/".join(f"{k} {v}" for k, v in st.items())
                                                for h, st in sorted((r.get("captures") or {}).get("hosts", {}).items())) + " |",
              f"| Carried from | {((r.get('carry') or {}).get('previous') or {}).get('previous_run') or 'no earlier run'} |", ""]
    lines += ["## How to verify this run", "",
              "1. Integrity: `python experiments/sil-reproduction/sil_verify.py <run-dir>` replays the append-only journal, checks that its "
              "head equals `result.json`, re-hashes every capture and recomputes every finding below from the captured bytes. It also "
              "re-renders this report and compares it byte for byte.",
              "2. Per finding: the commit link and the two raw file URLs show the same change on GitHub; the SHA-256 values identify the "
              "exact bytes this run read (files in `captures/`).",
              "3. Provenance: `result.json` traces each observation to its attempt, gap, seed and discovering search (`provenance`).", ""]
    verified = []
    for title, items in (("New findings", new), ("Candidates (a check is missing)", cand)):
        lines += [f"## {title}", ""]
        if not items:
            lines += ["None in this run.", ""]
        for i, f in enumerate(items, 1):
            block, v = finding_block(f, caps, i)
            lines += block
            if v:
                verified.append((f["id"], v["status"]))
    lines += ["## Seen in an earlier run", ""]
    if not rep:
        lines += ["None." if ((r.get("carry") or {}).get("previous") or {}).get("previous_run") else "No earlier run was given, so repeats cannot be detected.", ""]
    for f in rep:
        first = f.get("first_reported") or {}
        ident = f.get("identifier") or (f.get("event") or "").split(" ", 1)[0]
        lines.append(f"- {ident}: same change as `{first.get('id')}` in run {first.get('run')} "
                     f"(now {f.get('status_now', '').replace('_', ' ')})")
    if rep:
        lines.append("")
    lines += ["## Dossier findings re-checked", ""]
    rows = c["confirmed_prior_findings"] + c["nuanced_or_refuted_prior_findings"]
    lines += ["| Case | Statement | Result | Captured bytes |", "|---|---|---|---|"] if rows else ["None in this run."]
    for x in rows:
        ref = x.get("capture") or x.get("raw_sha256") or ", ".join(h[:16] for h in x.get("captures", [])) or ""
        lines.append(f"| {x['case']} | {x['register_claim']} | {x['status'].replace('_', ' ')} | `{ref if ',' in ref else ref[:16]}` |")
    not_done = [q for q in c["open_questions"] if q.get("category") == "reproduction_not_completed"]
    for q in not_done:
        lines.append(f"| {q['question'].split(':')[0].replace('Re-check ', '')} | {q['question'].split(': ', 1)[-1]} | not run: {q.get('detail')} | |")
    lines += ["", "## What did not work or was not reached", ""]
    lines += summarize_negatives(c["negative_results"]) or ["Nothing recorded."]
    lines += ["", "## Limitations", ""] + [f"- {x}" for x in dict.fromkeys(c["limitations"])]
    lines += ["", "## Also recorded (full lists in result.json)", "",
              f"- Open questions carried to the next run: {len(c['open_questions'])}",
              f"- Parties mentioned with an identifier (mentions, not dependencies): {len(c['new_parties_and_relations'])}",
              f"- SIL model change candidates: {len(c['model_change_candidates'])}",
              f"- Stale results rejected by the freshness rule: {len(c['rejected_stale'])}",
              f"- Executed tasks: {len(r['trace'])}", ""]
    if verified:
        bad = [i for i, s in verified if s != "confirmed"]
        lines.append(f"Recomputation from captured bytes: {len(verified) - len(bad)} of {len(verified)} revision findings confirmed"
                     + (f"; not confirmed: {', '.join(bad)}." if bad else "."))
        lines.append("")
    return "\n".join(lines)
