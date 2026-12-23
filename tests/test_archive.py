import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ngbse import archive
from ngbse.discovery import SearchResult
from ngbse.ledger import Ledger
from ngbse.orchestrator import Policy, execute
from ngbse.public_transport import ApiReply, ArchiveCapture, Download, download_archive_capture

PAGE = "https://www.example.org/report"
OLD, NEW = "A" * 32, "B" * 32


def rows(*items, header=("timestamp", "original", "mimetype", "digest")):
    return ApiReply("observed", json.dumps([list(header), *map(list, items)]).encode(), "application/json")


LISTED = rows(("20100101000000", "http://www.example.org:80/report", "text/html", OLD),
              ("20110101000000", "http://example.org/report", "text/html", OLD),
              ("20200101000000", "https://www.example.org/report", "text/html", NEW))


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def run_with(self, status, actions=5, detail=None):
        ledger = Ledger.create(self.dir / "run.sqlite")
        execute(ledger, "annual water report", scope="test", policy=Policy(max_actions=actions, max_rounds=1), open_discovery=True,
                providers={"fixed": lambda q, n: SearchResult("observed", [{"url": PAGE, "title": "Report"}])},
                open_transport=lambda e: Download(status, b"live water text" if status == "observed" else None,
                                                  "text/plain" if status == "observed" else None, detail))
        return ledger

    def recover(self, ledger, listed=LISTED, body=b"<p>annual water report</p>", **kw):
        self.asked, self.read = [], []

        def index(url):
            self.asked.append(url)
            return listed

        def fetch(capture, format):
            self.read.append(capture.reference)
            return Download("observed", body) if body else Download("unreachable")
        return archive.recover(ledger, self.dir / "archive.sqlite", index_transport=index, transport=fetch, **kw)

    def test_unreachable_page_is_read_from_the_archive_in_its_own_journal(self):
        ledger = self.run_with("unreachable")
        before = ledger.read()["head"]
        result = self.recover(ledger)
        self.assertEqual(ledger.read()["head"], before)
        self.assertEqual(self.asked, [PAGE])
        self.assertEqual(self.read, ["https://web.archive.org/web/20200101000000id_/https://www.example.org/report",
                                     "https://web.archive.org/web/20110101000000id_/http://example.org/report"])
        self.assertEqual([(c["copies"], c["digest"], c["read"]["status"]) for c in result["pages"][0]["contents"]],
                         [(1, NEW, "partial"), (2, OLD, "partial")])
        self.assertTrue(result["pages"][0]["different_contents_listed"])
        self.assertIn(before["digest"], result["run"])
        state = Ledger(self.dir / "archive.sqlite").read()["state"]
        self.assertEqual({s["origin"] for s in state["sources"].values()}, {PAGE})
        self.assertEqual({s["kind"] for s in state["sources"].values()}, {"unverified"})
        self.assertTrue(all(d["version_at"] is None for d in state["documents"].values()))
        self.assertTrue(result["passages"])
        self.assertEqual(archive.report(Ledger(self.dir / "archive.sqlite")), result)

    def test_only_unreachable_pages_and_only_the_remaining_budget(self):
        for status in ("observed", "blocked", "rate_limited", "error"):
            with self.subTest(status):
                (self.dir / "run.sqlite").unlink(missing_ok=True)
                self.assertEqual(self.recover(self.run_with(status))["status"], "not_needed")
                self.assertEqual(self.asked, [])
        (self.dir / "run.sqlite").unlink()
        self.assertEqual(self.recover(self.run_with("unreachable", actions=3))["status"], "no_budget")
        (self.dir / "run.sqlite").unlink()
        result = self.recover(self.run_with("unreachable", actions=4))
        self.assertEqual((result["actions"], len(self.read)), (2, 1))

    def test_a_redirect_to_another_page_is_known_and_a_refusal_stays_a_refusal(self):
        from ngbse import public_transport as T
        cases = {"https://other.example/": True, "/": True, "http://example.org/new-report": True,
                 "http://example.org/report/": False, "https://www.example.org:443/report": False,
                 "https://example.org/login?next=/report": False, "https://accounts.example.org/x": False,
                 "https://example.org/oauth2/authorize": False, "https://example.org/authors": True,
                 "javascript:alert(1)": False, "https://[bad": False, "": False, None: False}
        for location, elsewhere in cases.items():
            for status in (301, 302, 303, 307, 308, 403, 304):
                with self.subTest(location=location, status=status), patch.object(T, "PinnedHTTPS") as connection:
                    response = connection.return_value.getresponse.return_value
                    response.status, response.getheader = status, lambda name, _=location: _
                    result = T.fetch_once(T.Endpoint("www.example.org", "/report"))
                    known = elsewhere and status not in (403, 304)
                    self.assertEqual((result.status, result.detail), ("blocked", "redirected" if known else None))

    def test_the_worker_keeps_the_redirect_reason(self):
        from ngbse import public_transport as T
        for code, detail in ((T.REDIRECTED, "redirected"), (T.STATUS_CODES["blocked"], None)):
            with patch.object(T.subprocess, "run") as run:
                run.return_value.returncode = code
                result = T.download_open_document(T.Endpoint("www.example.org", "/report"))
            self.assertEqual((result.status, result.detail), ("blocked", detail))

    def test_redirected_page_is_read_from_the_archive(self):
        ledger = self.run_with("blocked", detail="redirected")
        attempt, = ledger.read()["state"]["attempts"].values()
        self.assertEqual((attempt["status"], attempt["reason"]), ("blocked", "retrieval_redirected"))
        self.assertEqual(self.recover(ledger)["status"], "finished")
        self.assertEqual(len(self.read), 2)

    def test_empty_failed_and_unexpected_listings_stay_distinct(self):
        cases = {"no_result": ApiReply("observed", b"[]", "application/json"), "rate_limited": ApiReply("rate_limited"),
                 "unreachable": ApiReply("unreachable"), "error": rows(header=("other",))}
        for status, reply in cases.items():
            with self.subTest(status):
                self.assertEqual(archive.index(PAGE, 5, transport=lambda _: reply), SearchResult(status, []))

    def test_other_pages_and_unsafe_addresses_are_not_offered(self):
        other = rows(("20200101000000", "https://evil.example/report", "text/html", OLD),
                     ("20200101000000", PAGE + "?id=1", "text/html", OLD),
                     ("20200101000000", PAGE, "application/pdf", OLD))
        self.assertEqual(archive.index(PAGE, 5, transport=lambda _: other), SearchResult("no_result", []))
        for stamp, url in (("2020", PAGE), ("20200101000000", "https://www.example.org/../x"),
                           ("20200101000000", "ftp://example.org/x"), ("20200101000000", "https://user@example.org/x")):
            with self.assertRaises(ValueError):
                ArchiveCapture(stamp, url)
        self.assertEqual(download_archive_capture("https://web.archive.org/x", "html").status, "blocked")

    def test_one_unusable_row_does_not_discard_the_listing(self):
        site = "https://www.example.org/"
        mixed = rows(("20190101000000", "http://www.example.org", "text/html", OLD),
                     ("20200101000000", site, "text/html", NEW))
        result = archive.index(site, 5, transport=lambda _: mixed)
        self.assertEqual((result.status, len(result.hits)), ("observed", 1))
        self.assertIn(NEW, result.hits[0]["title"])

    def test_more_contents_than_fit_is_partial(self):
        many = rows(*[(f"20{i:02d}0101000000", PAGE, "text/html", chr(65 + i) * 32) for i in range(12)])
        result = archive.index(PAGE, 10, transport=lambda _: many)
        self.assertEqual((result.status, len(result.hits)), ("partial", 10))

    def test_versions_reads_only_the_index(self):
        result = archive.versions(PAGE, self.dir / "v.sqlite", index_transport=lambda _: LISTED)
        self.assertEqual((result["actions"], len(result["pages"][0]["contents"])), (1, 2))
        self.assertTrue(all(c["read"] is None for c in result["pages"][0]["contents"]))

    def test_failed_copy_is_recorded_as_failed(self):
        result = self.recover(self.run_with("unreachable"), body=None)
        self.assertEqual({c["read"]["status"] for c in result["pages"][0]["contents"]}, {"unreachable"})
        self.assertEqual(result["passages"], {})

    def test_requests_are_spaced(self):
        with patch.object(archive, "_LAST", [archive.time.monotonic()]), patch.object(archive.time, "sleep") as sleep:
            archive.spaced(lambda: None)
        self.assertAlmostEqual(sleep.call_args.args[0], archive.SPACING, delta=0.5)


if __name__ == "__main__":
    unittest.main()
