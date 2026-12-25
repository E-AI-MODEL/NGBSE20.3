"""Second reading of finished exports: what stands in the raw values, but not in the conclusions.

Reads exports of the three research lines (sil-explorer/report/v3 and sil-explorer/agent-trace/v1) and stays outside
them: each line keeps running by itself. No network, no model, no clock. All rules are general; no record is named here.

What comes out is a reading, never new evidence. Every row points to the values it rests on and carries one status:
  shown       both sides stand in the export and cannot both be read literally
  candidate   worth a check, with a named task or a reason why none exists
  explained   a difference that a source itself accounts for (a legitimate own assessment)
  agrees      the information was carried over (positive control)

    python sil_connect.py export.json [more.json] --out DIR [--previous DIR/follow-ups.json]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
for place in (str(HERE.parents[1]), str(HERE)):
    if place not in sys.path:
        sys.path.insert(0, place)

import sil_sources as S  # noqa: E402

REPORT, TRACE = "sil-explorer/report/v3", "sil-explorer/agent-trace/v1"
SCHEMA = "sil-connect/v1"
TASK_LIMIT, MAX_TRIES = 12, 3
LEVEL = {"low": 1, "medium": 2, "moderate": 2, "high": 3, "important": 3, "critical": 4}
PROSE = re.compile(r"/(?:blog/)?(?:vulnerabilit(?:y|ies)|security-(?:bulletins?|releases?)|security/vulnerabilities)/[\w-]", re.I)
STATUS_ORDER = {"shown": 0, "candidate": 1, "explained": 2, "agrees": 3}


def digest(*parts):
    return hashlib.sha256(json.dumps(parts, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def parsed(value):
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return None


# ------------------------------------------------------------------ reading values
def version(text):
    """A dotted version as numbers, a pre-release below its release. None for anything else."""
    m = re.fullmatch(r"v?(\d{1,9}(?:\.\d{1,9}){0,3})(?:-([0-9A-Za-z.-]+))?", str(text).strip())
    if not m:
        return None
    nums = tuple(int(x) for x in m[1].split("."))
    return nums + (0,) * (4 - len(nums)), 0 if m[2] else 1, m[2] or ""


def ranges(field, value):
    """{(product, from, before)} of one source, from the four formats the engine records. None when a part cannot be read."""
    doc, out = parsed(value), set()
    if not isinstance(doc, list):
        return None
    try:
        for row in doc:
            if field == "cna_affected":
                for v in map(json.loads, row[3]):
                    if v.get("status") != "affected" or not v.get("lessThan") or v["lessThan"] == "*":
                        return None
                    out.add((row[1].lower(), v["version"], v["lessThan"]))
                if not row[3]:
                    return None
            elif field == "affected":
                m = re.fullmatch(r"(?:>= ([^\s,]+), )?< ([^\s,]+)", row[2])
                if not m:
                    return None
                out.add((row[1].lower(), m[1] or "0", m[2]))
            elif field == "affected_events":
                ev = [json.loads(e) for e in row[2]]
                start, end = [e["introduced"] for e in ev if "introduced" in e], [e["fixed"] for e in ev if "fixed" in e]
                if len(start) != 1 or len(end) != 1:
                    return None
                out.add((row[1].lower(), start[0], end[0]))
            elif field == "vendor_affected" and isinstance(row, dict) and "product_version" in row:
                m = re.fullmatch(r"(\S+) <\s?(\S+)", row["product_version"])
                if not m:
                    return None
                out.add((row["product"]["name"].lower(), m[1], m[2]))
            else:
                return None
    except (KeyError, IndexError, TypeError, ValueError, AttributeError):
        return None
    if any(version(a) is None or version(b) is None for _, a, b in out):
        return None
    return out or None


def vector(value):
    if not re.match(r"CVSS:3\.[01]/", str(value)):
        return None
    parts = dict(p.split(":", 1) for p in str(value).split("/")[1:] if ":" in p)
    base = {k: parts.get(k) for k in ("AV", "AC", "PR", "UI", "S", "C", "I", "A")}
    return base if all(base.values()) else None


NOT_AFFECTED = re.compile(r"not (?:be )?(?:affected|vulnerable|contain)|unaffected|without the (?:affected|vulnerable) code", re.I)
MAJORS = re.compile(r"\b([A-Z][A-Za-z]{2,30})(?:\.js)? ((?:\d{1,3}(?:\.x)?(?:, | and |, and )?)+)(?=[\s.,;)]|$)")


def spared(text):
    """{(product word, major)} that a statement itself calls not affected. Each clause is read on its own."""
    out = set()
    for clause in re.split(r"(?<=[a-z)])[.;]\s|;\s|\n", text or ""):
        if NOT_AFFECTED.search(clause):
            for name, nums in MAJORS.findall(clause):
                out |= {(name.lower(), int(n)) for n in re.findall(r"\d+", nums)}
    return out


# ------------------------------------------------------------------ actors
WORKFLOW = re.compile(r"\[bot\]$|^github-actions$|\bgithub action\b", re.I)
PROGRAM = re.compile(r"\S+\.(?:pl|py|js|mjs|sh)\b|^@?[\w./-]+ v?\d+(?:\.\d+)+\S*$", re.I)
# Claude, Codex and the like: a product that can act by itself, or the model behind it. The difference is in the name only.
AGENT_NAME = re.compile(r"\b(Claude Code|Codex(?: CLI)?|GitHub Copilot(?: coding agent)?|Devin|Jules|Cursor Agent|OpenHands|Big Sleep|CodeMender|XBOW)\b")
MODEL_NAME = re.compile(r"\b(Claude(?: (?:Opus|Sonnet|Haiku|Fable|Mythos)(?: [\d.]+)?)?|GPT-\d[\w.-]*|Gemini(?: \d[\w.]*)?|Llama[- ]\d[\w.]*|Mistral)\b")
# Claude and Devin are also given names: without a sign of tooling, a bare one before a surname stays unknown.
TOOLING = re.compile(r"(?:\bwith|\busing|\bvia|\bby|\band|co-authored-by:|AI-Agent:)\s*$", re.I)
ORGANISATION = re.compile(r"\b(?:Inc|Ltd|GmbH|LLC|Foundation|Research|Labs?|Team|Security|University|Corporation|Project)\.?$")


def actors(text, *, account=None):
    """[(name, kind)]. Kinds: person, organisation, program, workflow, ai_model, ai_agent, unknown. A plain name is unknown."""
    if account:
        login = str(account.get("login"))
        if account.get("type") == "Bot" or WORKFLOW.search(login):
            return [(login, "workflow" if login.startswith("github-actions") or account.get("app") == "github-actions" else "program")]
        # GitHub's type "User" says how the account was made, not who types. Machine accounts are Users too.
        return [(login, "unknown" if account.get("type") != "Organization" else "organisation")]
    found, text = [], str(text).strip()
    if WORKFLOW.search(text):
        return [(text, "workflow")]
    for rx, kind in ((AGENT_NAME, "ai_agent"), (MODEL_NAME, "ai_model")):
        for m in rx.finditer(text):
            if any(m[0] in n for n, _ in found):
                continue
            bare = m[0] in {"Claude", "Devin", "Jules", "Gemini"}
            if bare and m[0] != text and (not TOOLING.search(text[:m.start()]) or re.match(r" [A-Z][a-z]+", text[m.end():])):
                continue                # a given name before a surname, or one without any sign of tooling
            found.append((m[0], "unknown" if bare and m[0] == text else kind))
    if not found and PROGRAM.search(text):
        return [(text, "program")]
    rest = text
    for n, _ in found:
        rest = rest.replace(n, "\0")
    for part in re.split(r"\0|\bin collaboration with\b|\bwith\b|\busing\b|\band\b|,", rest):
        part = part.strip(" .()")
        if len(part) > 1:
            found.append((part, "organisation" if ORGANISATION.search(part) else "unknown"))
    return found


# ------------------------------------------------------------------ the exports
class Reading:
    def __init__(self, docs):
        self.rows, self.tasks, self.alias, self.events = {}, {}, {}, []
        self.reports = [d for d in docs if d.get("schema") == REPORT]
        self.traces = [d for d in docs if d.get("schema") == TRACE]
        self.refused = [str(d.get("schema"))[:80] for d in docs if d.get("schema") not in {REPORT, TRACE}]
        self.ev = defaultdict(dict)      # (record, publisher, field) -> {version_at: evidence}; the same value read twice counts once
        for d in self.reports:
            for e in d.get("evidence") or []:
                if e.get("field") == "cve_id" and S.CVE.fullmatch(str(e.get("value"))):
                    self.alias[e["record"]] = e["value"]
        for d in self.reports:
            for e in d.get("evidence") or []:
                value = e.get("value_full")
                if value is None or e.get("recovery") not in {None, "complete"}:
                    continue
                house = str(e["publisher"]).split(" (")[0]
                self.ev[(self.alias.get(e["record"], e["record"]), house, e["field"])][str(e.get("version_at"))] = {**e, "value": value}
        self.records = sorted({k[0] for k in self.ev})
        for record in self.records:
            self.severity(record)
            self.versions(record)
            self.statement(record)
            self.advisories(record)
            self.primary_text(record)
        self.machine_state()
        self.trace_against_itself()
        self.between_lines()
        self.unread_history()
        self.relations()

    def newest(self, record, field):
        """{publisher: evidence} with the newest version of a field at each publisher."""
        return {pub: vs[max(vs)] for (rec, pub, f), vs in sorted(self.ev.items()) if rec == record and f == field}

    def row(self, kind, status, record, text, basis, task=None, why_no_task=None):
        rid = digest(kind, record, text)
        self.rows[rid] = {"id": rid, "kind": kind, "status": status, "record": record, "text": text,
                          "basis": [b if isinstance(b, dict) else {"claim": b} for b in basis], "task": task, "why_no_task": why_no_task if not task else None}
        return rid

    @staticmethod
    def ref(e):
        return {"evidence": e.get("ref"), "publisher": e.get("publisher"), "field": e.get("field"), "version_at": e.get("version_at"),
                "value_sha256": e.get("value_sha256"), "url": e.get("source_url")}

    def task(self, kind, target, reason, tier, route=None):
        """One concrete step for the engine. The tier says what the answer decides; there is no composite score."""
        tid = digest(kind, route, target)
        t = self.tasks.setdefault(tid, {"id": tid, "kind": kind, "route": route, "target": target, "reason": reason, "tier": tier, "answers": 0, "status": "open", "tries": 0})
        t["answers"], t["tier"] = t["answers"] + 1, min(t["tier"], tier)
        return tid

    # -------------------------------------------------------------- comparisons the runs left out
    def severity(self, record):
        words, vectors = self.newest(record, "severity"), self.newest(record, "cvss_v3_vector")
        for pub, e in self.newest(record, "scores").items():
            found = {json.dumps(v, sort_keys=True) for s in parsed(e["value"]) or [] if (v := vector(((s or {}).get("cvss_v3") or {}).get("vectorString")))}
            if len(found) == 1:
                vectors[pub] = {**e, "value": "CVSS:3.1/" + "/".join(f"{k}:{v}" for k, v in json.loads(found.pop()).items())}
        levels = {pub: LEVEL.get(str(e["value"]).lower()) for pub, e in words.items()}
        levels = {p: v for p, v in levels.items() if v}
        said = any(f.get("key") == "severity" and f.get("sources_agree") and self.about(d, record) for d in self.reports for f in d.get("key_facts") or [])
        if len(set(levels.values())) > 1 and said:
            self.row("conclusion_against_values", "shown", record, "The export says that the sources agree on the severity, while its own values are "
                     + ", ".join(f"{p}: {words[p]['value']}" for p in sorted(levels)) + ".", [self.ref(words[p]) for p in sorted(levels)],
                     why_no_task="The values are in the export already; the summary has to read them.")
        base = {p: v for p, e in vectors.items() if (v := vector(e["value"]))}
        groups = defaultdict(list)
        for p, v in base.items():
            groups[json.dumps(v, sort_keys=True)].append(p)
        if len(base) > 1 and len(groups) == 1:
            self.row("severity_carried", "agrees", record, f"{', '.join(sorted(base))} give the same CVSS base metrics.", [self.ref(vectors[p]) for p in sorted(base)])
        elif len(groups) > 1:
            ordinary = max(groups.values(), key=lambda g: (len(g), sorted(g)))
            for p in sorted(set(base) - set(ordinary)):
                off = [k for k in base[p] if base[p][k] != base[ordinary[0]][k]]
                note = self.newest(record, "notes").get(p)
                own = note and str(vectors[p]["value"]) in str(note["value"])
                self.row("own_assessment" if own else "severity_differs", "explained" if own else "candidate", record,
                         f"{p} scores {', '.join(f'{k}:{base[p][k]}' for k in off)} where {', '.join(sorted(ordinary))} give {', '.join(f'{k}:{base[ordinary[0]][k]}' for k in off)}"
                         + (". Its own statement gives the reason." if own else ". No reason was read."),
                         [self.ref(vectors[p]), self.ref(vectors[ordinary[0]])] + ([self.ref(note)] if own else []),
                         task=None if own else self.task("lookup", record, "dated change records that may explain another score", 2, "nvd-history"))
        for p in sorted(set(levels) - set(base)):
            if base and levels[p] != max(set(levels[q] for q in levels if q != p) or {levels[p]}):
                self.row("severity_without_reason", "candidate", record, f"{p} gives “{words[p]['value']}” without a score or a reason. It can be a first estimate or an own scale.",
                         [self.ref(words[p])], why_no_task="The publisher's page gives no reason that a known route can read; ask again when it changes.")

    @staticmethod
    def about(doc, record):
        return record in ((doc.get("scope") or {}).get("examined_records") or (doc.get("scope") or {}).get("identifiers") or [])

    def versions(self, record):
        found = {}
        for field in ("cna_affected", "affected", "affected_events", "vendor_affected"):
            for p, e in self.newest(record, field).items():
                if r := ranges(field, e["value"]):
                    found[p] = (e, {(a, b) for _, a, b in r})
        if len(found) < 2:
            return
        if len({frozenset(r) for _, r in found.values()}) == 1:
            self.row("range_carried", "agrees", record, f"{', '.join(sorted(found))} give the same affected range, each in its own format.", [self.ref(e) for e, _ in found.values()])
        else:
            self.row("range_differs", "candidate", record, "The affected ranges differ: " + "; ".join(f"{p}: " + ", ".join(f"{a} to before {b}" for a, b in sorted(r)) for p, (_, r) in sorted(found.items())) + ".",
                     [self.ref(e) for e, _ in found.values()], task=self.task("lookup", record, "which version of the CVE record had the other range", 1, "cve-history"))

    def statement(self, record):
        """A vendor's text against its own product table."""
        for p, note in self.newest(record, "notes").items():
            status, free = self.newest(record, "vendor_status").get(p), spared(note["value"])
            rows = parsed(status["value"]) if status else None
            if not free or not isinstance(rows, list):
                continue
            against, outside = [], []
            named = {n for _, n in free}
            for r in rows:
                m = re.match(r"(?:.*/)?([a-z]+?)(?:js)?-?:?(\d{1,3})(?![\d.])", str((r or {}).get("package_name", "")).lower())
                if not m or r.get("fix_state") not in {"Affected", "Will not fix", "Fix deferred"} or not any(name.startswith(m[1]) for name, _ in free):
                    continue
                (against if int(m[2]) in named else outside).append(f"{r['package_name']} in {r.get('product_name')} is “{r['fix_state']}”")
            if against:
                self.row("statement_against_status", "shown", record, f"{p} calls these release lines not affected in its text, while its product table says otherwise: {'; '.join(against)}.",
                         [self.ref(note), self.ref(status)], why_no_task="Only the publisher can say which one holds. The API gives no history of this table.")
            if outside:
                self.row("status_outside_text", "candidate", record, f"{p} keeps an open status for a line that its text does not mention: {'; '.join(outside)}. An earlier version of the CVE range can explain it.",
                         [self.ref(note), self.ref(status)], task=self.task("lookup", record, "did an earlier CVE range include this line", 1, "cve-history"))

    def advisories(self, record):
        """Vendor advisory numbers in each copy. A vendor's own API that lists fewer than the copies is worth a look."""
        sets = {}
        for field in ("vendor_affected", "references"):
            for p, e in self.newest(record, field).items():
                if ids := set(re.findall(r"\bRH[SBE]A-\d{4}:\d+", str(e["value"]))):
                    old = sets.get(p, (e, set()))
                    sets[p] = (e, old[1] | ids)
        if len(sets) < 2:
            return
        whole = set().union(*(i for _, i in sets.values()))
        short = {p: whole - i for p, (_, i) in sets.items() if whole - i}
        if not short:
            self.row("advisories_carried", "agrees", record, f"{', '.join(sorted(sets))} name the same {len(whole)} vendor advisories.", [self.ref(e) for e, _ in sets.values()])
        for p, missing in sorted(short.items()):
            self.row("advisories_missing", "candidate", record, f"{p} lists {len(whole) - len(missing)} of the {len(whole)} vendor advisories that the copies together name. Missing: {', '.join(sorted(missing))}. It can still be waiting for a refresh.",
                     [self.ref(e) for e, _ in sets.values()], why_no_task="No known route reads the vendor's own record again; run the same question later.")

    def primary_text(self, record):
        """A page of the maker that the records point to, and that no run read. Structured copies agree easily when all come from one record."""
        pages, seen = {}, {str(e.get("source_url")) for d in self.reports for e in d.get("evidence") or []}
        for p, e in self.newest(record, "references").items():
            for url in re.findall(r"https://[^\s\"]+", str(e["value"])):
                if PROSE.search(url) and url not in seen:
                    pages[url] = e
        for url, e in sorted(pages.items()):
            self.row("primary_text_not_read", "candidate", record, f"The records point to {url}. No run read it, so whether its release lines and mitigations all reached the structured copies is unknown.",
                     [self.ref(e)], why_no_task="The engine reads documents of reviewed hosts only; the owner decides whether this host may be added.")

    # -------------------------------------------------------------- state that a program kept
    def machine_state(self):
        fixed = defaultdict(set)
        for (rec, pub, field), vs in self.ev.items():
            for name, _, end in ranges(field, vs[max(vs)]["value"]) or [] if field in {"cna_affected", "affected", "affected_events"} else []:
                fixed[(name, version(end))].add((rec, pub))
        seen = {}
        for d in self.reports:
            for n in d.get("nuggets") or []:
                for st in S.machine_states(n.get("passage")):
                    seen.setdefault(digest(st["state"]), (st, n))
        for key, (st, n) in sorted(seen.items()):
            place = (n.get("places") or [{}])[0]
            basis = [{"publisher": place.get("publisher"), "url": place.get("url"), "sha256": place.get("sha256"), "state": key}]
            issue = re.fullmatch(r"https://github\.com/([\w.-]+/[\w.-]+)/issues/(\d+)", str(place.get("url")))
            hits = []
            for item, row in st["state"].items():
                if not isinstance(row, dict):
                    continue
                flags = {k: v for k, v in row.items() if "secur" in k.lower() and isinstance(v, bool)}
                fixes = [(k, v, recs) for k, v in row.items() if isinstance(v, str) and version(v)
                         for (name, end), recs in fixed.items() if end == version(v) and name == str(item).lower() and k.lower() not in {"pinned", "current", "installed"}]
                for flag, value in flags.items():
                    for k, v, recs in fixes:
                        hits.append((item, k, v, flag, value, recs))
            self.events.append({"actor": None, "actor_kind": "unknown", "action": "kept a machine-readable state", "used": None, "processing": None, "stored_state": st["label"],
                                "decision": [f"{i}: {f}={str(v).lower()}" for i, _, _, f, v, _ in hits] or None, "result": None, "next_actor": None, "source": basis[0]})
            follow = self.task("thread", f"{issue[1]}#{issue[2]}", "who read this state, and what was done with it", 0) if issue and hits else None
            for item, k, v, flag, value, recs in hits:
                cve = ", ".join(sorted({r for r, _ in recs}))
                if value is False:
                    self.row("security_signal_missed", "shown", cve, f"A program at {place.get('publisher')} kept {flag}=false for {item} {v}, while {', '.join(sorted({p for _, p in recs}))} give {v} as the first version without {cve}. "
                             "What anyone did with that is not established.", basis, task=follow)
                else:
                    self.row("security_signal_carried", "agrees", cve, f"A program at {place.get('publisher')} kept {flag}=true for {item} {v}, the version that ends {cve}.", basis)
            if not hits:
                self.row("state_without_link", "explained", None, f"Encoded state at {place.get('publisher')} was read as data and matches no security value in these exports.", basis)

    # -------------------------------------------------------------- the trace, and what the lines can tell each other
    def trace_against_itself(self):
        for t in self.traces:
            named = []
            for step in t.get("steps") or []:
                for f in step.get("facts") or []:
                    if f["field"] not in {"credit", "program", "writer"} or f["value"] == "not named":
                        continue
                    who = actors(re.sub(r": \d+$", "", re.sub(r", (?:part|record) of .+$", "", f["value"])))
                    for name, kind in who:
                        if step["id"] != (t["steps"][0] or {}).get("id") or f["field"] != "program":
                            self.events.append({"actor": name, "actor_kind": kind, "action": f["label"] if f["field"] == "credit" else step["headline"], "used": None, "processing": None,
                                                "stored_state": None, "decision": None, "result": None, "next_actor": None,
                                                "source": {"observation": f["observation"], "url": step.get("url"), "at": step.get("at")}})
                    named += [(name, kind, f) for name, kind in who if kind in {"ai_model", "ai_agent"}]
            denied = [s for s in t.get("steps") or [] if "No agent is named" in str(s.get("note"))] or [q for q in t.get("questions") or [] if "No agent is named" in str(q.get("why"))]
            if named and denied:
                record = next((r for s in t["steps"] for r in S.identifiers(s["headline"]) if S.CVE.fullmatch(r)), None)
                self.row("conclusion_against_values", "shown", record, "The trace says that no agent is named, while its own values name " + ", ".join(sorted({f"{n} ({f['label']})" for n, _, f in named}))
                         + ". A name in a credit is an attribution by the source; which action it took is not established.", [{"observation": f["observation"], "value": f["value"]} for _, _, f in named],
                         why_no_task="The value is in the export already. What was done can only come from the party that gives the credit.")

    def between_lines(self):
        """A chain that calls a party unnamed, and a trace that names the program of that same party."""
        programs = defaultdict(set)
        for t in self.traces:
            for s in t.get("steps") or []:
                facts = {f["field"]: f for f in s.get("facts") or []}
                if s["stage"] == "action" and {"party", "program"} <= set(facts) and facts["program"]["value"] != "not named":
                    programs[facts["party"]["value"]].add((facts["program"]["value"], facts["program"]["observation"]))
        for d in self.reports:
            for c in d.get("chains") or []:
                if "ordinary route" in str(c.get("missing")):
                    continue
                for s in c.get("stations") or []:
                    party = str(s.get("publisher")).split(", in the CVE record")[0]
                    if s.get("function") == "N07" and party in programs:
                        record = s.get("record")
                        self.row("party_known_elsewhere", "candidate", record, f"The chain leaves open who “{party}” is. In an Agent Trace the part of the same party was written with "
                                 f"{', '.join(sorted(p for p, _ in programs[party]))}. That points to an automatic step; for this record it is not shown.",
                                 [{"observation": o} for _, o in sorted(programs[party])] + [{"observation": s.get("observation"), "url": s.get("url")}],
                                 task=self.task("lookup", record, "which program wrote this part of the record", 2, "cve") if S.CVE.fullmatch(str(record)) else None)

    def unread_history(self):
        """The trace counts the versions of the record; the report says how many it read."""
        for t in self.traces:
            for i in t.get("inputs") or []:
                m = re.search(r"/(CVE-\d{4}-\d{4,7})\.json$", str(i.get("url")))
                if not m or not isinstance(i.get("entries"), int):
                    continue
                read = {v for (rec, pub, f), vs in self.ev.items() if rec == m[1] and pub == "CVE Program" and f == "cna_affected" for v in vs}
                if self.reports and any(self.about(d, m[1]) for d in self.reports) and len(read) < i["entries"]:
                    self.row("versions_not_compared", "candidate", m[1], f"The list of this CVE record holds {i['entries']} versions; the exports hold the affected range of {len(read)}. An earlier correction of the range would not show.",
                             [{"url": i["url"], "sha256": i.get("sha256")}], task=self.task("lookup", m[1], "did the publisher change its own first version", 1, "cve-history"))

    def relations(self):
        """Open questions on parties: one step per issue that was read, however many records that issue names."""
        for d in self.reports:
            for g in (d.get("review") or {}).get("gatekeeper") or []:
                if g.get("gaps") and not g.get("tasks") and str(g.get("decision")).startswith("review_question"):
                    self.row("question_without_step", "candidate", None, f"Round {g['round']} of {d.get('title')}: {g['gaps']} questions of the kind {g['gap_type']} got no step.",
                             [{"decision": g["decision"]}], why_no_task="The export does not name the issue behind each question, so the step belongs to the engine itself.")

    # -------------------------------------------------------------- result
    def result(self, previous=None):
        done, stop = {t["id"]: t for t in (previous or {}).get("tasks") or [] if isinstance(t, dict) and t.get("id")}, []
        tasks = []
        for t in sorted(self.tasks.values(), key=lambda t: (t["tier"], -t["answers"], t["id"])):
            old = done.pop(t["id"], None)
            if old:
                t["tries"] = min(int(old.get("tries") or 0) + 1, MAX_TRIES)
                if t["tries"] >= MAX_TRIES:
                    t["status"], t["stopped"] = "stopped", f"asked {MAX_TRIES} times and the question is still open"
            if t["status"] == "open" and sum(1 for x in tasks if x["status"] == "open") >= TASK_LIMIT:
                t["status"], t["stopped"] = "deferred", f"at most {TASK_LIMIT} tasks per run"
            tasks.append(t)
        for t in done.values():
            tasks.append({**t, "status": "closed", "stopped": "the question no longer follows from the exports"} if t.get("status") != "closed" else t)
        rows = sorted(self.rows.values(), key=lambda r: (STATUS_ORDER[r["status"]], r["kind"], r["id"]))
        if not any(t["status"] == "open" for t in tasks):
            stop.append("no task with a known route is left")
        out = {"schema": SCHEMA, "read": {"reports": [d.get("title") for d in self.reports], "traces": len(self.traces), "refused": self.refused},
               "rows": rows, "events": self.events, "tasks": tasks, "stop": stop,
               "limits": ["A reading of exports, not new evidence. It says nothing about sources that were not in them.", "No loss, decision or action is established here."]}
        return {**out, "sha256": hashlib.sha256(json.dumps(out, sort_keys=True, ensure_ascii=False).encode()).hexdigest()}


