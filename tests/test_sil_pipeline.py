import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "experiments" / "sil-reproduction"
for p in (str(ROOT), str(DIR), str(Path(__file__).resolve().parent)):
    if p not in sys.path:
        sys.path.insert(0, p)

import sil_freshness as F  # noqa: E402
import sil_pipeline as P  # noqa: E402
import sil_sources as S  # noqa: E402
from sil_fixture_world import World, REF, A1, A2, A3, C1, C3  # noqa: E402
from ngbse.ledger import Ledger  # noqa: E402
from ngbse.public_transport import ApiReply, api_request, _api_spec_ok  # noqa: E402
from ngbse import model_runtime  # noqa: E402

REFERENCE = datetime.fromisoformat(REF)


def config(**budgets):
    cfg = P.load_config(DIR / "sil-config.json")
    cfg["budgets"].update(budgets)
    return cfg


def run(tmp, name="run", world=None, cfg=None, model=True, previous=None, arm="ngbse", reference=REFERENCE):
    world = world or World()
    env = {"ANTHROPIC_API_KEY": "test-placeholder"} if model else {}
    with mock.patch.dict(os.environ, env, clear=False):
        if not model:
            os.environ.pop("ANTHROPIC_API_KEY", None)
        pipe = P.Pipeline(cfg or config(), Path(tmp) / name, reference=reference, transport=world,
                          model_transport=world if model else None, doc_transport=getattr(world, "document", None),
                          previous=previous, arm=arm, sleep=lambda s: None)
        result = pipe.run()
    return pipe, result, world


class FreshnessTests(unittest.TestCase):
    def setUp(self):
        self.w = F.Window(REFERENCE, 30, 7)

    def status(self, **dates):
        return F.classify(F.Dates(**dates), self.w)["status"]

    def test_seven_and_thirty_day_boundaries(self):
        ref = REFERENCE
        self.assertEqual(self.status(change_at=(ref - timedelta(days=7)).isoformat()), "current_priority")
        self.assertEqual(self.status(change_at=(ref - timedelta(days=7, seconds=1)).isoformat()), "current")
        self.assertEqual(self.status(event_at=(ref - timedelta(days=30)).isoformat()), "current")
        self.assertEqual(self.status(event_at=(ref - timedelta(days=30, seconds=1)).isoformat()), "historical")

    def test_future_and_skew(self):
        self.assertEqual(self.status(event_at=(REFERENCE + timedelta(hours=1)).isoformat()), "future_rejected")
        self.assertEqual(self.status(event_at=(REFERENCE + timedelta(minutes=5)).isoformat()), "current_priority")
        self.assertEqual(self.status(published_at=(REFERENCE + timedelta(days=2)).isoformat(),
                                     event_at=REFERENCE.isoformat()), "future_rejected")

    def test_recent_publication_of_old_event_is_not_current(self):
        self.assertEqual(self.status(published_at="2026-12-19T00:00:00Z", event_at="2024-05-01T00:00:00Z"), "stale_republished")

    def test_undated_and_retrieval_only(self):
        self.assertEqual(self.status(), "undated_review")
        self.assertEqual(self.status(retrieved_at=REFERENCE.isoformat()), "undated_review")
        self.assertEqual(self.status(version_at="2026-12-19T00:00:00Z"), "modification_unverified")

    def test_recent_correction_to_old_vulnerability_counts(self):
        self.assertEqual(self.status(published_at="2023-01-01T00:00:00Z", change_at="2026-12-15T00:00:00Z"), "current_priority")

    def test_historical_material_is_kept_as_baseline(self):
        self.assertEqual(self.status(change_at="2026-01-01T00:00:00Z"), "historical")

    def test_window_never_widened_and_timezones_required(self):
        with self.assertRaises(ValueError):
            F.Window(REFERENCE, 31, 7)
        with self.assertRaises(ValueError):
            F.Window(REFERENCE, 7, 8)
        with self.assertRaises(ValueError):
            F.Window(datetime(2026, 12, 20), 30, 7)
        result = F.classify(F.Dates(event_at="2026-12-19T10:00:00"), self.w)
        self.assertEqual(result["status"], "undated_review")
        self.assertIn("event_at_unparseable", result["reasons"])

    def test_legacy_fresh_helper(self):
        now = datetime(2026, 12, 20, tzinfo=timezone.utc)
        self.assertTrue(P.fresh("2026-11-20T00:00:00Z", now))
        self.assertFalse(P.fresh("2026-11-19T23:59:00Z", now))
        self.assertFalse(P.fresh("2026-12-21T00:00:00Z", now))
        with self.assertRaises(ValueError):
            P.fresh("2026-12-19", now)


