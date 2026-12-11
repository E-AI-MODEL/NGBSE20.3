"""Equal-cap development evaluation of the existing engine.

Four strategies; synthetic independent-of-runtime oracle. The fixed two-pass
comparator uses two journals, with already attempted exact references
excluded from the second index response; it does not use gap-derived queries.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import math
import re
import tempfile
import time
from pathlib import Path

from ngbse.discovery import SearchResult
from ngbse.discovery_adapters import datacite_metadata
from ngbse.ledger import Ledger
from ngbse.orchestrator import execute, Policy, report
from ngbse.public_transport import Download, download_open_document
from .dev_v1 import cases, frozen, VERSION

ARMS = ("plain", "structured", "fixed", "productive")
CAP = 6
HITS = 5
FIXED_EXPANSION = " schema method documentation version history"


def tokens(text):
    return set(re.findall(r"[a-z0-9_]+", text.lower()))


class Index:
    """One reproducible lexical index. No query-specific answer branches."""
    def __init__(self, sources, ranker="set_overlap"):
        self.rows = {s["url"]: dict(s) for s in sources}
        self.calls = []
        if ranker not in {"set_overlap", "bm25"}:
            raise ValueError("Unknown frozen ranker")
        self.ranker = ranker
        self.term_counts = {url: Counter(re.findall(r"[a-z0-9_]+",
                            (row["title"] + " " + row["index"]).lower())) for url, row in self.rows.items()}
        self.lengths = {url: sum(c.values()) for url, c in self.term_counts.items()}
        self.avg_length = sum(self.lengths.values()) / max(1, len(self.lengths))

    def bm25(self, url, words):
        # Standard BM25, fixed conventional constants; no relevance labels.
        counts = self.term_counts[url]
        score = 0.0
        for word in sorted(words):
            tf = counts.get(word, 0)
            if not tf:
                continue
            df = sum(word in c for c in self.term_counts.values())
            idf = math.log(1 + (len(self.rows) - df + 0.5) / (df + 0.5))
            norm = 1.2 * (0.25 + 0.75 * self.lengths[url] / max(1, self.avg_length))
            score += idf * tf * 2.2 / (tf + norm)
        return score

    def search(self, query, limit, excluded=()):
        words = tokens(query)
        excluded = set(excluded)
        scored = []
        for url, row in self.rows.items():
            if url in excluded:
                continue
            score = (self.bm25(url, words) if self.ranker == "bm25" else
                     2 * len(words & tokens(row["title"])) + len(words & tokens(row["index"])))
            if score:
                scored.append((-score, url, row["title"]))
        hits = [{"url": url, "title": title} for _, url, title in sorted(scored)[:limit]]
        self.calls.append({"query": query, "hits": len(hits)})
        return SearchResult("observed" if hits else "no_result", hits)

    def download(self, endpoint):
        row = self.rows.get(endpoint.reference)
        if row is None:
            return Download("unreachable")
        if row["status"] != "observed":
            return Download(row["status"])
        return Download("observed", row["body"].encode(), row["mime"])


def capture_rows(reports):
    captured = []
    for r in reports:
        for doc in r.get("documents", {}).values():
            captured.append({"url": r["sources"][doc["source_id"]]["reference"],
                             "sha256": doc["raw_sha256"], "bytes": doc["raw_size"]})
    return captured


def attempt_refs(reports):
    return {r["sources"][a["source_id"]]["reference"]
            for r in reports for a in r["attempts"].values()}


def surfaced_changes(reports):
    changes = []
    for r in reports:
        for comparison in r.get("structured", {}).get("comparisons", []):
            before = r["sources"][r["documents"][comparison["before_document"]]["source_id"]]["reference"]
            after = r["sources"][r["documents"][comparison["after_document"]]["source_id"]]["reference"]
            for c in comparison["changes"]:
                # Do not reward self-referential version metadata changes.
                if not ((c["before_locator"] or "").startswith("/records/") or
                        (c["after_locator"] or "").startswith("/records/")):
                    continue
                changes.append({"before": before, "after": after,
                                "before_locator": c["before_locator"], "after_locator": c["after_locator"],
                                "field": c["field"], "old": c["before"].get("value"), "new": c["after"].get("value")})
    return changes


def run_arm(root, question, arm, search, download, *, provider="fixture-index", cap=CAP, hits=HITS):
    reports, trace = [], []
    def stage(query, allowance, *, structured, productive=False, excluded=()):
        journal = Ledger.create(root / (str(len(reports)) + ".sqlite"))
        def adapter(q, limit):
            result = search(q, limit, excluded)
            trace.append({"kind": "search", "query": q, "status": result.status, "hits": len(result.hits)})
            return result
        def transport(endpoint):
            result = download(endpoint)
            trace.append({"kind": "retrieve", "url": endpoint.reference, "status": result.status})
            return result
        result = execute(journal, query, scope="Public or fictional benchmark source material",
                         providers={provider: adapter}, open_discovery=True,
                         structured_research=structured, productive_research=productive,
                         open_transport=transport,
                         policy=Policy(max_actions=allowance, max_rounds=2 if productive else 1,
                                       hits_per_search=hits))
        if report(Ledger(journal.path)) != result:
            raise AssertionError("Journal replay changed report")
        reports.append(result)
    t = time.perf_counter()
    if arm == "fixed":
        stage(question, cap - 2, structured=True)
        left = cap - sum(r["actions"] for r in reports)
        if left >= 2:
            stage(question + FIXED_EXPANSION, left, structured=True, excluded=attempt_refs(reports))
    elif arm in {"plain", "structured", "productive"}:
        stage(question, cap, structured=arm != "plain", productive=arm == "productive")
    else:
        raise ValueError("Unknown strategy")
    elapsed = time.perf_counter() - t
    count = sum(r["actions"] for r in reports)
    if count > cap or count != len(trace):
        raise AssertionError("Action budget or callback accounting mismatch")
    captured = capture_rows(reports)
    unique_bytes = {c["sha256"] for c in captured}
    return reports, {"actions": count, "max_actions": cap,
                     "search_actions": sum(t["kind"] == "search" for t in trace),
                     "capture_count": len(captured), "distinct_payloads": len(unique_bytes),
                     "duplicate_payloads": len(captured) - len(unique_bytes),
                     "retrieval_failures": sum(t["kind"] == "retrieve" and t["status"] != "observed" for t in trace),
                     "model_jobs": sum(len(r["model_jobs"]) for r in reports),
                     "seconds": round(elapsed, 6), "captures": captured, "trace": trace,
                     "stops": [r["reason"] for r in reports],
                     "heads": [r["head"] for r in reports]}


def score(case, reports, measured):
    oracle = case["oracle"]
    expected = {s["url"]: hashlib.sha256(s["body"].encode()).hexdigest() for s in case["sources"]
                if s["url"] in oracle["relevant"]}
    matched = {c["url"] for c in measured["captures"] if expected.get(c["url"]) == c["sha256"]}
    unrelated = {c["url"] for c in measured["captures"] if c["url"] not in expected}
    # Exact expected before/after values and locators, not mere field mentions.
    changes = surfaced_changes(reports)
    key = lambda x: json.dumps(x, sort_keys=True, ensure_ascii=True)
    truth, actual = {key(x) for x in oracle["changes"]}, {key(x) for x in changes}
    aligned = any(a["status"] == "ambiguous_alignment" for r in reports
                  for c in r.get("structured", {}).get("comparisons", []) for a in c["alignments"])
    return {"relevant_captured": len(matched), "relevant_total": len(expected),
            "relevant_refs": sorted(matched), "missing_refs": sorted(set(expected)-matched),
            "non_target_captured": len(unrelated),
            "guide_expected": int(oracle["guide"] is not None),
            "guide_captured": int(oracle["guide"] in matched),
            "record_changes_expected": len(truth), "record_changes_found": len(truth & actual),
            "unexpected_record_changes": len(actual - truth),
            "ambiguous_expected": int(oracle["ambiguous"]),
            "ambiguity_reported": int(aligned),
            "unavailable_expected": len(oracle["unavailable"]),
            "metadata_only_difference_signals": sum(
                c["changes_count"] > 0 and not any(
                    ((v["before_locator"] or "").startswith("/records/") or
                     (v["after_locator"] or "").startswith("/records/")) for v in c["changes"])
                for r in reports for c in r.get("structured", {}).get("comparisons", []))}


def development(ranker="set_overlap"):
    rows = []
    with tempfile.TemporaryDirectory() as temp:
        for case in cases():
            for arm in ARMS:
                root = Path(temp) / case["id"] / arm
                root.mkdir(parents=True)
                index = Index(case["sources"], ranker=ranker)  # no oracle in search object
                reports, measured = run_arm(root, case["question"], arm, index.search, index.download)
                rows.append({"case": case["id"], "arm": arm, **measured, **score(case, reports, measured)})
    aggregate = {}
    keys = ("actions", "relevant_captured", "relevant_total", "non_target_captured",
            "guide_expected", "guide_captured", "record_changes_expected", "record_changes_found",
            "unexpected_record_changes", "ambiguity_reported", "ambiguous_expected",
            "metadata_only_difference_signals", "retrieval_failures", "duplicate_payloads", "model_jobs")
    for arm in ARMS:
        subset = [r for r in rows if r["arm"] == arm]
        aggregate[arm] = {k: sum(row[k] for row in subset) for k in keys}
    paired = Counter()
    for case in cases():
        by_arm = {r["arm"]: r for r in rows if r["case"] == case["id"]}
        delta = by_arm["productive"]["relevant_captured"] - by_arm["fixed"]["relevant_captured"]
        paired["win" if delta > 0 else "loss" if delta < 0 else "tie"] += 1
    return {"type": "synthetic_development", "version": VERSION, "corpus_sha256": frozen(),
            "cases": len(cases()), "ranker": ranker, "max_actions_per_case": CAP, "arms": list(ARMS),
            "aggregate": aggregate, "productive_vs_fixed_relevant_capture": dict(paired), "rows": rows,
            "limits": "Developer-authored fictional cases, not held out; exact capture and candidate structural change counts, not answer quality."}


class PublicReplay:
    """Memoize exact request results for paired live comparison.

    Only identical requests are frozen; different queries may see different
    index moments. Logical actions remain charged. Timing is not comparable.
    """
    def __init__(self):
        self.searches, self.downloads = {}, {}
    def search(self, query, limit, excluded=()):
        key = (query, limit)
        if key not in self.searches:
            self.searches[key] = datacite_metadata(query, limit)
        r = self.searches[key]
        return SearchResult(r.status, [x for x in r.hits if isinstance(x, dict) and x.get("url") not in excluded])
    def download(self, endpoint):
        key = endpoint.reference
        if key not in self.downloads:
            self.downloads[key] = download_open_document(endpoint)
        return self.downloads[key]


def live():
    rows = []
    # These are exploratory public topic filters, not blinded tasks or labels.
    for topic in ("water", "solar energy"):
        q = topic + " AND relatedIdentifiers.relationType:IsNewVersionOf AND types.resourceTypeGeneral:Dataset"
        replay = PublicReplay()
        with tempfile.TemporaryDirectory() as temp:
            for arm in ("structured", "fixed", "productive"):
                root = Path(temp) / arm
                root.mkdir()
                reports, measured = run_arm(root, q, arm, replay.search, replay.download,
                                            provider="datacite-metadata", cap=7, hits=2)
                rows.append({"topic": topic, "arm": arm, **measured,
                             "comparisons": sum(len(r.get("structured", {}).get("comparisons", [])) for r in reports),
                             "followups": sum(len(r.get("productive_followups", [])) for r in reports),
                             "new_followup_captures": sum(f["new_capture_count"] for r in reports
                                                         for f in r.get("productive_followups", []))})
    return {"type": "public_exploratory", "rows": rows,
            "limits": "No relevance oracle; public metadata only. Replayed exact calls; time and real API cost not compared."}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--output", type=Path, default=Path("artifacts/evaluation"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    result = development()
    (args.output / "development.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print("DEVELOPMENT " + json.dumps({k: v for k, v in result.items() if k != "rows"}, sort_keys=True))
    for row in result["rows"]:
        print("CASE " + json.dumps({k: row[k] for k in ("case", "arm", "actions", "relevant_captured",
              "relevant_total", "guide_captured", "record_changes_found", "unexpected_record_changes",
              "ambiguity_reported", "metadata_only_difference_signals")}, sort_keys=True))
    # Secondary sensitivity run added after the initial result. It is not
    # a blinded or independent test. The original ranker remains primary.
    sensitivity = development("bm25")
    (args.output / "sensitivity-bm25.json").write_text(json.dumps(sensitivity, indent=2), encoding="utf-8")
    print("SENSITIVITY " + json.dumps({k: v for k, v in sensitivity.items() if k != "rows"}, sort_keys=True))
    for row in sensitivity["rows"]:
        print("BM25_CASE " + json.dumps({k: row[k] for k in ("case", "arm", "actions", "relevant_captured",
              "relevant_total", "guide_captured", "record_changes_found", "unexpected_record_changes",
              "ambiguity_reported", "metadata_only_difference_signals")}, sort_keys=True))
    if args.live:
        result = live()
        (args.output / "public.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        for r in result["rows"]:
            print("PUBLIC " + json.dumps({k: r[k] for k in ("topic", "arm", "actions", "capture_count",
                  "distinct_payloads", "retrieval_failures", "comparisons", "followups",
                  "new_followup_captures", "model_jobs")}, sort_keys=True))


if __name__ == "__main__":
    main()
