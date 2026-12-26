"""What a list of affected versions says, on the real versions of 25 December 2026 and on forms that must not be mixed up."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "experiments" / "sil-reproduction"), str(ROOT / "tests"), str(ROOT)]
import sil_meaning as M  # noqa: E402
import sil_pipeline as P  # noqa: E402
import sil_verify as V  # noqa: E402
from sil_fixture_world import C1, World, install_kev_and_cna  # noqa: E402
from test_sil_pipeline import run  # noqa: E402

REAL = json.loads((ROOT / "docs" / "sil-meaning" / "versions.json").read_text())["versions"]


def steps(record):
    return M.history([v for v in REAL if v["record"] == record])


def entry(default=None, *versions, product="P", package=None):
    return [["V", product, package, [json.dumps(v) for v in versions]]], [["V", product, package, default]] if default else None


def says(default=None, *versions):
    return M.read(*entry(default, *versions))[0]["says"]


BAD = {"status": "affected", "version": "1.0"}
FIX = {"status": "unaffected", "version": "5", "lessThan": "*", "versionType": "rpm"}


class Reading(unittest.TestCase):
    def test_the_default_status_decides_about_the_rest(self):
        for default, versions, told in (("affected", (), "all"), ("unaffected", (), "none"), (None, (), "nothing"), ("unknown", (), "nothing"), ("affected", (FIX,), "fixed_from"),
                                        ("unaffected", (FIX,), "none"), ("unaffected", (BAD,), "listed"), (None, (BAD,), "listed_open"), ("affected", (BAD,), "all"),
                                        ("affected", ({"status": "unaffected", "version": "2.0"},), "except"), (None, (FIX,), "safe_open"), ("affected", (BAD, FIX), "except")):
            self.assertEqual(says(default, *versions), told, (default, versions))

    def test_what_the_rules_do_not_settle_is_not_guessed(self):
        self.assertEqual(says("affected", {**BAD, "changes": [{"at": "2.0", "status": "unaffected"}]}), "unclear")
        self.assertEqual(says("affected", {"status": "unknown", "version": "3"}), "unclear")
        rows, _ = entry("affected")
        self.assertEqual(M.read(rows, [["V", "P", None, "affected"], ["V", "P", None, "unaffected"]])[0]["says"], "unclear")

    def test_another_name_order_or_notation_is_no_other_statement(self):
        a, b = M.read(*entry("affected", FIX, package="op")), M.read(*entry("affected", FIX, package="group/op"))
        self.assertEqual([c["kind"] for c in M.changes(a, b)], ["renamed"])
        self.assertEqual(M.changes(a, a[::-1]), [])
        # An affected version that the default already covers adds nothing.
        self.assertEqual(M.changes(M.read(*entry("affected")), M.read(*entry("affected", BAD))), [])

    def test_opposites_are_seen(self):
        kinds = lambda x, y: [c["kind"] for c in M.changes(M.read(*x), M.read(*y))]
        every, none, listed, fixed = entry("affected"), entry("unaffected"), entry("unaffected", BAD), entry("affected", FIX)
        self.assertEqual([kinds(*p) for p in ((every, none), (none, every), (listed, every), (every, fixed), (fixed, every), (listed, none))],
                         [["now_not_affected"], ["now_affected"], ["versions_gone"], ["fix_named"], ["fix_gone"], ["now_not_affected"]])


class RedHat(unittest.TestCase):
    """CVE-2026-134923: from rejected to fourteen fixed builds, in the values that the record itself held."""

    def test_every_change_of_meaning_is_named_and_a_repeat_is_not(self):
        told = [(s["at"][:16], s["matchable"], sorted({c["kind"] for c in s["changes"]})) for s in steps("CVE-2026-134923")]
        self.assertEqual(told, [("2026-11-30T05:14", "none", []), ("2026-12-12T18:21", "listed", ["added"]), ("2026-12-12T19:19", "default", ["versions_gone"]),
                                ("2026-12-17T10:56", "default", ["now_not_affected"]), ("2026-12-21T00:03", "default", ["added"]), ("2026-12-21T06:02", "default", ["fix_named"]),
                                ("2026-12-24T23:45", "listed", ["fix_everywhere"])])

    def test_one_package_was_turned_around(self):
        [c] = next(s for s in steps("CVE-2026-134923") if s["at"].startswith("2026-12-17"))["changes"]
        self.assertEqual((c["name"], c["before"], c["after"]), ("self-node-remediation-rhel8-operator", [["all", []]], [["none", []]]))

    def test_the_time_without_a_version_to_compare(self):
        self.assertEqual([[a[:16], b[:16]] for a, b in M.periods(steps("CVE-2026-134923"))], [["2026-12-12T19:19", "2026-12-24T23:45"]])
        self.assertEqual(M.periods(steps("CVE-2026-134923")[:4])[-1][1], None)

    def test_versions_that_were_replaced_within_minutes(self):
        last = steps("CVE-2026-150432")[-1]
        self.assertEqual({(c["kind"], tuple(c["before"][0][1]), tuple(c["after"][0][1])) for c in last["changes"]},
                         {("other_versions", ("3.0.1", "3.1.0", "4.0.0"), ("14.0.0", "14.0.1", "15.0.0", "15.0.1"))})


class RangesThatHoldNoVersion(unittest.TestCase):
    """`version` and `lessThan` are the same. The start counts, the end does not, so nothing is in it. Nearly every Chrome record is written so."""
    EMPTY = {"status": "affected", "version": "2.0", "lessThan": "2.0", "versionType": "custom"}

    def read(self, record):
        v = [v for v in json.loads((ROOT / "docs" / "sil-meaning" / "empty-ranges.json").read_text())["versions"] if v["record"] == record]
        return M.read(v[-1]["affected"], v[-1]["defaults"]), M.history(v)

    def test_chrome_is_not_read_as_a_list_of_versions(self):
        [entry_], steps_ = self.read("CVE-2026-141691")
        self.assertEqual((entry_["says"], entry_["empty"]), ("empty", ["from 159.0.8154.58 and before 159.0.8154.58"]))
        self.assertEqual([(s["at"][:10], s["matchable"], [c["kind"] for c in s["changes"]]) for s in steps_], [("2026-12-08", "empty", []), ("2026-12-23", "empty", ["other_versions"])])
        self.assertEqual(M.periods(steps_), [])          # that is about the default status, another statement

    def test_a_fix_in_such_a_range_excepts_nothing(self):
        [entry_], steps_ = self.read("CVE-2025-27211")
        self.assertEqual((entry_["says"], entry_["versions"], entry_["empty"]), ("all", [], ["from 1.11.0 and before 1.11.0"]))
        self.assertEqual((steps_[0]["matchable"], M.periods(steps_)), ("default", [["2025-08-05T13:26:05.845000+00:00", None]]))

    def test_only_when_all_exceptions_are_empty_the_default_counts_for_everything(self):
        good, real = {**self.EMPTY, "status": "unaffected"}, {"status": "unaffected", "version": "3.0"}
        self.assertEqual([says("affected", *v) for v in ((good,), (good, good), (BAD, good), (good, real))], ["all", "all", "all", "except"])
        self.assertEqual(M.changes(M.read(*entry("affected")), M.read(*entry("affected", good))), [])

    def test_one_such_range_among_others_leaves_the_statement_and_is_named(self):
        [entry_], steps_ = self.read("CVE-2026-107245")
        self.assertEqual((entry_["says"], len(entry_["versions"]), entry_["empty"]), ("listed_open", 5, ["from 23.1.2 and before 23.1.2"]))
        self.assertEqual(steps_[0]["matchable"], "empty")

    def test_only_the_same_start_and_end_counts(self):
        for v in ({"lessThan": "2.1"}, {"lessThan": "2.0.0"}, {"lessThan": None, "lessThanOrEqual": "2.0"}, {"version": "*", "lessThan": "*"}, {"version": "0", "lessThan": "*"}):
            self.assertNotEqual(says("unaffected", {**self.EMPTY, **v}), "empty", v)
        self.assertEqual([says(d, self.EMPTY) for d in ("unaffected", None, "affected")], ["empty", "empty", "all"])

    def test_what_is_not_affected_stays_so_and_unclear_stays_unclear(self):
        good = {**self.EMPTY, "status": "unaffected"}
        self.assertEqual([says(d, good) for d in ("unaffected", None)], ["none", "safe_open"])
        self.assertEqual(M.matchable(M.read(*entry(None, good))), "none")
        self.assertEqual(says("unaffected", {**self.EMPTY, "changes": [{"at": "3.0", "status": "unaffected"}]}), "unclear")

    def test_changes_to_and_from_it(self):
        kinds = lambda x, y: [c["kind"] for c in M.changes(M.read(*x), M.read(*y))]
        empty, real = entry("unaffected", self.EMPTY), entry("unaffected", {**self.EMPTY, "version": "0"})
        self.assertEqual([kinds(empty, real), kinds(real, empty), kinds(empty, entry("affected")), kinds(empty, entry("unaffected"))],
                         [["other_versions"], ["other_versions"], ["versions_gone"], ["now_not_affected"]])


class TwoPackagesOfOneProduct(unittest.TestCase):
    def test_a_change_in_the_first_of_two_is_seen_by_the_check(self):
        """17 December 2026: one of two packages with the same product name was turned around, and the check rejected the whole run."""
        import sil_readable as R
        def doc(first): return {"containers": {"cna": {"affected": [{"vendor": "V", "product": "P", "packageName": "a", "defaultStatus": first}, {"vendor": "V", "product": "P", "packageName": "b", "defaultStatus": "affected"}]}}}
        rows = R.diff_flat(R.flatten_cve5(doc("affected")), R.flatten_cve5(doc("unaffected")))
        self.assertEqual([(r["path"], r["before"], r["after"]) for r in rows], [("affected[V/P, a].defaultStatus", "affected", "unaffected")])
        self.assertTrue(R.CVE5_PATHS["cna_default_status"](rows[0]["path"]))
        twice = {"containers": {"cna": {"affected": [{"vendor": "V", "product": "P", "packageName": "a", "defaultStatus": s} for s in ("affected", "unaffected")]}}}
        self.assertEqual(len([k for k in R.flatten_cve5(twice) if k.endswith("defaultStatus")]), 2)


class InARun(unittest.TestCase):
    def test_a_run_reports_it_and_the_verifier_reads_it_again(self):
        with tempfile.TemporaryDirectory() as tmp:
            world = World()
            install_kev_and_cna(world)
            pipe, result, _ = run(tmp, world=world)
            self.assertTrue(result.get("meaning"))
            checked = V.verify_run(pipe.dir)
            self.assertTrue(checked["ok"], checked["problems"])
            self.assertIn("## What records said about their versions", (pipe.dir / "report.md").read_text())
            doc = json.loads((pipe.dir / "result.json").read_text())
            doc["meaning"][0]["steps"][-1]["matchable"] = "changed"
            (pipe.dir / "result.json").write_text(json.dumps(doc))
            self.assertTrue(any("statement about versions differs" in p for p in V.verify_run(pipe.dir)["problems"]))

    def test_the_moment_of_an_edit_is_no_question(self):
        with tempfile.TemporaryDirectory() as tmp:
            pipe, _, _ = run(tmp)
            entries = json.loads((pipe.dir / "carry.json").read_text())["entries"]
            fields = {(e.get("inquiry") or {}).get("field") for e in entries}
            self.assertFalse(fields & M.BOOKKEEPING, fields)

    def test_two_commits_of_one_party_are_no_change(self):
        o = {"record": C1, "field": "commit_mention:a/b#0123456789ab"}
        self.assertTrue(P.concerns({"type": "claim_evidence", "records": [C1], "claim": "[relation] a/b recorded a commit"}, o))


if __name__ == "__main__":
    unittest.main()