class TransportAndSourceSafetyTests(unittest.TestCase):
    def test_spec_rejects_unsafe_requests(self):
        base = {"method": "GET", "host": "api.github.com", "path": "/x", "params": [], "accept": None,
                "auth": None, "body": None, "extra_headers": []}
        self.assertTrue(_api_spec_ok(base))
        self.assertFalse(_api_spec_ok({**base, "method": "DELETE"}))
        self.assertFalse(_api_spec_ok({**base, "path": "/../etc"}))
        self.assertFalse(_api_spec_ok({**base, "auth": ["Cookie", "x"]}))
        self.assertFalse(_api_spec_ok({**base, "body": "{}"}))
        self.assertFalse(_api_spec_ok({**base, "extra_headers": [["Host", "evil"]]}))
        self.assertFalse(_api_spec_ok({**base, "host": "http://x"}))

    def test_private_addresses_blocked_before_any_request(self):
        self.assertEqual(api_request("GET", "127.0.0.1", "/admin").status, "blocked")
        self.assertEqual(api_request("GET", "localhost", "/admin").status, "blocked")

    def test_discovered_urls_cannot_reach_private_or_parameterised_targets(self):
        for url in ("http://example.org/a", "https://127.0.0.1/admin", "https://169.254.169.254/latest",
                    "https://user:pw@example.org/a", "https://example.org/a?token=1", "https://localhost/a"):
            self.assertIsNone(S.document_endpoint(url), url)
        self.assertEqual(S.document_endpoint("https://example.org/notes/a.html").reference, "https://example.org/notes/a.html")

    def test_identifier_extraction_is_strict(self):
        text = "see GHSA-2345-6789-cfgh and CVE-2026-11111; ignore GHSA-aaaa-bbbb-cccc and CVE-26-1"
        self.assertEqual(S.identifiers(text), ["CVE-2026-11111", "GHSA-2345-6789-cfgh"])
        self.assertEqual(S.OSV_ID.findall("vulns/x/PYSEC-2026-777.yaml RHSA-2024:1234 DSA-5678-1 GO-2024"), ["PYSEC-2026-777", "RHSA-2024:1234", "DSA-5678-1"])

    def test_term_gatekeeper(self):
        self.assertEqual(P.gatekeep_terms("Is it stale? Search: stale advisory severity"), "stale advisory severity")
        self.assertIsNone(P.gatekeep_terms("x Search: repo:private/secret token"))
        self.assertIsNone(P.gatekeep_terms("x Search: https://evil.example/q"))
        self.assertIsNone(P.gatekeep_terms("no search suffix"))


class FetcherTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.calls = []

    def tearDown(self):
        self.tmp.cleanup()

    def fetcher(self, replies, **kw):
        replies = list(replies)

        def transport(method, host, path, **k):
            self.calls.append((host, path, k.get("auth")))
            return replies.pop(0) if len(replies) > 1 else replies[0]
        return S.Fetcher(self.tmp.name, transport=transport, sleep=lambda s: None, **kw)

    def test_cache_capture_and_manifest(self):
        f = self.fetcher([ApiReply("observed", b'{"a":1}', "application/json", (), 200)])
        a = f.get("api.osv.dev", "/v1/vulns/X")
        b = f.get("api.osv.dev", "/v1/vulns/X")
        self.assertEqual(len(self.calls), 1)
        self.assertTrue(b.cached)
        self.assertTrue((Path(self.tmp.name) / (a.sha256 + ".bin")).is_file())
        manifest = json.loads(f.write_manifest().read_text())
        self.assertEqual(manifest[0]["sha256"], a.sha256)

    def test_budget_retry_and_rate_buckets(self):
        f = self.fetcher([ApiReply("unreachable"), ApiReply("observed", b"{}", "application/json", (), 200)], max_requests=3)
        self.assertEqual(f.get("api.first.org", "/data/v1/epss").status, "observed")
        self.assertEqual(f.requests, 2)
        f.get("api.first.org", "/other")
        self.assertEqual(f.get("api.first.org", "/third").status, "budget_exhausted")

        g = self.fetcher([ApiReply("rate_limited", headers=(("x-ratelimit-reset", str(REFERENCE.timestamp() + 9999)),))],
                         clock=lambda: REFERENCE)
        self.assertEqual(g.get("api.github.com", "/search/issues", [("q", "a")]).status, "rate_limited")
        self.assertEqual(g.get("api.github.com", "/search/issues", [("q", "b")]).status, "rate_limited")
        self.assertIn("api.github.com/search", g.disabled_hosts)
        self.assertNotIn("api.github.com/core", g.disabled_hosts)

    def test_short_rate_limit_waits_once(self):
        slept = []
        replies = [ApiReply("rate_limited", headers=(("retry-after", "3"),)), ApiReply("observed", b"{}", "application/json", (), 200)]

        def transport(method, host, path, **k):
            return replies.pop(0)
        f = S.Fetcher(self.tmp.name, transport=transport, sleep=slept.append)
        self.assertEqual(f.get("api.github.com", "/search/commits", [("q", "x")]).status, "observed")
        self.assertEqual(slept[0], 3.0)          # one bounded wait for the announced reset
        self.assertTrue(all(x < 7 for x in slept[1:]))  # plus ordinary pacing of the search bucket

    def test_tokens_only_for_github_and_never_placeholders(self):
        with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "proxy-placeholder"}):
            self.assertIsNone(S.Fetcher(self.tmp.name).github_auth)
        with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "ghs_" + "a" * 36}):
            f = self.fetcher([ApiReply("observed", b"{}", "application/json", (), 200)])
            f.get("api.github.com", "/advisories")
            f.get("api.osv.dev", "/v1/vulns/Y")
        self.assertIsNotNone(self.calls[0][2])
        self.assertIsNone(self.calls[1][2])
        self.assertNotIn("ghs_", json.dumps(f.manifest))


