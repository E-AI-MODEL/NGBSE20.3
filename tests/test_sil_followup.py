"""A carried seed asks its own question. Synthetic world, no network; the plan test reads the committed pilot."""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_sil_pipeline import P, S, DIR, ApiReply, datetime, World, A1, A2, C1, Ledger, config, run  # noqa: E402
import sil_followup_compare as X  # noqa: E402
import sil_seed_lives as L  # noqa: E402
import sil_verify  # noqa: E402
from sil_fixture_world import path_for  # noqa: E402

REF_ADDED = "https://github.com/pypa/advisory-database/tree/main/vulns/left-pad-x/PYSEC-2026-777.yaml"
T1, T2 = "2026-03-02T10:00:00+00:00", "2026-12-18T09:00:00+00:00"


def q(**kw):
    return {"type": "temporal_change", "records": [A1], "cve": C1, "field": "references", "versions": [T1, T2],
            "origin": "github-advisory-database", **kw}


def claim(text, **kw):
    return {"type": "claim_evidence", "records": sorted(set(S.identifiers(text))), "cve": None, "claim": text, **kw}


def cve_world(gained=REF_ADDED, updated="2026-12-17T08:00:00Z"):
    """The CVE record gains `gained` in a program container at `updated`; a later version exists as well."""
    w = World()
    path = S.cvelist_path(C1)

    def doc(at, refs):
        return {"cveMetadata": {"cveId": C1, "state": "PUBLISHED", "assignerShortName": "example", "dateUpdated": at,
                                "datePublished": "2026-03-02T00:00:00Z"},
                "containers": {"cna": {"providerMetadata": {"shortName": "example", "dateUpdated": "2026-03-02T00:00:00Z"},
                                       "references": [{"url": "https://example.org/a"}]},
                               "adp": [{"providerMetadata": {"shortName": "CVE", "dateUpdated": at}, "references": [{"url": u} for u in refs]}]}}
    versions = [("3" * 40, "2026-12-19T23:00:00Z", [gained, "https://example.org/later"]), ("2" * 40, updated, [gained]),
                ("1" * 40, "2026-03-02T10:00:00Z", [])]
    for sha, at, refs in versions:
        w.raw[(sha, path)] = doc(at, refs)
    inner = w.github

    def github(p, params):
        if p == "/repos/CVEProject/cvelistV5/commits" and params.get("path") == path:
            rows = [(s, at) for s, at, _ in versions if at <= params.get("until", "9").replace("+00:00", "Z")]
            return w.ok([{"sha": s, "commit": {"committer": {"date": at}, "message": "1 updated"}} for s, at in rows])
        return inner(p, params)
    w.github = github
    return w


