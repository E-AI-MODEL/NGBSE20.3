import unittest
from ngbse.engine import Source, Observation, investigate


class ResearchTests(unittest.TestCase):
    def setUp(self):
        self.current = Source("current", "publisher", "fixture:current")
        self.archive = Source("archive", "publisher", "fixture:archive")
        self.rows = {"current": Observation("current", "r", "status", "Known", "2026-12-10T19:06:23Z"),
                     "archive": Observation("archive", "r", "status", "Unknown", "2026-12-10T06:11:47Z")}

    def run_case(self, max_calls=2):
        return investigate("r", "status", self.current, self.archive,
                           lambda source, record, field: self.rows.get(source.id), max_calls)

    def test_follow_up(self):
        result = self.run_case()
        self.assertEqual([x["source"]["id"] for x in result["attempts"]], ["current", "archive"])
        self.assertEqual(result["outcome"], "different_versions")
        self.assertEqual(result["gaps"][1]["status"], "open")

    def test_budget(self):
        result = self.run_case(1)
        self.assertEqual(len(result["attempts"]), 1)
        self.assertEqual(result["outcome"], "unresolved")
        self.assertEqual(result["gaps"][0]["reason"], "budget")

    def test_no_result(self):
        del self.rows["archive"]
        result = self.run_case()
        self.assertEqual(result["attempts"][1]["status"], "no_result")
        self.assertEqual(result["outcome"], "unresolved")

    def test_wrong_record(self):
        self.rows["archive"] = Observation("archive", "wrong", "status", "Unknown", "2026-12-09T01:00:00Z")
        result = self.run_case()
        self.assertEqual(result["attempts"][1]["status"], "rejected_scope")
        self.assertEqual(result["outcome"], "unresolved")

    def test_wrong_time(self):
        self.rows["archive"] = Observation("archive", "r", "status", "Unknown", "2026-12-11T00:00:00Z")
        self.assertEqual(self.run_case()["gaps"][0]["reason"], "versions_not_ordered")

    def test_same_value(self):
        self.rows["archive"] = Observation("archive", "r", "status", "Known", "2026-12-09T00:00:00Z")
        self.assertEqual(self.run_case()["outcome"], "same_observed_value")

    def test_provider_error(self):
        def fail(*args):
            raise TimeoutError("do not reveal")
        result = investigate("r", "status", self.current, self.archive, fail)
        self.assertEqual(result["attempts"][0]["status"], "error")
        self.assertEqual(result["outcome"], "unresolved")

    def test_unrelated_sources(self):
        with self.assertRaises(ValueError):
            investigate("r", "status", self.current, Source("other", "other", "fixture:other"), lambda *_: None)

    def test_no_current(self):
        del self.rows["current"]
        result = self.run_case()
        self.assertEqual(len(result["attempts"]), 1)
        self.assertEqual(result["outcome"], "unresolved")

    def test_invalid_budget(self):
        with self.assertRaises(ValueError):
            self.run_case(0)