def text_report(r):
    cell = lambda v: re.sub(r"[\r\n]+", " ", str(v)).replace("<", "&lt;")
    lines = ["# Second reading of the exports", "", *[f"- {x}" for x in r["limits"]], ""]
    for status in STATUS_ORDER:
        rows = [x for x in r["rows"] if x["status"] == status]
        lines += [f"## {status} ({len(rows)})", ""] + [f"- **{x['kind']}** {x['record'] or ''}: {cell(x['text'])}" + (f" Next: task {x['task']}." if x["task"] else f" No task: {x['why_no_task']}" if x["why_no_task"] else "") for x in rows] + [""]
    lines += ["## Tasks", ""] + [f"- {t['id']} {t['status']}: {t['kind']} {t['route'] or ''} {cell(t['target'])}, {cell(t['reason'])}" + (f" ({t['stopped']})" if t.get("stopped") else "") for t in r["tasks"]]
    return "\n".join(lines) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    p.add_argument("exports", nargs="+")
    p.add_argument("--out", required=True)
    p.add_argument("--previous", help="follow-ups.json of the reading before this one")
    a = p.parse_args(argv)
    docs = [json.loads(Path(f).read_text(encoding="utf-8")) for f in a.exports]
    r = Reading([d for d in docs if isinstance(d, dict)]).result(json.loads(Path(a.previous).read_text(encoding="utf-8")) if a.previous else None)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "reading.json").write_text(json.dumps(r, indent=1, ensure_ascii=False), encoding="utf-8")
    (out / "reading.md").write_text(text_report(r), encoding="utf-8")
    (out / "follow-ups.json").write_text(json.dumps({"schema": SCHEMA + "/follow-ups", "tasks": r["tasks"]}, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"rows": {s: sum(1 for x in r["rows"] if x["status"] == s) for s in STATUS_ORDER}, "open_tasks": sum(1 for t in r["tasks"] if t["status"] == "open"), "refused": r["read"]["refused"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