class StepTests(unittest.TestCase):
    def steps(self, question):
        return [(s["task"].get("route") or s["task"]["provider"], s["task"].get("target") or s["task"]["query"]) for s in P.follow_up_steps(question)]

    def test_the_absence_decides_the_source_not_the_record(self):
        record = ("cve-history", f"{C1}@{T2}")
        proposal = ("github-prs", f"repo:github/advisory-database {A1}")
        self.assertEqual(self.steps(q()), [record, proposal])
        self.assertEqual(self.steps(q(field="severity")), [proposal, record])
        self.assertEqual(self.steps(q(cve=None)), [proposal])
        self.assertEqual(self.steps(q(records=[C1], origin="cisa-kev", field="due_date")), [record])
        diff = claim(f"[difference] Along E2 (x), a:{A1} severity=high differs from b:{C1}", cve=C1)
        self.assertEqual(self.steps(diff), [("nvd-history", C1), proposal])
        self.assertEqual(self.steps(claim(f"[relation] {A1} added a reference to PYSEC-2026-777 ({REF_ADDED}) in a revision")),
                         [("osv", A1), ("osv", "PYSEC-2026-777")])
        path = path_for(A1, "2026-03-02T10:00:00Z")
        self.assertEqual(P.follow_up_steps({"type": "expected_temporal", "records": [A1], "field": "severity", "path": path})[0]["task"]["path"], path)

    def test_silent_product_gap_rechecks_only_its_two_histories(self):
        text = f"[silence] The CVE record of {C1} names a product that its own list omits."
        issue = claim(text, cve=C1)
        self.assertEqual(self.steps(issue), [("cve-history", C1), ("nvd-history", C1)])
        self.assertEqual(self.steps(claim(text, cve="CVE-2025-989898")), [])
        self.assertEqual(self.steps(claim(text, cve=C1 + " OR x")), [])
        self.assertEqual(self.steps({**issue, "records": []}), [])
        self.assertEqual(self.steps(claim("[silence] Other question " + C1, cve=C1)), [])
        self.assertEqual(self.steps(claim(text + " https://example.invalid", cve=C1)), self.steps(issue))
        self.assertNotEqual(P.follow_up_steps(issue)[0]["step"], P.follow_up_steps(claim(text + " changed", cve=C1))[0]["step"])

    def test_no_known_source_means_no_search(self):
        for question in (None, q(origin="first-epss", field="epss_percentage"), q(origin="nvd-history", field=f"nvd_change:{T1}"),
                         q(field="commit_mention:a/b"), claim("[model] a candidate"), claim(f"[explanation] {C1} gained x"),
                         {"type": "source_access", "records": [A1]}):
            self.assertEqual(P.follow_up_steps(question), [])

    def test_a_bare_record_number_is_never_the_query(self):
        for question in (q(), q(field="severity"), claim(f"[relation] acme/scanner issue #7 (created x) names {A1}.")):
            for _, target in self.steps(question):
                self.assertNotIn(target, {A1, C1})

    def test_values_from_a_carry_file_are_checked_again(self):
        bad = "GHSA-x repo:other/secret"
        self.assertEqual(P.follow_up_steps(q(records=[bad], cve="CVE-1 OR x")), [])
        self.assertEqual(P.follow_up_steps({"type": "expected_temporal", "records": [A1], "field": "severity", "path": "../../etc/passwd"}), [])
        with self.assertRaises(ValueError):
            P.follow_up_steps(q(versions=["x sort:stars"]))

    def test_a_later_change_is_a_new_question_and_a_party_is_asked_once(self):
        later = q(versions=[T2, "2026-12-19T00:00:00+00:00"])
        self.assertFalse({s["step"] for s in P.follow_up_steps(q())} & {s["step"] for s in P.follow_up_steps(later)})
        names = lambda i: P.follow_up_steps(claim(f"[relation] acme/scanner issue #7 (created x) names {i}."))[0]["step"]
        self.assertEqual(names(A1), names(A2))

    def test_only_the_same_field_concerns_a_change(self):
        self.assertTrue(P.concerns(q(), {"record": A1, "field": "references"}))
        self.assertFalse(P.concerns(q(), {"record": A1, "field": "epss_percentage"}))
        party = claim(f"[relation] acme/scanner issue #7 (created x) names {A1}.")
        self.assertTrue(P.concerns(party, {"record": A2, "field": "issue_state:acme/scanner#9"}))
        self.assertFalse(P.concerns(party, {"record": A1, "field": "severity"}))


class CarriedQuestionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def chain(self, n, world=World, **kw):
        out, prev = [], None
        for i in range(n):
            pipe, result, w = run(self.tmp.name, f"r{i}", world=world(), model=False, previous=prev and str(prev), **kw)
            prev = pipe.dir
            out.append((pipe, result, w, json.loads((pipe.dir / "carry.json").read_text())))
        return out

    def test_question_travels_with_its_values_and_no_weight(self):
        (_, _, _, carry), = self.chain(1)
        entries = {e["question"]: e for e in carry["entries"]}
        change = next(e for x, e in entries.items() if f"{A1} / references between" in x)
        self.assertEqual({k: change["inquiry"][k] for k in ("records", "field", "versions", "origin", "cve")},
                         {"records": [A1], "field": "references", "versions": [T1, T2], "origin": "github-advisory-database", "cve": C1})
        claims = [e for e in carry["entries"] if e["key"].startswith("claim_evidence:")]
        self.assertTrue(claims and all(e["inquiry"]["claim"].startswith("[") for e in claims))
        self.assertFalse(any({"weight", "score", "confidence"} & set(e) for e in carry["entries"]))

    def test_upstream_change_reaches_the_finding_as_a_hypothesis(self):
        (p1, _, _, _), (p2, r2, w2, _) = self.chain(2, cve_world)
        found = [f for f in r2["categories"]["previously_reported"] if f.get("identifier") == A1 and f.get("explanations")]
        self.assertEqual(len(found), 1)
        x, = found[0]["explanations"]
        self.assertEqual((x["added"], x["containers"], x["commit"]), ([REF_ADDED], ["CVE"], "2" * 40))  # not the later version
        s = Ledger(p2.dir / "journal.sqlite").read()["state"]
        self.assertTrue(s["claims"][x["claim"]]["statement"].startswith("[explanation]"))
        self.assertEqual({l["relation"] for l in s["links"] if l["claim_id"] == x["claim"]}, {"context"})
        self.assertFalse(any(g["status"] == "resolved_for_observed_versions" for g in s["gaps"].values()))
        attempt = s["attempts"][s["observations"][x["observations"][0]]["attempt_id"]]
        self.assertEqual(s["gaps"][s["seeds"][attempt["seed_id"]]["gap_id"]]["type"], "carried_seed")
        self.assertIn("Possible origin: " + C1, (p2.dir / "report.md").read_text())
        self.assertTrue(sil_verify.verify_run(p2.dir)["ok"])
        lives = L.lives([p1.dir, p2.dir])["runs"][1]
        self.assertGreaterEqual(lives["lookups_cited_in_repeated_findings"], 1)
        self.assertEqual(lives["lookups_cited_in_findings"], 0)
        # An explanation that the captures do not carry is noticed.
        r = json.loads((p2.dir / "result.json").read_text())
        for f in r["categories"]["previously_reported"]:
            for y in f.get("explanations") or []:
                y["added"] = ["https://example.org/a"]
        (p2.dir / "result.json").write_text(json.dumps(r))
        self.assertTrue(any("possible origin" in x for x in sil_verify.verify_run(p2.dir)["problems"]))

    def test_an_answer_is_kept_when_the_advisory_does_not_return(self):
        p1, _, _ = run(self.tmp.name, "a", world=cve_world(), model=False)
        w = cve_world()
        w.listing = []
        w.commits = {}
        p2, r2, _ = run(self.tmp.name, "b", world=w, model=False, previous=str(p1.dir), cfg=config(max_rounds=1))
        self.assertFalse(any(v["identifier"] == A1 for v in p2.revisions.values()))
        old, = r2["carried_explanations"]
        self.assertEqual((old["identifier"], old["explanations"][0]["added"]), (A1, [REF_ADDED]))
        s = Ledger(p2.dir / "journal.sqlite").read()["state"]
        self.assertEqual({l["relation"] for l in s["links"] if l["claim_id"] == old["explanations"][0]["claim"]}, {"context"})
        self.assertIn("not seen again in this run", (p2.dir / "report.md").read_text())
        self.assertTrue(sil_verify.verify_run(p2.dir)["ok"])
        self.assertEqual(L.lives([p1.dir, p2.dir])["runs"][1]["lookups_naming_an_origin_of_an_older_change"], 1)
        r2["carried_explanations"][0]["explanations"][0]["added"] = ["https://example.org/a"]
        (p2.dir / "result.json").write_text(json.dumps(r2))
        self.assertTrue(any("possible origin" in x for x in sil_verify.verify_run(p2.dir)["problems"]))

    def test_no_explanation_without_the_same_value_in_the_interval(self):
        for world in (lambda: cve_world(gained="https://example.org/other"), lambda: cve_world(updated="2026-12-18T10:00:00Z")):
            with self.subTest(), tempfile.TemporaryDirectory() as tmp:
                p1, _, _ = run(tmp, "a", world=world(), model=False)
                _, r2, _ = run(tmp, "b", world=world(), model=False, previous=str(p1.dir))
                self.assertFalse(any(f.get("explanations") for c in r2["categories"].values() for f in c if isinstance(f, dict)))

    def test_steps_are_not_repeated_and_seeds_expire_although_the_record_returns(self):
        runs = self.chain(7)
        taken = {}
        for pipe, _, _, _ in runs:
            s = Ledger(pipe.dir / "journal.sqlite").read()["state"]
            carried = {g for g, x in s["gaps"].items() if x["type"] == "carried_seed"}
            for g in carried:
                for a in s["gaps"][g]["assessments"]:
                    if m := re.search(r"next step: .* \((\S+)\)$", a["reason"]):
                        taken.setdefault(m.group(1), []).append(pipe.dir.name)
        self.assertTrue(taken)
        self.assertTrue(all(len(v) == 1 for v in taken.values()), taken)
        self.assertIn("expired", set(runs[-1][1]["carry"]["reassessed"].values()) | {"expired" for e in runs[-1][3]["entries"] if e.get("expired")})
        last = {e["key"] for e in runs[-1][3]["entries"] if e.get("expired")}
        again, _, _ = run(self.tmp.name, "again", model=False, previous=str(runs[-1][0].dir))
        self.assertFalse(last & set(again.carry))
        self.assertLessEqual(last, {e["key"] for e in json.loads((again.dir / "carry.json").read_text())["entries"] if e.get("expired")})

    def test_old_questions_do_not_crowd_out_new_ones(self):
        p1, _, _ = run(self.tmp.name, "a", model=False)
        p2, r2, _ = run(self.tmp.name, "b", model=False, previous=str(p1.dir), cfg=config(carry_steps=1))
        first = next(a for a in r2["agenda"] if a.get("executed"))
        carried = lambda rows: [t for t in rows if t.get("reason", "").startswith("carried question")]
        self.assertEqual(len(carried(first["executed"])), 1)
        late = {t.get("target") or t.get("query") for t in carried(first["deferred"])}
        self.assertTrue(late)
        taken = {a["step"] for e in json.loads((p2.dir / "carry.json").read_text())["entries"] for a in e["asked"] if a["run"] == "b"}
        self.assertTrue(any(i["step"] not in taken for i in p2.carry.values() if i.get("step")))

    def test_when_no_old_record_returns_the_questions_are_still_put(self):
        """What the live run of 24 December 2026 showed: new records only, idle steps, and seeds expiring unasked."""
        p1, _, _ = run(self.tmp.name, "a", model=False)
        path = p1.dir / "carry.json"
        carry = json.loads(path.read_text())
        for e in carry["entries"]:
            e["dormant_runs"], e["asked"] = P.CARRY_EXPIRY_RUNS - 1, []
        youngest = carry["entries"][0]
        youngest["dormant_runs"] = 0
        path.write_text(json.dumps(carry))
        steps = {e["key"]: [s["step"] for s in P.follow_up_steps(e["inquiry"])] for e in carry["entries"]}
        prev, put, first = p1.dir, set(), None
        for n in range(8):
            w = World()
            w.listing = []
            p, _, _ = run(self.tmp.name, f"n{n}", world=w, model=False, previous=str(prev), cfg=config(max_rounds=1, carry_steps=2))
            prev, out = p.dir, json.loads((p.dir / "carry.json").read_text())["entries"]
            mine = {i["gap_id"] for i in p.carry.values()}
            self.assertLessEqual(sum(x.get("gap") in mine and x["task"] in {"lookup", "search"} for x in p.trace), 2)   # taken, not merely woken
            put |= {a["step"] for e in out for a in e.get("asked", [])}
            for e in out:
                if e.get("expired") and steps.get(e["key"]):
                    self.assertIn(steps[e["key"]][0], put)
            chosen = [i for i in p.carry.values() if i["state"] == "first_asked"]
            first = first or chosen
            s = Ledger(p.dir / "journal.sqlite").read()["state"]
            for i in chosen:
                last = s["gaps"][i["gap_id"]]["assessments"][-1]
                self.assertEqual((last["status"], last["observation_ids"]), ("open", []))
        self.assertTrue(first and all(i.get("dormant_runs") == P.CARRY_EXPIRY_RUNS - 1 for i in first))  # longest asleep first
        self.assertTrue(any(e.get("expired") and steps.get(e["key"]) for e in out))   # once put, a seed can expire
        self.assertTrue(any(e.get("expired") and not steps.get(e["key"], [1]) for e in out))   # nothing to ask: expires as before

    def test_a_failed_request_leaves_the_step_open(self):
        p1, _, _ = run(self.tmp.name, "a", model=False)
        w = World()
        inner = w.github
        w.github = lambda p, params: ApiReply("unreachable") if "is:pr" in params.get("q", "") or "cvelistV5" in p else inner(p, params)
        p2, _, _ = run(self.tmp.name, "b", world=w, model=False, previous=str(p1.dir))
        tried = {i["step"] for i in p2.carry.values() if i.get("step", "").startswith(("reason:", "cve-history:"))}
        self.assertTrue(tried)
        entries = json.loads((p2.dir / "carry.json").read_text())["entries"]
        self.assertFalse(tried & {a["step"] for e in entries for a in e["asked"]})
        p3, _, _ = run(self.tmp.name, "c", model=False, previous=str(p2.dir))
        self.assertLessEqual(tried, {i.get("step") for i in p3.carry.values()})

    def test_a_refused_file_is_not_a_negative_answer(self):
        """Live run 51587533461: the list of commits arrived, the files were rate limited, and the journal said no_result."""
        p1, _, _ = run(self.tmp.name, "a", world=cve_world(), model=False)
        path = p1.dir / "carry.json"
        carry = json.loads(path.read_text())
        for e in carry["entries"]:
            e["dormant_runs"], e["asked"] = P.CARRY_EXPIRY_RUNS - 1, []
        path.write_text(json.dumps(carry))
        step = f"cve-history:{C1}@{T2}"
        for name, allowed in (("none", 0), ("one", 1)):   # no file, or one of the two versions that the question needs
            with self.subTest(name):
                w, seen = cve_world(), []
                w.listing, w.commits = [], {}

                def transport(method, host, path_, w=w, seen=seen, allowed=allowed, **kw):
                    if host == "raw.githubusercontent.com" and path_.endswith(f"/{C1}.json"):
                        seen.append(path_)
                        if len(seen) > allowed:
                            return ApiReply("rate_limited", http_status=429)
                    return w(method, host, path_, **kw)
                p2, _, _ = run(self.tmp.name, name, world=transport, model=False, previous=str(p1.dir), cfg=config(max_rounds=1))
                s = Ledger(p2.dir / "journal.sqlite").read()["state"]
                status = {a["status"] for a in s["attempts"].values() if a["query"] == f"lookup:cve-history:{C1}@{T2}"}
                self.assertEqual(status, {"observed"} if allowed else {"rate_limited"})
                entries = json.loads((p2.dir / "carry.json").read_text())["entries"]
                self.assertNotIn(step, {a["step"] for e in entries for a in e.get("asked", [])})
                mine = [e for e in entries if e.get("inquiry") and P.follow_up_steps(e["inquiry"])[:1] and P.follow_up_steps(e["inquiry"])[0]["step"] == step]
                self.assertTrue(mine and not any(e.get("expired") for e in mine))
                p3, r3, _ = run(self.tmp.name, name + "-later", world=cve_world(), model=False, previous=str(p2.dir))
                self.assertIn(step, {i.get("step") for i in p3.carry.values()})   # asked again once the files are available

    def test_older_carry_files_are_read_back_from_their_journal_or_counted(self):
        p1, _, _ = run(self.tmp.name, "a", model=False)
        path = p1.dir / "carry.json"
        carry = json.loads(path.read_text())
        for e in carry["entries"]:
            del e["inquiry"], e["asked"]
        carry["entries"][0]["origin_run"] = "../a"
        path.write_text(json.dumps(carry))
        p2, r2, _ = run(self.tmp.name, "b", model=False, previous=str(p1.dir))
        lost = next(n for n in r2["categories"]["negative_results"] if n.get("kind") == "carried_question_unreadable")
        self.assertEqual(lost["keys"], [carry["entries"][0]["key"]])
        self.assertTrue(all(i["inquiry"] for k, i in p2.carry.items() if k not in lost["keys"]))

    def test_model_sees_used_up_questions_but_cannot_keep_a_seed_alive(self):
        p1, _, _ = run(self.tmp.name, "a", model=False)
        path = p1.dir / "carry.json"
        carry = json.loads(path.read_text())
        for e in carry["entries"]:
            e["asked"] = [{"step": s["step"], "run": "a", "status": "no_result"} for s in P.follow_up_steps(e["inquiry"])]
        path.write_text(json.dumps(carry))
        p2, r2, w2 = run(self.tmp.name, "b", previous=str(p1.dir))
        prompts = [json.loads(json.loads(c[5])["messages"][0]["content"]) for c in w2.calls if c[1] == "api.anthropic.com"]
        self.assertTrue(prompts[0]["carried_questions_without_a_next_step"])
        self.assertEqual(set(r2["carry"]["reassessed"].values()), {"dormant"})


