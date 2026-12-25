"""Readable, verifiable SIL run reports.

The report is derived only from result.json and the captured bytes in captures/. For every
advisory revision the before/after difference is recomputed here from the two captured file
versions; the pipeline's own change list is then checked against that recomputation. A reader
can repeat each step: every finding names the commit, both raw file URLs and the SHA-256 of
the captured bytes.
"""
from __future__ import annotations

RENDERER_VERSION = 3  # recorded in result.json; sil_verify re-renders with the version a run used

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path

from sil_meaning import SAYS
from sil_sources import cve5_ssvc, stated_dates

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
         "database_specific.github_reviewed_at": "GitHub review date",
         "dueDate": "Remediation due date", "dateAdded": "Date added", "requiredAction": "Required action",
         "knownRansomwareCampaignUse": "Known ransomware campaign use", "vulnerabilityName": "Vulnerability name",
         "shortDescription": "Short description", "notes": "Notes", "vendorProject": "Vendor", "product": "Product",
         "cwes": "CWE IDs", "listed": "Listed in the catalog", "forensicTriage": "Forensic triage", "state": "Record state", "assigner": "Assigning CNA",
         "descriptions": "Description", "metrics": "CVSS vectors", "problemTypes": "Problem types",
         "cna.dateUpdated": "CNA update time", "datePublished": "Published"}
KEV_PATHS = {"due_date": "dueDate", "date_added": "dateAdded", "required_action": "requiredAction",
             "vulnerability_name": "vulnerabilityName", "ransomware_use": "knownRansomwareCampaignUse", "notes": "notes",
             "short_description": "shortDescription", "vendor_project": "vendorProject", "product": "product",
             "cwes": "cwes", "listed": "listed", "forensic_triage": "forensicTriage"}
CVE5_PATHS = {"cna_affected": lambda p: p.startswith("affected["),
              "cna_default_status": lambda p: p.startswith("affected["), "adp_ssvc": lambda p: p == "ssvc",
              "state": lambda p: p == "state",
              "assigner": lambda p: p == "assigner", "cna_cvssv3_1_vector": lambda p: p == "metrics",
              "cna_cvssv3_0_vector": lambda p: p == "metrics", "cna_cvssv4_0_vector": lambda p: p == "metrics"}
PUBLISHER = {"advisory-db-git": "GitHub Advisory Database", "kev-git": "CISA KEV catalog (cisagov/kev-data mirror)",
             "cvelist-git": "CVE Program record (CVEProject/cvelistV5)"}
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


def flatten_kev(record):
    if record is None:
        return {"listed": False}
    out = {"listed": True}
    for k, v in record.items():
        if k == "cveID" or v in (None, ""):
            continue
        out[k] = sorted(map(str, v)) if isinstance(v, list) else v
    return out


def flatten_cve5(doc):
    meta = (doc or {}).get("cveMetadata") or {}
    cna = ((doc or {}).get("containers") or {}).get("cna") or {}
    out = {"state": meta.get("state"), "assigner": meta.get("assignerShortName"), "datePublished": meta.get("datePublished"),
           "cna.dateUpdated": (cna.get("providerMetadata") or {}).get("dateUpdated")}
    entries = [a for a in cna.get("affected") or [] if isinstance(a, dict)]
    names = [f"{a.get('vendor', '?')}/{a.get('product') or a.get('packageName') or '?'}" for a in entries]
    # Two packages of one product are two entries. Under one name the last one hid the others, and a change in them was not seen.
    full = [f"{n}, {a.get('packageName') or '?'}" if names.count(n) > 1 else n for n, a in zip(names, entries)]
    for i, (a, name) in enumerate(zip(entries, full)):
        base = f"affected[{name}{f' #{full[:i].count(name) + 1}' if full.count(name) > 1 else ''}]"
        out[base] = sorted(" ".join(f"{k} {v}" for k, v in sorted(ver.items()) if not isinstance(v, (list, dict)))
                           for ver in a.get("versions") or [] if isinstance(ver, dict))
        if a.get("defaultStatus"):
            out[base + ".defaultStatus"] = a["defaultStatus"]
    out["ssvc"] = [f"{name}: " + ", ".join(f"{k} {v}" for k, v in points) for name, points in cve5_ssvc(doc or {})]
    out["references"] = sorted(r.get("url", "") for r in cna.get("references") or [] if isinstance(r, dict))
    out["metrics"] = sorted(m[k]["vectorString"] for m in cna.get("metrics") or [] if isinstance(m, dict)
                            for k in m if isinstance(m.get(k), dict) and m[k].get("vectorString"))
    out["descriptions"] = " ".join(d.get("value", "") for d in cna.get("descriptions") or [] if isinstance(d, dict) and d.get("lang", "en").startswith("en"))
    out["problemTypes"] = sorted(d.get("cweId") or d.get("description", "") for p in cna.get("problemTypes") or [] if isinstance(p, dict)
                                 for d in p.get("descriptions") or [] if isinstance(d, dict))
    return {k: v for k, v in out.items() if v not in (None, "", [])}


