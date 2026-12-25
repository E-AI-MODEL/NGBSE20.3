"""Publications instead of loose identifiers, one claim per event, and what is no contradiction. Fixtures only; no network."""
import hashlib
import json
import sys
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "experiments" / "sil-reproduction"), str(ROOT / "tests")]

import sil_early as E  # noqa: E402
import sil_pipeline as P  # noqa: E402
import sil_publications as B  # noqa: E402
import sil_sources as S  # noqa: E402
import sil_verify as V  # noqa: E402
from ngbse.gaps import detect  # noqa: E402
from ngbse.public_transport import ApiReply  # noqa: E402
from sil_fixture_world import A1, C1, World  # noqa: E402
from test_sil_pipeline import REFERENCE, config, run  # noqa: E402

BULLETIN = "https://www.maker.example/support/node/1"


def cve(cve_, assigner="maker", vendor="Maker", product="Gateway", url=BULLETIN, score=9.8, vector="CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H", tags=(), at="2026-12-19T10:00:00.000Z"):
    return {"cveMetadata": {"cveId": cve_, "state": "PUBLISHED", "assignerShortName": assigner, "datePublished": at, "dateUpdated": at},
            "containers": {"cna": {"providerMetadata": {"shortName": assigner, "dateUpdated": at}, "affected": [{"vendor": vendor, "product": product, "versions": [{"version": "1.0", "status": "affected"}]}],
                                   "references": [{"url": url, "tags": list(tags)}] if url else [], "metrics": [{"cvssV3_1": {"baseScore": score, "vectorString": vector}}]}}}


def added(doc, status="added", newline=False):
    text = json.dumps(doc, indent=2) + ("\n" if newline else "")
    data, rows = text.encode(), text.split("\n")[:-1] if newline else text.split("\n")
    _, year, number = doc["cveMetadata"]["cveId"].split("-")
    return {"filename": f"cves/{year}/{number[:-3]}xxx/{doc['cveMetadata']['cveId']}.json", "status": status, "sha": hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest(),
            "patch": f"@@ -0,0 +1,{len(rows)} @@\n" + "\n".join("+" + r for r in rows) + ("" if newline else "\n\\ No newline at end of file")}


def commit(n, docs, at="2026-12-19T10:05:00Z", extra=()):
    ids = [d["cveMetadata"]["cveId"] for d in docs]
    return {"sha": f"{n:040x}", "commit": {"committer": {"date": at}, "message": f"{len(ids)} changes ({len(ids)} new | 0 updated):\n      - {len(ids)} new CVEs:  {', '.join(ids)}\n      - 0 updated CVEs: "},
            "files": [added(d) for d in docs] + list(extra)}


class Published(World):
    def __init__(self, commits, refuse=None):
        super().__init__()
        self.published, self.refuse, self.asked = commits, refuse, []

    def __call__(self, method, host, path, *, params=(), **kw):
        base = f"/repos/{B.REPO}/commits"
        if host == "api.github.com" and path.startswith(base) and "path" not in dict(params):
            self.asked.append(path)
            if self.refuse == "all" or (self.refuse and path.endswith(self.refuse)):
                return ApiReply("rate_limited", http_status=403)
            if path == base:
                return self.reply([{k: v for k, v in c.items() if k != "files"} for c in self.published] if dict(params)["page"] == 1 else [])
            return self.reply(next(c for c in self.published if path.endswith(c["sha"])))
        return super().__call__(method, host, path, params=params, **kw)

    def reply(self, doc):
        return ApiReply("observed", json.dumps(doc).encode(), "application/json", (), 200)