class RecordedChainTests(unittest.TestCase):
    def test_plan_on_the_recorded_run(self):
        plan = X.plan()
        self.assertEqual((plan["seeds"], plan["unreadable"], len(plan["old"]), len(plan["new"]), len(plan["questions"])), (165, 0, 19, 41, 19))
        self.assertTrue(all(S.GHSA.fullmatch(r["query"]) or S.CVE.fullmatch(r["query"]) for r in plan["old"]))
        self.assertFalse({t.get("query") for t in plan["new"]} & {r["query"] for r in plan["old"]})
        self.assertEqual(len({(t.get("route"), t.get("target"), t.get("query")) for t in plan["new"]}), 41)

    def test_the_reported_comparison_follows_from_the_committed_bytes(self):
        out = X.score(DIR / "followup")
        count = {arm: tuple(row[k] for k in ("steps", "requests", "questions_asked", "questions_names_record", "questions_holds_changed_value",
                                             "questions_answer_candidates")) for arm, row in out["arms"].items()}
        self.assertEqual(count, {"old": (19, 19, 11, 3, 0, 0), "new": (19, 43, 11, 11, 9, 8)})

    def test_the_pipeline_names_the_origin_on_the_recorded_bytes(self):
        known = {}
        for d in (DIR / "pilot" / X.EVIDENCE / "captures", DIR / "followup" / "captures"):
            for m in json.loads((d / "manifest.json").read_text()):
                if m["status"] == "observed":
                    known[m["url"]] = (d / f"{m['sha256']}.bin", m["media_type"])

        def transport(method, host, path, *, params=(), **kw):
            url = f"https://{host}{path}" + ("?" + "&".join(f"{k}={v}" for k, v in params) if params else "")
            if url not in known:
                return ApiReply("unreachable")
            return ApiReply("observed", known[url][0].read_bytes(), known[url][1], (), 200)
        questions = X.plan()["questions"]
        state = L.load(DIR / "pilot" / X.EVIDENCE)["state"]
        with tempfile.TemporaryDirectory() as tmp:
            pipe = P.Pipeline(P.load_config(DIR / "sil-config.json"), Path(tmp) / "x", reference=datetime.fromisoformat("2026-12-21T04:01:43+00:00"),
                              transport=transport, sleep=lambda s: None)
            for q_ in questions.values():
                source = next((x["reference"] for x in state["sources"].values() if x["reference"].endswith(f"/{q_['record']}.json")
                               and "/commits/main/" in x["reference"]), None)
                if source:
                    pipe.lookup("history", q_["record"], path=source.split("/commits/main/")[1])
                    pipe.lookup("cve-history", f"{q_['cve']}@{q_['until']}")
            pipe.detect_revisions()
            pipe.explain()
            found = {k.split("@")[0]: x for k, (x,) in pipe.explanations.items()}
        scored = {k.split("@")[0] for k, row in X.score(DIR / "followup")["table"].items() if row["new"]["answer_candidates"]}
        self.assertEqual(set(found) - X.PRACTICE, scored)
        self.assertEqual({c for r in scored for c in found[r]["containers"]}, {"Linux"})


if __name__ == "__main__":
    unittest.main()