def diff_flat(a, b):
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

    def load_sha(self, sha_):
        """Parsed JSON of a capture named by its SHA-256 (re-hashed on read)."""
        if not sha_:
            return None, None, "no capture recorded"
        blob = self.dir / f"{sha_}.bin"
        if not blob.is_file():
            return sha_, None, "capture file missing"
        data = blob.read_bytes()
        if hashlib.sha256(data).hexdigest() != sha_:
            return sha_, None, "capture hash mismatch"
        try:
            return sha_, json.loads(data), None
        except ValueError:
            return sha_, None, "capture is not JSON"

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


def commit_link(raw_url, sha_):
    parts = (raw_url or "").split("/")
    if len(parts) > 4 and parts[2] == "raw.githubusercontent.com":
        return f"https://github.com/{parts[3]}/{parts[4]}/commit/{sha_}"
    return None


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
    channel = f.get("channel", "advisory-db-git")
    if channel == "kev-git":
        pick = lambda doc: next((v for v in (doc or {}).get("vulnerabilities") or [] if isinstance(v, dict) and v.get("cveID") == f["identifier"]), None)
        rows = diff_flat(flatten_kev(pick(doc_a)), flatten_kev(pick(doc_b)))
        paths = {k: (lambda p, t=v: p == t) for k, v in KEV_PATHS.items()}
    elif channel == "cvelist-git":
        rows = diff_flat(flatten_cve5(doc_a), flatten_cve5(doc_b))
        paths = CVE5_PATHS
    else:
        rows = diff(doc_a, doc_b)
        paths = FIELD_PATHS
    claimed = sorted((f.get("observed_change") or {}).keys())
    confirmed, unconfirmed, unmapped = [], [], []
    for field in claimed:
        pred = paths.get(field)
        if pred is None:
            unmapped.append(field)
        elif any(pred(r["path"]) for r in rows):
            confirmed.append(field)
        else:
            unconfirmed.append(field)
    covered = {r["path"] for r in rows if any(paths[c](r["path"]) for c in confirmed)}
    issues = []
    for m in f.get("downstream_issues") or []:
        if not m.get("value_checked"):
            continue
        sha_i, doc_i, err_i = caps.load_sha(m.get("capture"))
        if err_i:
            issues.append({"url": m["url"], "status": "not_verifiable", "problem": err_i})
            continue
        text = (doc_i.get("title") or "") + "\n" + (doc_i.get("body") or "")
        dates = stated_dates(text)
        recomputed = {"shows_old": m["old_value"] in dates, "shows_new": m["new_value"] in dates, "state": doc_i.get("state")}
        same = all(recomputed[k] == m[k] for k in recomputed)
        issues.append({"url": m["url"], "status": "confirmed" if same else "mismatch", **recomputed})
    bad_issue = any(i["status"] != "confirmed" for i in issues)
    out.update(rows=rows, claimed=claimed, confirmed=confirmed, unconfirmed=unconfirmed, unmapped=unmapped,
               also_changed=[r["path"] for r in rows if r["path"] not in covered], issues=issues,
               status="confirmed" if claimed and not unconfirmed and not unmapped and not bad_issue else "mismatch")
    return out


def origins(f):
    return [f"Possible origin: {x['record']} gained the same reference(s) {when(x['version_at'])} (container {', '.join(x['containers']) or 'unknown'}): "
            f"{', '.join(x['added'])}. Transfer not established. {x['url']}" for x in f.get("explanations") or []]