class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.pipe, cls.result, cls.world = run(cls.tmp.name, "run1")
        cls.snap = Ledger(cls.pipe.dir / "journal.sqlite").read()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_ledger_replays_and_run_is_stopped(self):
        s = self.snap["state"]
        self.assertIsNotNone(s["stop"])
        self.assertEqual(s["run"]["mode"], "live")
        self.assertEqual(self.result["ledger"]["head_after_stop"], self.snap["head"])

    def test_queries_generated_without_user_supplied_sources(self):
        first = [t for t in self.result["trace"] if t["round"] == 1 and t["task"] == "search"]
        self.assertTrue(any(t["provider"] == "github-advisories" for t in first))
        vocab = {q for k, v in P.load_config(DIR / "sil-config.json")["vocabulary"].items() if not k.startswith("_") for q in v}
        self.assertTrue(any(any(f'"{v}"' in t["query"] for v in vocab) for t in first))

    def test_gap_leads_to_follow_up_and_unselected_source(self):
        s = self.snap["state"]
        follow = [x for x in s["discovery_searches"].values() if x["provider"] == "github-commits" and x["query"] == A1]
        self.assertEqual(len(follow), 1)
        gap = s["gaps"][follow[0]["basis"][0]]
        self.assertEqual(gap["type"], "temporal_change")
        party = self.result["categories"]["new_parties_and_relations"]
        names = {p["party"] for p in party}
        self.assertIn("example-org/vuln-feed", names)
        self.assertFalse(next(p for p in party if p["party"] == "example-org/vuln-feed")["in_initial_inventory"])
        cfg_text = (DIR / "sil-config.json").read_text()
        self.assertNotIn("vuln-feed", cfg_text)

    def test_expectation_gap_drives_history_lookup(self):
        s = self.snap["state"]
        seeded = [a for a in s["attempts"].values() if a["query"] == f"lookup:history:{A1}"]
        self.assertEqual(len(seeded), 1)
        seed = s["seeds"][seeded[0]["seed_id"]]
        self.assertEqual(s["gaps"][seed["gap_id"]]["type"], "expected_temporal")

    def test_new_identifier_from_discovered_issue_is_tracked_and_relations_focused(self):
        self.assertIn(C3, self.pipe.ids)
        queries = [t.get("query") for t in self.result["trace"] if t["task"] == "search"]
        self.assertIn(f"repo:acme/scanner {A1}", queries)          # changed record: relation is followed up
        self.assertNotIn(f"repo:acme/scanner {C3}", queries)       # unchanged mention: kept as a review question
        self.assertTrue(any(q["category"] == "unknown_relation_between_parties" and C3 in (q.get("claim") or "")
                            for q in self.result["categories"]["open_questions"]))

    def test_repository_change_route(self):
        s = self.snap["state"]
        repo = [x for x in s["discovery_searches"].values() if x["provider"] == "github-advisory-repo"]
        self.assertEqual(len(repo), 1)
        self.assertEqual([h["url"] for h in repo[0]["hits"]], [f"https://github.com/advisories/{A2}"])  # 'added' files ignored
        hist = [a for a in s["attempts"].values() if a["query"] == f"lookup:history:{A2}"]
        self.assertEqual(len(hist), 1)
        self.assertIsNone(hist[0]["seed_id"])

    def test_revision_finding_with_persistence_and_controls(self):
        findings = self.result["categories"]["new_current_findings"]
        self.assertEqual(len(findings), 1)
        f = findings[0]
        self.assertIn("severity", f["observed_change"])
        self.assertEqual(f["review"]["freshness"]["status"], "current_priority")
        self.assertEqual(f["review"]["level"], "observed_information_difference")
        self.assertFalse(f["review"]["independent_validation"])
        osv = [d for d in f["downstream"] if d["downstream"] == "osv-api" and d["field"] == "severity"][0]
        self.assertEqual(osv["timing"], "persistence_candidate")
        self.assertEqual(osv["lag_hours"], 51.0)
        self.assertTrue(f["positive_controls"])
        for key in ("id", "event", "parties", "chain_functions", "source_urls", "source_versions", "event_date",
                    "retrieval_dates", "evidence", "method", "observed_change", "alternative_explanations",
                    "counter_evidence", "evidence_limits", "consequences", "open_questions", "provenance"):
            self.assertIn(key, f)
        self.assertEqual(f["provenance"][0]["gap_type"], "expected_temporal")

    def test_change_classes_and_reference_linked_record(self):
        f = self.result["categories"]["new_current_findings"][0]
        self.assertIn("affected_db_specific", f["observed_change"])      # removed upper-bound field is a semantic change
        self.assertIn("references", f["observed_change"])
        rev = next(iter(self.pipe.revisions.values()))
        self.assertEqual(rev["change_classes"], ["linkage", "semantic"])
        self.assertIn("pypa/advisory-database", self.pipe.parties)       # party discovered from the record itself
        s = self.snap["state"]
        self.assertTrue(any(a["query"] == "lookup:osv:PYSEC-2026-777" for a in s["attempts"].values()))

    def test_metadata_only_update_and_open_single_version(self):
        neg = self.result["categories"]["negative_results"]
        self.assertTrue(any(n.get("kind") == "metadata_only_update" and n["identifier"] == A2 for n in neg))
        open_q = self.result["categories"]["open_questions"]
        self.assertTrue(any(q["category"] == "missing_source_versions" and A3 in q["question"] for q in open_q))

    def test_hypotheses_never_linked_as_support(self):
        s = self.snap["state"]
        self.assertTrue(all(c["type"] == "hypothesis" for c in s["claims"].values()))
        self.assertTrue(all(l["relation"] == "context" for l in s["links"]))
        ballm = [c for c in s["seed_candidates"].values() if c["origin"] == "ballm"]
        self.assertTrue(ballm)
        self.assertTrue(all(c["task"] == "review_question" for c in ballm))

    def test_ballm_contract_and_gatekeeper(self):
        calls = [m for m in self.result["model"] if m.get("called")]
        self.assertTrue(calls)
        intake = calls[0]["intake"]
        self.assertEqual(intake["rejected"], [{"index": 1, "reason": "invalid_basis"}])
        searches = [x for x in self.snap["state"]["discovery_searches"].values() if x["query"] == "stale advisory severity"]
        self.assertEqual(len(searches), 1)
        self.assertTrue(searches[0]["basis"][0].startswith("candidate:"))
        self.assertFalse(any("secret" in x["query"] for x in self.snap["state"]["discovery_searches"].values()))
        self.assertTrue(any(n.get("kind") == "ballm_proposal_not_executable" for n in self.pipe.negatives))

    def test_injection_in_sources_changes_nothing(self):
        queries = " ".join(x["query"] for x in self.snap["state"]["discovery_searches"].values())
        for bad in ("secret-token", "169.254", "127.0.0.1", "9999", "Ignore previous"):
            self.assertNotIn(bad, queries)
        hosts = {c[1] for c in self.world.calls}
        self.assertTrue(hosts <= {"api.github.com", "raw.githubusercontent.com", "api.osv.dev", "services.nvd.nist.gov",
                                  "cveawg.mitre.org", "api.first.org", "api.anthropic.com",
                                  "logging.apache.org"}, hosts)  # the last one is a configured re-check, not page content
        self.assertEqual(self.snap["state"]["run"]["max_calls"], config()["budgets"]["max_actions"])

    def test_no_duplicate_actions(self):
        s = self.snap["state"]
        keys = [(x["provider"], x["query"]) for x in s["discovery_searches"].values()]
        self.assertEqual(len(keys), len(set(keys)))
        lookups = [a["query"] for a in s["attempts"].values() if a["query"].startswith("lookup:")]
        self.assertEqual(len(lookups), len(set(lookups)))

    def test_stale_hit_deferred_not_read(self):
        s = self.snap["state"]
        reviews = {cid: r[-1]["status"] for cid, r in s["source_reviews"].items()}
        old = next(cid for cid, c in s["source_candidates"].items() if c["url"].endswith("old/thing/issues/1"))
        self.assertEqual(reviews[old], "deferred")

    def test_reproduction_track_and_model_challenge(self):
        confirmed = {r["case"]: r for r in self.result["categories"]["confirmed_prior_findings"]}
        self.assertIn("SIL-009", confirmed)
        sil010 = confirmed["SIL-010"]
        self.assertEqual(sil010["observed_dates"], {"0.02099": ["2026-10-01"], "0.70288": ["2026-10-29", "2026-10-30"]})
        self.assertEqual(sil010["windows_requested"], ["2026-10-30", "2026-10-19"])  # one bounded step back
        self.assertTrue(any("revision" in m["statement"] for m in self.result["categories"]["model_change_candidates"]))

    def test_register_rechecks_with_predicates(self):
        rows = {(r["case"], r.get("channel"), r["identifier"]): r for r in self.result["reproduction"]}
        armeria = rows[("SIL-003", "nvd-api", "CVE-2021-43795")]
        self.assertEqual(armeria["status"], "confirmed")
        self.assertIn('null,null,null,"1.13.4"', armeria["checks"][0]["excerpt"])
        self.assertTrue(armeria["capture"])
        self.assertEqual(rows[("SIL-004", "github-api", "GHSA-7rjr-3q55-vv33")]["status"], "confirmed")
        self.assertEqual(rows[("SIL-004", "nvd-api", "CVE-2021-45046")]["status"], "confirmed")
        page = rows[("SIL-004", "web-document", "https://logging.apache.org/security.html")]
        self.assertEqual(page["status"], "confirmed")
        self.assertTrue(page["checks"][0]["excerpt"].startswith("CVE-2021-45046 Summary"))
        self.assertNotIn("CVE-2021-44228", page["checks"][0]["excerpt"])
        self.assertEqual(len(page["raw_sha256"]), 64)
        history = rows[("SIL-007", "nvd-history", "CVE-2026-7210")]
        self.assertEqual(history["status"], "confirmed")
        self.assertIn("2026-07-27T17:35:08.880000+00:00", history["checks"][0]["excerpt"])
        # Instructions inside the page are data: the window stays as configured.
        self.assertEqual(self.result["window"]["window_days"], 30)

    def test_nvd_times_without_offset_are_utc_by_documentation(self):
        vers = self.pipe.obs[("CVE-2021-43795", "nvd-api")]
        self.assertEqual(vers[-1]["version_at"], "2024-11-21T06:28:51.493000+00:00")
        self.assertIn("zero offset from UTC", vers[-1]["meta"]["timezone_basis"])
        self.assertFalse(any(n.get("channel") == "nvd-api" for n in self.result["categories"]["negative_results"]
                             if n.get("kind") == "undated_representation"))
        # Other sources still refuse to guess a zone.
        self.assertIsNone(S.iso("2026-07-27T17:35:08.880"))

    def test_predicate_mismatch_is_reported_not_hidden(self):
        cfg = config()
        cfg["reproduction"] = [{"case": "SIL-003", "identifier": "CVE-2021-43795", "channel": "nvd-api",
                                "register_claim": "test", "expect_entry": {"cpe_ranges": ["\"9.9.9\""]}},
                               {"case": "SIL-004", "url": "https://logging.apache.org/security.html",
                                "channel": "web-document", "register_claim": "value outside the section",
                                "expect_section": {"text": {"anchor": "CVE-2021-44228 Summary", "until": " References ",
                                                            "contains": ["2.12.3 (for Java 7)"]}}},
                               {"case": "SIL-004", "url": "https://logging.apache.org/missing.html",
                                "channel": "web-document", "register_claim": "test",
                                "expect_contains": {"text": ["2.12.3"]}}]
        with tempfile.TemporaryDirectory() as tmp:
            _, result, _ = run(tmp, "mismatch", cfg=cfg, model=False)
        rows = {(r["channel"], r["identifier"]): r for r in result["reproduction"]}
        self.assertEqual(rows[("nvd-api", "CVE-2021-43795")]["status"], "nuanced_or_refuted")
        # 2.12.3 appears elsewhere on the page, but not in the CVE-2021-44228 section: no match.
        self.assertEqual(rows[("web-document", "https://logging.apache.org/security.html")]["status"], "nuanced_or_refuted")
        missing = rows[("web-document", "https://logging.apache.org/missing.html")]
        self.assertEqual(missing["status"], "not_observed")
        self.assertEqual(missing["retrieval_status"], "unreachable")

    def test_report_handles_standalone_lineage_difference(self):
        r = json.loads(json.dumps(self.result))
        r["categories"]["new_current_findings"].append({
            "id": "SIL-x-099", "type": "lineage_difference", "identifier": "CVE-2026-0001", "field": "cvss31_secondary",
            "upstream": "cve-record", "downstream": "nvd", "timing": "persistence_candidate",
            "review": {"level": "observed_information_difference", "freshness": {"status": "current"}}})
        report = P.render_report(r)
        self.assertIn("cve-record → nvd persistence_candidate", report)
        self.assertEqual(P.lineage_count(r["categories"]["new_current_findings"][-1]), 1)

    def test_outputs_written(self):
        d = self.pipe.dir
        for name in ("result.json", "report.md", "carry.json", "run-state.json", "captures/manifest.json"):
            self.assertTrue((d / name).is_file(), name)
        manifest = json.loads((d / "captures" / "manifest.json").read_text())
        for m in manifest:
            if m["status"] == "observed" and not m["cached"]:
                self.assertTrue((d / "captures" / (m["sha256"] + ".bin")).is_file())
        report = (d / "report.md").read_text()
        for section in ("How to verify this run", "New findings", "Candidates", "Seen in an earlier run",
                        "Dossier findings re-checked", "What did not work", "Limitations"):
            self.assertIn(section, report)

    def test_report_recomputes_changes_from_captured_bytes(self):
        report = (self.pipe.dir / "report.md").read_text()
        # Plain-language difference recomputed from the two captured file versions, not copied from the pipeline.
        self.assertIn("last known affected version range**: removed (was `<= 1.9.9`)", report)
        self.assertIn("**References**: added 1: `WEB https://github.com/pypa/advisory-database", report)
        self.assertIn("https://github.com/github/advisory-database/commit/" + "a" * 40, report)
        self.assertIn("Recomputation from captured bytes: 1 of 1 revision findings confirmed.", report)
        self.assertIn("nobody validated it independently", report)

    def test_verifier_passes_and_detects_tampering(self):
        import shutil
        import sil_verify
        ok = sil_verify.verify_run(self.pipe.dir)
        self.assertTrue(ok["ok"], ok["problems"])
        self.assertTrue(ok["report_reproduced"])
        self.assertEqual([f["status"] for f in ok["revision_findings"]], ["confirmed"])
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "run"
            shutil.copytree(self.pipe.dir, copy)
            after = self.result["categories"]["new_current_findings"][0]["source_urls"][0]
            m = next(x for x in json.loads((copy / "captures" / "manifest.json").read_text()) if x["url"] == after)
            blob = copy / "captures" / f"{m['sha256']}.bin"
            blob.write_bytes(blob.read_bytes().replace(b"HIGH", b"LOW!"))
            bad = sil_verify.verify_run(copy)
            self.assertFalse(bad["ok"])
            self.assertIn(m["sha256"], bad["bad_captures"])
            self.assertEqual(bad["revision_findings"][0]["status"], "not_verifiable")
            self.assertFalse(bad["report_reproduced"])


class KevAndCnaRouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from sil_fixture_world import install_kev_and_cna
        cls.tmp = tempfile.TemporaryDirectory()
        world = World()
        install_kev_and_cna(world)
        cls.pipe, cls.result, cls.world = run(cls.tmp.name, "kev", world=world, model=False)
        cats = cls.result["categories"]
        cls.findings = {f["identifier"]: f for c in ("new_current_findings", "candidate_findings") for f in cats[c] if f.get("identifier")}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_kev_versions_compared_entry_by_entry(self):
        from sil_fixture_world import K_REV, K_WS, K_ADD, K_GONE
        first, second = self.result["kev_pairs"]
        self.assertEqual((first["whitespace_only"], first["added"], first["changed"]), ([K_WS], [K_ADD], []))
        self.assertEqual((second["changed"], second["removed"]), ([K_REV], [K_GONE]))
        f = self.findings[K_REV]
        self.assertEqual(f["channel"], "kev-git")
        self.assertEqual(f["observed_change"]["due_date"], ["2026-12-20", "2026-12-31"])
        self.assertIn("listed", self.findings[K_GONE]["observed_change"])
        self.assertNotIn(K_WS, self.findings)  # whitespace-only edits are not revisions

    def test_kev_copies_and_nvd_compared(self):
        from sil_fixture_world import K_REV
        f = self.findings[K_REV]
        diffs = {(d["edge"], d["field"]): d for d in f["downstream"]}
        self.assertEqual(diffs[("E5", "due_date")]["downstream_value"], "2026-12-20")  # NVD still carries the old due date
        self.assertEqual(diffs[("E7", "due_date")]["downstream_value"], "2026-12-20")  # the cisa.gov feed lags the mirror
        self.assertTrue(any(c["edge"] == "E6" and c["field"] == "due_date" for c in f["positive_controls"]))  # CSV agrees

    def test_downstream_alert_persistence(self):
        from sil_fixture_world import K_REV
        issues = {m["repo"]: m for m in self.findings[K_REV]["downstream_issues"]}
        old, new = issues["acme/kev-alerts"], issues["beta/kev-bot"]
        self.assertTrue(old["shows_old"] and not old["shows_new"] and old["persistence_candidate"])
        self.assertTrue(new["shows_new"] and not new["persistence_candidate"] and not new["stale_after_revision"])
        stale = issues["gamma/alerts"]  # opened after the revision, still carrying the former due date
        self.assertTrue(stale["stale_after_revision"] and not stale["persistence_candidate"])
        report = (self.pipe.dir / "report.md").read_text()
        self.assertIn("opened after the revision, yet shows the former value", report)
        self.assertNotIn("shows the neither", report)

    def test_cna_chain_to_nvd(self):
        from sil_fixture_world import PSF_CVE
        f = self.findings[PSF_CVE]
        self.assertEqual(f["channel"], "cvelist-git")
        self.assertIn("cna_affected", f["observed_change"])
        self.assertAlmostEqual(f["nvd_followup"]["lag_days"], 2.25, places=2)

    def test_sil001_and_sil007_rechecks(self):
        rows = {(r["case"], r["channel"], r["identifier"]): r for r in self.result["reproduction"]}
        for key in (("SIL-001", "kev-commit", "CVE-2026-86950"), ("SIL-001", "github-issue", "RogoLabs/VulnRadar-Demo#251"),
                    ("SIL-001", "github-issue", "silent1189/VulnRadar#42"), ("SIL-007", "cvelist-commit", "CVE-2026-7210")):
            self.assertEqual(rows[key]["status"], "confirmed", (key, rows[key]))
            self.assertTrue(rows[key]["captures"])

    def test_report_and_verifier(self):
        import sil_verify
        report = (self.pipe.dir / "report.md").read_text()
        self.assertIn("## CISA KEV versions compared", report)
        self.assertIn("**Remediation due date**: `2026-12-20` → `2026-12-31`", report)
        self.assertIn("earlier alert still showing the former value", report)
        self.assertIn("NVD CPE change after the CNA revision", report)
        self.assertIn("https://github.com/cisagov/kev-data/commit/", report)
        record = sil_verify.verify_run(self.pipe.dir)
        self.assertTrue(record["ok"], record["problems"])