class Reading(unittest.TestCase):
    def test_a_record_is_rebuilt_only_when_the_hash_of_git_agrees(self):
        for newline in (False, True):
            f = added(cve("CVE-2026-90001"), newline=newline)
            self.assertEqual(json.loads(B.rebuilt(f))["cveMetadata"]["cveId"], "CVE-2026-90001")
        self.assertIsNone(B.rebuilt({**f, "patch": f["patch"].replace("Gateway", "Another")}))
        self.assertIsNone(B.rebuilt({**f, "status": "modified"}))
        self.assertIsNone(B.rebuilt({k: v for k, v in f.items() if k != "patch"}))

    def test_one_bulletin_with_many_numbers_is_one_publication(self):
        rows = [{**B.summary(cve(f"CVE-2026-9000{n}", score=5.0 + n), f"CVE-2026-9000{n}"), "at": f"2026-12-19T10:0{n}:00Z", "commit": str(n)} for n in range(4)]
        other = {**B.summary(cve("CVE-2026-90009", url=BULLETIN + "2"), "CVE-2026-90009"), "at": "2026-12-19T10:00:00Z", "commit": "1"}
        found = B.publications([*rows, other])
        self.assertEqual(sorted(len(p["records"]) for p in found), [1, 4])
        big = max(found, key=lambda p: len(p["records"]))
        self.assertEqual((big["lead"], big["score"], big["first_at"], big["address"]), ("CVE-2026-90003", 8.0, "2026-12-19T10:00:00Z", BULLETIN))
        self.assertEqual(found[0]["id"], B.publications(rows[::-1])[0]["id"])      # the name does not depend on order

    def test_the_advisory_of_the_maker_names_the_publication(self):
        doc = cve("CVE-2026-90001", url="https://code.example/commit/1")
        doc["containers"]["cna"]["references"].append({"url": BULLETIN, "tags": ["vendor-advisory"]})
        self.assertEqual(B.summary(doc, "CVE-2026-90001")["address"], BULLETIN)
        self.assertIsNone(B.summary(doc, "CVE-2026-90002"))

    def test_an_authority_is_no_maker_and_a_role_is_no_urgency(self):
        p = lambda a, v: {"assigner": a, "vendors": v}
        self.assertTrue(B.by_maker(p("ibm", ["IBM"])) and B.by_maker(p("redhat", ["Red Hat"])) and B.by_maker(p("HackerOne", ["HackerOne Inc"])))
        for a, v in (("GitHub_M", ["acme"]), ("VulDB", ["OutSystems"]), ("mitre", ["itzur"]), ("VulnCheck", []), ("x", ["xerox"])):
            self.assertFalse(B.by_maker(p(a, v)), a)

    def test_the_order_uses_stated_facts_and_the_number_alone_does_not_win(self):
        def one(n, **k):
            base = {"id": f"publication:{n}", "maker": True, "critical_open": False, "records": ["a"], "first_at": "2026-12-19T10:00:00Z"}
            return {**base, **k}
        bulk, own, far, later = one(1, maker=False, records=list("abcdef")), one(2), one(3, critical_open=True), one(4, first_at="2026-12-19T11:00:00Z")
        self.assertEqual([p["id"][-1] for p in B.order_to_follow([bulk, own, far, later])], ["3", "4", "2", "1"])


class InARun(unittest.TestCase):
    def test_a_run_reads_publications_and_the_verifier_builds_them_again(self):
        docs = [cve(f"CVE-2026-9000{n}", score=7.0 + n) for n in range(3)]
        world = Published([commit(1, docs), commit(2, [cve("CVE-2026-90010", "VulDB", "Else", url="https://vuldb.example/1")])])
        with tempfile.TemporaryDirectory() as tmp:
            pipe, result, _ = run(tmp, world=world)
            p = result["publications"]
            self.assertEqual((p["listed_records"], p["read_records"], len(p["publications"]), p["unreadable_records"]), (4, 4, 2, 0))
            self.assertIn("CVE-2026-90002", pipe.ids)                    # the record that is looked at further
            self.assertNotIn("CVE-2026-90000", pipe.ids)
            state = pipe.ledger.read()["state"]
            self.assertEqual(len([o for o in state["observations"].values() if o["field"].startswith("publication:")]), 2)
            self.assertFalse([g for g in detect(pipe.ledger.read()) if any(b in state["observations"] and state["observations"][b]["field"].startswith("publication:") for b in g.basis)])
            report = (pipe.dir / "report.md").read_text()
            self.assertIn("3, looked at: CVE-2026-90002", report)
            self.assertIn("not a claim about urgency", report)
            checked = V.verify_run(pipe.dir)
            self.assertTrue(checked["ok"], checked["problems"])
            self.assertEqual(checked["publications"], 2)
            doc = json.loads((pipe.dir / "result.json").read_text())
            doc["publications"]["publications"][0]["assigner"] = "someone else"
            (pipe.dir / "result.json").write_text(json.dumps(doc))
            self.assertTrue(any("publications differ" in x for x in V.verify_run(pipe.dir)["problems"]))

    def test_what_is_not_read_is_counted_and_a_refusal_is_no_absence(self):
        world = Published([commit(n, [cve(f"CVE-2026-9000{n}", url=f"{BULLETIN}{n}")]) for n in range(1, 5)])
        with tempfile.TemporaryDirectory() as tmp:
            _, result, _ = run(tmp, world=world, cfg=config(publication_reads=2))
            self.assertEqual((result["publications"]["read_commits"], result["publications"]["listed_records"]), (2, 4))
            self.assertTrue(any(n["kind"] == "discovery_sample_limit" and "4 records were new" in n["detail"] for n in result["categories"]["negative_results"]))
        for refuse in ("all", f"{1:040x}"):
            with tempfile.TemporaryDirectory() as tmp:
                pipe, result, _ = run(tmp, world=Published([commit(1, [cve("CVE-2026-90001")])], refuse=refuse))
                self.assertEqual(result["publications"]["read_records"], 0)
                self.assertIn("rate_limited", {a["status"] for a in pipe.ledger.read()["state"]["attempts"].values()})
                self.assertTrue(V.verify_run(pipe.dir)["ok"])
                self.assertIn("could not be read in full (rate limited)" if refuse == "all" else "1 commit(s) were asked for and did not answer", (pipe.dir / "report.md").read_text())
                self.assertEqual(result["publications"]["read_commits"], 0)

    def test_without_the_step_nothing_is_added(self):
        with tempfile.TemporaryDirectory() as tmp:
            pipe, result, world = run(tmp, world=Published([]), cfg=config(publication_reads=0))
            self.assertNotIn("publications", result)
            self.assertEqual(world.asked, [])
            self.assertNotIn("Published in the CVE list", (pipe.dir / "report.md").read_text())


