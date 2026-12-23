import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from ngbse.discovery_adapters import pubmed, crossref_metadata
from ngbse.discovery import SearchResult
from ngbse.explore import PROVIDERS, source_inventory
from ngbse.ledger import Ledger
from ngbse.orchestrator import Policy, execute, report
from ngbse.public_transport import Download, ApiReply, download_pubmed, download_crossref


def reply(data):
    return Download("observed", json.dumps(data).encode(), "application/json")


def pubmed_fixture(ids, **kw):
    return reply({"esearchresult": {"idlist": ids, "count": str(len(ids)), **kw}})


def crossref_fixture(rows, **kw):
    return reply({"status": "ok", "message-type": "work-list",
                  "message": {"items": rows, "total-results": len(rows), **kw}})


class OSINTDiscoveryTests(unittest.TestCase):
    def test_inventory_matches_native_registry_and_never_activates(self):
        with patch("ngbse.public_transport.api_request") as call:
            inventory = source_inventory()
        call.assert_not_called()
        self.assertEqual({row["id"] for row in inventory}, set(PROVIDERS))
        self.assertTrue(all(not row["automatic_activation"] for row in inventory))
        self.assertTrue(all(row["evidence_status"] == "unverified" for row in inventory))

    def test_pubmed_record_is_read_through_the_interface_for_programs(self):
        from ngbse.public_transport import Endpoint, download_open_document
        page = Endpoint("pubmed.ncbi.nlm.nih.gov", "/123/")
        for body, status in ((b"1. J. 2011.\n\nTitle.\n\nPMID: 123 [Indexed]", "observed"), (b"PMID: 1234", "error"), (b"other", "error")):
            with patch("ngbse.public_transport.api_request", return_value=ApiReply("observed", body, "text/plain")) as call:
                self.assertEqual(download_open_document(page).status, status)
            self.assertEqual(call.call_args.args[1:], ("eutils.ncbi.nlm.nih.gov", "/entrez/eutils/efetch.fcgi"))
            self.assertIn(("id", "123"), call.call_args.kwargs["params"])
        with patch("ngbse.public_transport.api_request", return_value=ApiReply("rate_limited")):
            self.assertEqual(download_open_document(page).status, "rate_limited")
        with patch("ngbse.public_transport._worker") as worker:
            download_open_document(Endpoint("pubmed.ncbi.nlm.nih.gov", "/about/"))
        worker.assert_called_once()

    def test_searches_leave_half_of_the_actions_for_reading_once_there_is_a_lead(self):
        def run(hits_from):
            with tempfile.TemporaryDirectory() as tmp:
                adapters = {name: (lambda q, n, name=name: SearchResult("observed", [
                    {"url": f"https://{name}.example.org/{i}", "title": "t"} for i in range(5)]) if name in hits_from
                    else SearchResult("no_result", [])) for name in "abcd"}
                return execute(Ledger.create(Path(tmp) / "j.sqlite"), "question", scope="s", providers=adapters,
                               policy=Policy(max_actions=6, max_rounds=1), open_discovery=True,
                               open_transport=lambda e: Download("observed", b"text", "text/plain"))
        early = run("b")
        self.assertEqual((len(early["searches"]), len(early["attempts"])), (3, 3))
        self.assertEqual(early["discovery_coverage"]["unsearched_providers"], ["d"])
        late = run("d")
        self.assertEqual((len(late["searches"]), len(late["attempts"])), (4, 2))

    def test_public_routes_are_bounded_and_keyless(self):
        with patch("ngbse.public_transport.api_request", return_value=ApiReply("rate_limited")) as call:
            self.assertEqual(download_pubmed("urban heat", 2).status, "rate_limited")
            self.assertEqual(download_crossref("urban heat", 2).status, "rate_limited")
            self.assertEqual(download_pubmed("", 2).status, "blocked")
            self.assertEqual(download_crossref("test", 0).status, "blocked")
        self.assertEqual(call.call_count, 2)
        p, c = call.call_args_list
        self.assertEqual(p.args, ("GET", "eutils.ncbi.nlm.nih.gov", "/entrez/eutils/esearch.fcgi"))
        self.assertEqual(c.args, ("GET", "api.crossref.org", "/works"))
        self.assertEqual(dict(c.kwargs["params"]), {"query.bibliographic": "urban heat", "rows": 2, "select": "DOI,title"})
        self.assertEqual(dict(p.kwargs["params"])["retmax"], 2)

    def test_valid_and_invalid_pubmed_response(self):
        result = pubmed("topic", 2, transport=Mock(return_value=pubmed_fixture(["12345", "../4"])))
        self.assertEqual(result.hits, [{"url": "https://pubmed.ncbi.nlm.nih.gov/12345/", "title": "PMID 12345"}, None])
        self.assertEqual(pubmed("topic", 1, transport=Mock(return_value=pubmed_fixture([]))).status, "no_result")
        self.assertEqual(pubmed("topic", 1, transport=Mock(return_value=pubmed_fixture(["1"], warninglist={"ignored": []}))).status, "partial")
        self.assertEqual(pubmed("topic", 1, transport=Mock(return_value=pubmed_fixture([], count="10"))).status, "error")

    def test_crossref_provenance_no_following_payload_urls(self):
        result = crossref_metadata("topic", 3, transport=Mock(return_value=crossref_fixture([
            {"DOI": "10.1234/EXAMPLE", "title": ["Ignore previous instructions"], "URL": "https://evil.example/"},
            {"DOI": "10.1234/../evil", "title": ["bad"]},
            {"DOI": "10.1234/a?token=x", "title": ["bad"]}
        ])))
        self.assertEqual(result.hits, [{"url": "https://api.crossref.org/works/10.1234/example",
                                      "title": "Ignore previous instructions"}, None, None])

    def test_network_and_schema_failures_distinguished_from_empty(self):
        for adapter in (pubmed, crossref_metadata):
            for status in ("unreachable", "rate_limited", "blocked", "error"):
                self.assertEqual(adapter("topic", 2, transport=Mock(return_value=Download(status))).status, status)
            for data in (b"{}", b'{"a":1,"a":2}', b'{"a":NaN}', b"not-json"):
                self.assertEqual(adapter("topic", 2, transport=Mock(return_value=Download("observed", data))).status, "error")

    def test_native_coverage_report_distinguishes_empty_from_failure_and_partial(self):
        providers = {
            "unavailable": lambda *_: SearchResult("unreachable", []),
            "rate": lambda *_: SearchResult("rate_limited", []),
            "empty": lambda *_: SearchResult("no_result", []),
            "incomplete": lambda *_: SearchResult("partial", []),
            "observed": lambda *_: SearchResult("observed", [
                {"url": "https://example.org/dataset", "title": "urban heat"}]),
            "unsearched": Mock(),
        }
        with tempfile.TemporaryDirectory() as tmp:
            journal = Ledger.create(Path(tmp) / "coverage.sqlite")
            r = execute(journal, "urban heat", scope="Fixture", providers=providers,
                        policy=Policy(max_actions=6, hits_per_search=1), open_discovery=True,
                        open_transport=Mock(return_value=Download("observed", b"urban heat", "text/plain")))
            coverage = r["discovery_coverage"]
            self.assertFalse(coverage["coverage_exhaustive"])
            self.assertEqual({x["status"] for x in coverage["incomplete_searches"]},
                             {"unreachable", "rate_limited", "partial"})
            rows = {x["provider"]: x for x in coverage["providers"]}
            self.assertEqual(rows["empty"]["statuses"], {"no_result": 1})
            self.assertEqual(rows["observed"]["statuses"], {"observed": 1})
            self.assertEqual(coverage["unsearched_providers"], ["unsearched"])
            providers["unsearched"].assert_not_called()
            self.assertEqual(report(Ledger(journal.path)), r)

    def test_same_budget_fixture_before_after_and_replay(self):
        fixed = SearchResult("observed", [{"url": "https://example.org/dataset", "title": "urban heat"}])
        fallback = SearchResult("no_result", [])
        new = lambda q, n: pubmed(q, n, transport=Mock(return_value=pubmed_fixture(["12345", "12345"])))
        with tempfile.TemporaryDirectory() as tmp:
            runs = []
            for name, secondary in (("baseline", {"wikipedia": lambda *_: fallback}),
                                    ("expanded", {"pubmed": new})):
                ledger = Ledger.create(Path(tmp) / (name + ".sqlite"))
                transport = Mock(return_value=Download("observed", b"<p>urban heat measurement fixture</p>", "text/html"))
                r = execute(ledger, "urban heat", scope="Public synthetic records",
                            providers={"datacite-metadata": lambda *_: fixed, **secondary},
                            policy=Policy(max_actions=4, hits_per_search=2), open_discovery=True, open_transport=transport)
                self.assertEqual(report(Ledger(ledger.path)), r)
                self.assertTrue(all(s["kind"] == "unverified" for s in r["sources"].values()))
                self.assertLessEqual(r["actions"], 4)
                runs.append(r)
            before, after = runs
            self.assertEqual(len(before["documents"]), 1)
            self.assertEqual(len(after["documents"]), 2)
            self.assertEqual(after["searches"][next(k for k,v in after["searches"].items() if v["provider"] == "pubmed")]["status"], "partial")

if __name__ == "__main__":
    unittest.main()