def finding_block(f, caps, n):
    lines = []
    if f.get("type") == "source_revision_with_propagation_check":
        ident = f.get("identifier") or f["event"].split(" ", 1)[0]
        sv = f["source_versions"]
        lines.append(f"### {n}. {ident} — record changed {when(f.get('event_date'))}")
        lines.append("")
        lines.append(f"`{f['id']}` · {PUBLISHER.get(f.get('channel', 'advisory-db-git'))} · commit `{(sv.get('previous_commit') or '?')[:10]}` → "
                     f"`{(sv.get('commit') or '?')[:10]}` · published {when(f.get('published_at'))}")
        lines.append("")
        v = recompute(f, caps)
        if v.get("rows"):
            lines.append("What changed (recomputed from the two captured file versions):")
            lines.append("")
            removal = next((r for r in v["rows"] if r["path"] == "listed" and r.get("before") is True and r.get("after") is False), None)
            if removal:
                lines.append(f"- {describe(removal)}: the entry was removed; its previous values are in the before file.")
            else:
                lines += [f"- {describe(r)}" for r in v["rows"]]
        else:
            lines.append(f"What changed (pipeline record; recomputation not possible: {v.get('problem')}): "
                         + "; ".join(sorted((f.get("observed_change") or {}).keys())))
        lines.append("")
        controls, related = f.get("positive_controls") or [], f.get("downstream") or []
        down = []
        if controls:
            down.append(f"{len(controls)} field comparison(s) with downstream copies agree with the source")
        for d in related:
            down.append(f"{d['upstream']} → {d['downstream']} differs on {d['field']} ({d['timing'].replace('_', ' ')})")
        fu = f.get("nvd_followup")
        if fu:
            down.append(f"NVD CPE change after the CNA revision: {when(fu['nvd_cpe_event_at'])} ({fu['lag_days']} days later)"
                        if fu.get("nvd_cpe_event_at") else f"NVD: {fu['summary']}")
        lines.append("Downstream check: " + ("; ".join(down) if down else "none completed in this run") + ".")
        lines += origins(f)
        for m in f.get("downstream_issues") or []:
            if m.get("value_checked"):
                shown = ("shows the former value " + m["old_value"] if m["shows_old"] and not m["shows_new"] else
                         "shows the new value " + m["new_value"] if m["shows_new"] and not m["shows_old"] else
                         "shows both values" if m["shows_old"] else "shows neither value")
                note = (" — earlier alert still showing the former value" if m.get("persistence_candidate") else
                        " — opened after the revision, yet shows the former value" if m.get("stale_after_revision") else "")
                lines.append(f"- Issue {m['repo']}#{m['number']} ({m['state']}, opened {when(m['created_at'])}): {shown}{note}. {m['url']}")
            else:
                lines.append(f"- Issue {m['repo']}#{m['number']} ({m['state']}, opened {when(m['created_at'])}) names this record. {m['url']}")
        lines.append(f"Level: {LEVEL_WORDS.get(f['review']['level'], f['review']['level'])}. "
                     f"Change type: {', '.join(f.get('change_classes') or ['unclassified'])}. "
                     f"Freshness: {FRESHNESS_WORDS.get(f['review']['freshness']['status'], f['review']['freshness']['status'])}.")
        lines.append("")
        lines.append("Verify:")
        lines.append("")
        link = commit_link(f["source_urls"][0], sv.get("commit")) if sv.get("commit") else None
        if link:
            lines.append(f"- Commit: {link}")
        if fu and fu.get("url"):
            lines.append(f"- NVD change history: {fu['url']} (captured, SHA-256 `{fu.get('capture')}`)")
        lines.append(f"- Before: {v['before_url']}" + (f" (captured, SHA-256 `{v['before_sha256']}`)" if v.get("before_sha256") else ""))
        lines.append(f"- After: {v['after_url']}" + (f" (captured, SHA-256 `{v['after_sha256']}`)" if v.get("after_sha256") else ""))
        if v["status"] == "confirmed":
            note = "every field in the pipeline's change list is present in the recomputed difference"
            if v.get("issues"):
                note += f"; {len(v['issues'])} issue value check(s) recomputed from the captured issue text"
            if v["also_changed"]:
                note += f"; also changed, not normalized by the pipeline: {', '.join(label(p) for p in v['also_changed'])}"
        elif v["status"] == "mismatch":
            note = (f"MISMATCH: not found in the recomputed difference: {', '.join(v['unconfirmed'] + v['unmapped'])}"
                    if v["unconfirmed"] or v["unmapped"] else
                    "MISMATCH in a downstream issue check: " + ", ".join(i["url"] for i in v.get("issues", []) if i["status"] != "confirmed"))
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


def cell(value, most=120):
    """Text of others inside a table: one line, no table marks."""
    return re.sub(r"[|`\s]+", " ", str(value))[:most]