class ManyInOne(World):
    """One issue and one commit that name forty records each."""
    IDS = [f"CVE-2026-7{n:04d}" for n in range(40)]

    def __call__(self, method, host, path, *, params=(), **kw):
        reply = super().__call__(method, host, path, params=params, **kw)
        if path == "/repos/acme/scanner/issues/7" and reply.status == "observed":
            doc = json.loads(reply.body)
            doc["body"] = f"{doc.get('body') or ''}\n" + "\n".join(self.IDS)
            return ApiReply("observed", json.dumps(doc).encode(), "application/json", (), 200)
        return reply


class OneEvent(unittest.TestCase):
    def test_one_issue_with_forty_records_is_one_claim_and_keeps_all_observations(self):
        with tempfile.TemporaryDirectory() as tmp:
            pipe, result, _ = run(tmp, world=ManyInOne())
            state = pipe.ledger.read()["state"]
            claims = [c["statement"] for c in state["claims"].values() if c["statement"].startswith("[relation] acme/scanner issue #7")]
            self.assertEqual(len(claims), 1)
            self.assertIn(self_id := ManyInOne.IDS[-1], claims[0])
            self.assertIn(self_id, {o["record"] for o in state["observations"].values()})
            self.assertFalse([n for n in result["categories"]["negative_results"] if n.get("kind") == "relation_claim_cap"])

    def test_the_sentence_counts_what_it_does_not_name(self):
        self.assertTrue(P.named([str(n) for n in range(70)]).endswith("59 and 10 more"))

    def test_a_changed_record_further_on_in_the_list_is_still_followed(self):
        ids = P.S.identifiers(f"names {', '.join([C1, A1])}")
        self.assertEqual(len(ids), 2)


class SameMoment(World):
    def __call__(self, method, host, path, *, params=(), **kw):
        if path == "/rest/json/cvehistory/2.0":
            change = lambda name, t: {"change": {"cveId": C1, "eventName": name, "created": "2026-12-19T10:00:00.000", "sourceIdentifier": "nvd@nist.gov", "details": [{"action": "Added", "type": t, "newValue": "x"}]}}
            return ApiReply("observed", json.dumps({"cveChanges": [change("CVE Modified", "Reference"), change("Initial Analysis", "CPE Configuration")]}).encode(), "application/json", (), 200)
        return super().__call__(method, host, path, params=params, **kw)