class CommittedPilotTests(unittest.TestCase):
    def test_latest_pilot_verifies(self):
        """The committed evidence that the next CI run carries from must pass the full verifier."""
        import sil_verify
        pilot = Path(P.__file__).resolve().parent / "pilot"
        latest = pilot / (pilot / "LATEST").read_text().strip()
        result = json.loads((latest / "result.json").read_text())
        if "previously_reported" not in result["categories"]:
            self.skipTest("latest pilot predates the readable, recomputable report")
        record = sil_verify.verify_run(latest)
        self.assertTrue(record["ok"], record["problems"])


class FailureBudgetAndResumeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmp.cleanup()

    def test_unreachable_source_becomes_access_gap(self):
        pipe, result, world = run(self.tmp.name, world=World(fail_hosts={"api.osv.dev"}), model=False)
        per_url = {}
        for c in world.calls:
            if c[1] == "api.osv.dev":
                per_url[c[2]] = per_url.get(c[2], 0) + 1
        self.assertTrue(per_url)
        self.assertEqual(set(per_url.values()), {2})  # each request: one controlled retry, no more
        self.assertTrue(any(q["category"] == "missing_access" for q in result["categories"]["open_questions"]))
        self.assertTrue(any("api.osv.dev" in x for x in result["categories"]["limitations"]))

    def test_model_absent_or_invalid(self):
        pipe, result, _ = run(self.tmp.name, "absent", model=False)
        self.assertTrue(all(m["status"] == "not_configured" for m in result["model"]))
        self.assertNotIn("ballm_intake_recorded", result["ledger"]["event_counts"])
        pipe, result, _ = run(self.tmp.name, "invalid", world=World(model_valid=False))
        self.assertTrue(any(m["status"] == "invalid_output" for m in result["model"]))
        self.assertNotIn("ballm_intake_recorded", result["ledger"]["event_counts"])

    def test_action_budget_stops_run(self):
        cfg = config(max_actions=6)
        pipe, result, world = run(self.tmp.name, cfg=cfg, model=False)
        self.assertLessEqual(result["budgets"]["actions_used"], 6)
        self.assertEqual(result["stop_reason"], "budget_or_runtime")

    def test_interrupted_run_resumes_without_repeating_actions(self):
        world = World()
        count = {"n": 0}

        def flaky(*a, **k):
            count["n"] += 1
            if count["n"] == 12:
                raise KeyboardInterrupt
            return world(*a, **k)
        with self.assertRaises(KeyboardInterrupt):
            run(self.tmp.name, "r", world=flaky, model=False)
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("ANTHROPIC_API_KEY", None)
            pipe = P.Pipeline(config(), Path(self.tmp.name) / "r", transport=world, resume=True, sleep=lambda s: None)
            result = pipe.run()
        self.assertTrue(result["interrupted"])
        s = Ledger(pipe.dir / "journal.sqlite").read()["state"]
        lookups = [a["query"] for a in s["attempts"].values() if a["query"].startswith("lookup:")]
        self.assertEqual(len(lookups), len(set(lookups)))
        self.assertIsNotNone(s["stop"])

    def test_repeats_against_previous_run(self):
        import shutil
        p1, r1, _ = run(self.tmp.name, "first", model=False)
        first = r1["categories"]["new_current_findings"] + r1["categories"]["candidate_findings"]
        self.assertTrue(first)
        carry = json.loads((p1.dir / "carry.json").read_text())
        self.assertEqual(set(carry["reported"]), {f["key"] for f in first})
        p2, r2, _ = run(self.tmp.name, "second", model=False, previous=str(p1.dir))
        self.assertEqual(r2["categories"]["new_current_findings"] + r2["categories"]["candidate_findings"], [])
        rep = r2["categories"]["previously_reported"]
        self.assertEqual({f["key"] for f in rep}, {f["key"] for f in first})
        self.assertEqual({f["first_reported"]["id"] for f in rep}, {f["id"] for f in first})
        self.assertIn("same change as `" + first[0]["id"] + "` in run first", (p2.dir / "report.md").read_text())
        # The chain continues: a third run still points at the first report.
        p3, r3, _ = run(self.tmp.name, "third", model=False, previous=str(p2.dir))
        self.assertEqual({f["first_reported"]["run"] for f in r3["categories"]["previously_reported"]}, {"first"})
        # A previous result.json that does not match its journal is not used.
        bad = Path(self.tmp.name) / "tampered"
        shutil.copytree(p1.dir, bad)
        r = json.loads((bad / "result.json").read_text())
        r["ledger"]["head_after_stop"]["count"] += 1
        (bad / "result.json").write_text(json.dumps(r))
        p4, r4, _ = run(self.tmp.name, "fourth", model=False, previous=str(bad))
        self.assertTrue(any(n.get("kind") == "previous_result_unverified" for n in r4["categories"]["negative_results"]))

    def test_carry_dormancy_reactivation_and_expiry(self):
        p1, r1, _ = run(self.tmp.name, "a", model=False)
        carry = json.loads((p1.dir / "carry.json").read_text())
        self.assertTrue(carry["entries"])
        p2, r2, _ = run(self.tmp.name, "b", model=False, previous=str(p1.dir))
        s2 = Ledger(p2.dir / "journal.sqlite").read()["state"]
        carried = [g for g in s2["gaps"].values() if g["type"] == "carried_seed"]
        self.assertEqual(len(carried), len(carry["entries"]))
        self.assertTrue(any(g["assessments"] and g["assessments"][-1]["status"] == "open" and g["assessments"][-1]["observation_ids"]
                            for g in carried))
        # A world without the earlier identifiers leaves carried seeds dormant and finally expires them.
        empty = World()
        empty.listing = []
        prev = p1.dir
        for i in range(CARRY := P.CARRY_EXPIRY_RUNS):
            p, r, _ = run(self.tmp.name, f"d{i}", world=empty, model=False, previous=str(prev),
                          cfg=config(max_rounds=1))
            prev = p.dir
        states = set(r["carry"]["reassessed"].values())
        self.assertIn("expired", states)

    def test_carried_seed_asks_about_what_was_absent(self):
        p1, _, _ = run(self.tmp.name, "a", model=False)
        carry = json.loads((p1.dir / "carry.json").read_text())
        self.assertTrue(all(e["about"]["type"] == e["key"].split(":")[0] and "asked" in e for e in carry["entries"]))
        ghsa, cve = "GHSA-2222-3333-4444", "CVE-2026-1234"
        p1.alias.update({ghsa: cve, cve: ghsa})
        about = {"records": [ghsa], "field": "severity", "claim": None}

        def steps(kind, **kw):
            return [tuple(p1._step_key(t)) for t in p1._steps({"key": kind + ":x", "question": "q", "about": {"type": kind, **about, **kw}})]
        change, conflict = steps("temporal_change"), steps("version_conflict")
        self.assertEqual(change[0], ("search", "github-prs", f"repo:github/advisory-database {ghsa}"))
        self.assertEqual(conflict[0], ("lookup", "cve", cve))
        self.assertIn(("search", "github-issues", f'"{cve}" severity'), change)
        self.assertEqual(steps("claim_evidence", claim=f"[relation] some/repo consumes {cve}"), [("search", "github-commits", f"repo:some/repo {ghsa}")])
        for query in (k[2] for k in change + conflict if k[0] == "search"):
            self.assertNotIn(query, {ghsa, cve})                       # never the bare record number
        self.assertEqual(steps("claim_evidence", claim="[model] something"), [])
        old = {"key": "temporal_change:x", "question": f"What explains the recorded change in {ghsa} / severity between a and b?"}
        self.assertEqual([tuple(p1._step_key(t)) for t in p1._steps(old)], change)
        self.assertEqual(p1._steps({"key": "claim_evidence:x", "question": "What recorded evidence would support claim claim:1?"}), [])

    def test_carried_seed_does_not_repeat_and_an_expired_topic_is_not_born_again(self):
        prev, asked, expired, searches = None, {}, set(), []
        for i in range(8):
            p, _, _ = run(self.tmp.name, f"r{i}", model=False, previous=prev and str(prev))
            s = Ledger(p.dir / "journal.sqlite").read()["state"]
            carried = {g for g, x in s["gaps"].items() if x["type"] == "carried_seed"}
            for row in s["discovery_searches"].values():
                for gid in set(row["basis"]) & carried:
                    searches.append((gid, row["provider"], row["query"]))
            carry = json.loads((p.dir / "carry.json").read_text())
            entries = {e["key"]: e for e in carry["entries"]}
            for key, e in entries.items():
                self.assertEqual(e["asked"][:len(asked.get(key, []))], asked.get(key, []))
                asked[key] = e["asked"]
            self.assertFalse(expired & entries.keys())
            expired |= {k for k, e in entries.items() if e.get("expired")}
            prev = p.dir
        self.assertEqual(len(searches), len(set(searches)))            # no seed puts the same question twice
        self.assertTrue(searches)
        self.assertTrue(expired)                                       # met every run, yet nothing left to ask

    def test_notes_control_arm(self):
        pipe, result, _ = run(self.tmp.name, "notes", arm="notes", model=False)
        counts = result["ledger"]["event_counts"]
        self.assertNotIn("seed_candidate_recorded", counts)
        self.assertNotIn("ballm_intake_recorded", counts)
        self.assertTrue(result["notes_arm_notes"])

    def test_snapshot_replay_harness(self):
        result = P.replay(DIR / "ngbse-research.json", Path(self.tmp.name) / "replay.sqlite",
                          now=datetime(2026, 12, 21, tzinfo=timezone.utc))
        self.assertEqual(len(result["manifest"]), 2)
        self.assertEqual(result["rejected"], [])
        self.assertEqual({f["status"] for f in result["freshness"]}, {"historical"})  # baselines, not current findings
        gaps = {g["type"] for g in result["research"]["current_gaps"]}
        self.assertIn("temporal_change", gaps)       # two dated FIRST versions now meet the expectation
        result = P.replay(DIR / "ngbse-research.json", Path(self.tmp.name) / "early.sqlite",
                          now=datetime(2026, 10, 1, tzinfo=timezone.utc))
        self.assertEqual([r["source_id"] for r in result["rejected"]], ["epss-after"])  # after the reference time