def says(kind, versions):
    """One statement about versions, with the versions that carry it."""
    return SAYS[kind] + (f" ({cell(', '.join(versions))})" if versions else "")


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
    if r.get("kev_pairs"):
        lines += ["## CISA KEV versions compared", "",
                  "Consecutive versions of the catalog in the `cisagov/kev-data` mirror, compared entry by entry.", "",
                  "| From → to (commit) | Date | Entries | Added | Removed | Revised | Whitespace only |", "|---|---|---|---|---|---|---|"]
        for p in r["kev_pairs"]:
            lines.append(f"| `{p['from'][:10]}` → `{p['to'][:10]}` | {when(p.get('to_date'))} | {p['count_before']} → {p['count_after']} | "
                         f"{len(p['added'])} | {len(p['removed'])} | {len(p['changed'])} | {len(p['whitespace_only'])} |")
        lines.append("")
    if p := r.get("publications"):
        lines += ["## Published in the CVE list during the window", "",
                  (f"The list of new records could not be read in full ({p['list_problem'].replace('_', ' ')}). The counts below are not an absence. " if p.get("list_problem") else "")
                  + (f"{p['refused_commits']} commit(s) were asked for and did not answer. " if p.get("refused_commits") else "")
                  + f"{p['listed_records']} new record(s) in {p['listed_commits']} commit(s){', or more' if p['list_cut_off'] else ''}. Read: {p['read_records']} record(s) from {p['read_commits']} commit(s), "
                  f"in {len(p['publications'])} publication(s). What was not read is not judged.", "",
                  "Looked at further, by facts that the author states: its own product, critical over the network without a login, number of records, date. That is an order, not a claim about urgency.", "",
                  "| Author | Publication | Records | Highest score given | First commit |", "|---|---|---|---|---|"]
        by_id = {x["id"]: x for x in p["publications"]}
        for x in (by_id[i] for i in p["followed"]):
            lines.append(f"| {cell(x['assigner'])} | {cell(x['address'] or x['lead'])} | {len(x['records'])}, looked at: {x['lead']} | {x['score']} | {when(x['first_at'])} |")
        lines.append("")
    if r.get("meaning"):
        lines += ["## What records said about their versions", "",
                  "Read by the rules of the CVE Record Format: a version that is not listed has the default status. Only versions that say something else than the one before are shown.", ""]
        for row in r["meaning"]:
            lines += [f"### {row['record']}", "", "| Version of | State | What it says |", "|---|---|---|"]
            for s in row["steps"]:
                told = "; ".join(f"{cell(p['name'])}: " + " and ".join(says(*x) for x in p["says"]) for p in s["says"][:8]) or "no product"
                lines.append(f"| {when(s['at'])} | {cell(s['state'])} | {told}{'; and more' if len(s['says']) > 8 else ''} |")
            lines += [""] + [f"From {when(a)} {'to ' + when(b) if b else 'on'} at least one package counted as affected without a version to compare with." for a, b in row["without_version"]] + ([""] if row["without_version"] else [])
    lines += ["## Seen in an earlier run", ""]
    if not rep:
        lines += ["None." if ((r.get("carry") or {}).get("previous") or {}).get("previous_run") else "No earlier run was given, so repeats cannot be detected.", ""]
    for f in rep:
        first = f.get("first_reported") or {}
        ident = f.get("identifier") or (f.get("event") or "").split(" ", 1)[0]
        lines.append(f"- {ident}: same change as `{first.get('id')}` in run {first.get('run')} "
                     f"(now {f.get('status_now', '').replace('_', ' ')})")
        lines += ["  " + x for x in origins(f)]
    if rep:
        lines.append("")
    if r.get("carried_explanations"):
        lines += ["Earlier changes, not seen again in this run, for which a carried question found a possible origin:", ""]
        for f in r["carried_explanations"]:
            lines.append(f"- {f['identifier']}, version of {when(f['version_at'])}")
            lines += ["  " + x for x in origins(f)]
        lines.append("")
    lines += ["## Dossier findings re-checked", ""]
    rows = c["confirmed_prior_findings"] + c["nuanced_or_refuted_prior_findings"]
    lines += ["| Case | Statement | Result | Captured bytes |", "|---|---|---|---|"] if rows else ["None in this run."]
    for x in rows:
        ref = x.get("capture") or x.get("raw_sha256") or ", ".join(h[:16] for h in x.get("captures", []) if h) or ""
        lines.append(f"| {x['case']} | {x['register_claim']} | {x['status'].replace('_', ' ')} | `{ref if ',' in ref else ref[:16]}` |")
    not_done = [q for q in c["open_questions"] if q.get("category") == "reproduction_not_completed"]
    for q in not_done:
        lines.append(f"| {q['question'].split(':')[0].replace('Re-check ', '')} | {q['question'].split(': ', 1)[-1]} | not run: {q.get('detail')} | |")
    metadata = r.get("source_metadata_observations", []) + r.get("release_metadata_evidence", []) + r.get("archive_metadata_evidence", [])
    if metadata:
        lines += ["", "## Published advisory and release metadata", "",
                  "Source dates and references, not proof of propagation or information loss. Package release events do not establish registry-response version dates.", "",
                  "| Record | Field | Recorded value | Source |", "|---|---|---|---|"]
        for row in metadata:
            lines.append(f"| {row['record']} | {row['field']} | {row['value']} | {row['source_reference']} |")
        lines.append("Exact field-observation or document IDs and capture locators are available in result.json.")
    coverage = r.get("discovery_coverage")
    if coverage and (coverage["incomplete_searches"] or coverage["unsearched_providers"]):
        lines += ["", "## Search coverage", "",
                  f"Incomplete searches: {len(coverage['incomplete_searches'])}; "
                  f"configured indexes not attempted: {len(coverage['unsearched_providers'])}.",
                  "See result.json for the status and identifier of each incomplete search. "
                  "No search result is evidence of absence."]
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