class NoContradiction(unittest.TestCase):
    def test_two_events_of_one_moment_are_two_events(self):
        with tempfile.TemporaryDirectory() as tmp:
            pipe, _, _ = run(tmp, world=SameMoment())
            pipe2 = pipe.ledger.read()
            values = [o["value"] for o in pipe2["state"]["observations"].values() if o["field"].startswith("nvd_change:") and o["record"] == C1]
            self.assertEqual(len(values), 2)
            self.assertFalse([g for g in detect(pipe2) if g.type == "version_conflict" and "nvd_change:" in g.question])

    def test_two_values_of_one_field_at_one_moment_still_conflict(self):
        from ngbse.ledger import Ledger
        with tempfile.TemporaryDirectory() as tmp:
            led = Ledger.create(Path(tmp) / "j.sqlite")
            led.append("run", "run_started", {"question": "q", "scope": "s", "max_calls": 4, "mode": "live"})
            led.append("src:1", "source_registered", {"publisher": "p", "reference": "https://a.example/1", "origin": "o", "kind": "external"})
            for n, value in enumerate(("low", "high")):
                led.append(f"attempt:{n}", "attempt_started", {"source_id": "src:1", "query": f"q{n}", "seed_id": None})
                led.append(f"obs:{n}", "observation_recorded", {"attempt_id": f"attempt:{n}", "record": C1, "field": "severity", "value": value, "version_at": "2026-12-19T10:00:00+00:00", "locator": "https://a.example/1"})
                led.append(f"attempt:{n}:finish", "attempt_finished", {"attempt_id": f"attempt:{n}", "status": "observed"})
            self.assertIn("version_conflict", {g.type for g in detect(led.read())})


class NextStep(unittest.TestCase):
    def test_a_change_at_nvd_or_in_the_cve_record_has_a_step(self):
        q = {"type": "temporal_change", "records": [C1], "cve": C1, "field": "cna_affected", "versions": ["2026-12-19T10:00:00+00:00", "2026-12-20T10:00:00+00:00"]}
        self.assertEqual([s["task"]["route"] for s in P.follow_up_steps({**q, "origin": "nvd"})], ["nvd-history"])
        self.assertEqual([s["task"]["route"] for s in P.follow_up_steps({**q, "origin": "cve-program"})], ["cve-history"])
        self.assertEqual(P.follow_up_steps({**q, "origin": "first-epss"}), [])


class Comparing(unittest.TestCase):
    SEEN = {"CVE-2026-1": {"at": "2026-12-26T00:00:00+00:00", "run": "r", "capture": "c", "publication": "p", "followed": False}}

    def test_only_what_came_after_the_first_run_is_a_case(self):
        rows = E.compare([{"id": "before", "at": "2026-12-25T10:00:00Z", "cves": ["CVE-2026-1"]}, {"id": "after", "at": "2026-12-26T12:00:00Z", "cves": ["CVE-2026-1", "CVE-2026-2"]},
                          {"id": "missed", "at": "2026-12-26T12:00:00Z", "cves": ["CVE-2026-9"]}, {"id": "nameless", "at": "2026-12-26T12:00:00Z", "cves": []}], self.SEEN, "2026-12-25T20:00:00+00:00")
        self.assertEqual([(r["id"], r["outcome"], r["hours_before"]) for r in rows], [("after", "read_before", 12.0), ("missed", "not_read", None), ("nameless", "no_number_given", None)])
        self.assertEqual(E.compare([{"id": "x", "at": "2026-12-25T21:00:00Z", "cves": ["CVE-2026-1"]}], self.SEEN, "2026-12-25T20:00:00+00:00")[0]["outcome"], "read_after")

    def test_the_moment_comes_from_the_capture_and_only_of_a_verified_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            pipe, _, _ = run(tmp, world=Published([commit(1, [cve("CVE-2026-90001", at="2020-01-01T00:00:00Z")])]))
            seen, used, refused = E.first_reads([pipe.dir])
            manifest = json.loads((pipe.dir / "captures" / "manifest.json").read_text())
            self.assertIn(seen["CVE-2026-90001"]["at"], {m["retrieved_at"] for m in manifest})
            self.assertEqual((len(used), refused), (1, []))
            self.assertEqual(E.first_reads([pipe.dir], verify=lambda d: {"ok": False}), ({}, [], [pipe.dir.name]))

    def test_a_time_without_a_zone_is_refused(self):
        with self.assertRaises(ValueError):
            E.when("2026-12-25T10:00:00")


class RefusedSource(unittest.TestCase):
    def test_a_refused_source_in_a_dossier_check_does_not_stop_the_report(self):
        """Live on 25 December 2026: one of two captures had no hash, and the whole run ended without a report."""
        import sil_readable as R
        with tempfile.TemporaryDirectory() as tmp:
            pipe, result, _ = run(tmp, world=Published([]))
            result["categories"]["nuanced_or_refuted_prior_findings"] = [{"case": "SIL-X", "register_claim": "A statement", "status": "not_confirmed", "captures": ["a" * 64, None]}]
            self.assertIn("| SIL-X | A statement | not confirmed | `aaaaaaaaaaaaaaaa` |", R.render(result, pipe.dir))


if __name__ == "__main__":
    unittest.main()