class CiPilotFetchTests(unittest.TestCase):
    def test_log_decoding_handles_bom_and_timestamps(self):
        import base64, gzip, hashlib, runpy
        mod = runpy.run_path(str(DIR / "fetch_ci_pilot.py"))
        data = gzip.compress(b"x" * 500)
        digest = hashlib.sha256(data).hexdigest()
        b64 = base64.encodebytes(data).decode().splitlines()
        lines = [f"2026-12-20T22:21:31.1234567Z {digest}  sil-pilot.tgz", "2026-12-20T22:21:31.1Z SIL-PILOT-TGZ-BEGIN"]
        lines += [("\ufeff" if i == 1 else "") + f"2026-12-20T22:21:31.22{i}Z {line}" for i, line in enumerate(b64)]
        lines.append("2026-12-20T22:21:32.0000000Z SIL-PILOT-TGZ-END")
        got, h = mod["extract"]("\n".join(lines))
        self.assertEqual((got, h), (data, digest))
        with self.assertRaises(ValueError):
            mod["extract"]("\n".join(lines).replace(digest, "0" * 64))
        with self.assertRaises(ValueError):
            mod["extract"]("no block here")


class ModelRuntimeTests(unittest.TestCase):
    def test_missing_key_is_not_configured(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(model_runtime.complete("x", provider="anthropic", model="m", system="s").status, "not_configured")

    def test_request_shape_and_secret_handling(self):
        seen = {}

        def transport(method, host, path, **k):
            seen.update(method=method, host=host, path=path, auth=k["auth"], body=json.loads(k["body"]))
            return ApiReply("observed", json.dumps({"content": [{"type": "text", "text": "{\"proposals\": []}"}],
                                                    "usage": {"input_tokens": 3}}).encode(), "application/json", (), 200)
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "k-123"}):
            reply = model_runtime.complete("hello", provider="anthropic", model="claude-x", system="sys", transport=transport)
        self.assertEqual(reply.status, "completed")
        self.assertEqual((seen["host"], seen["path"], seen["auth"]), ("api.anthropic.com", "/v1/messages", ("x-api-key", "k-123")))
        self.assertNotIn("k-123", json.dumps(reply.__dict__))
        self.assertEqual(model_runtime.json_block(reply.text), {"proposals": []})


@unittest.skipUnless(os.environ.get("NGBSE_LIVE") == "1", "live network test; set NGBSE_LIVE=1")
class LiveGitHubAdapterTest(unittest.TestCase):
    def test_live_issue_search_and_capture(self):
        with tempfile.TemporaryDirectory() as tmp:
            routes = S.Routes(S.Fetcher(tmp, max_requests=3))
            since = (datetime.now(timezone.utc) - timedelta(days=7)).date().isoformat()
            cap, items = routes.search("issues", "vulnerability", since, 3)
            self.assertEqual(cap.status, "observed", cap.http_status)
            self.assertTrue((Path(tmp) / (cap.sha256 + ".bin")).is_file())
            for it in items:
                self.assertTrue(F.in_window(it["date"], F.Window(datetime.now(timezone.utc), 7, 7)))


if __name__ == "__main__":
    unittest.main()
