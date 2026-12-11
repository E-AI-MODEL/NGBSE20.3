import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from ngbse.discovery import SearchResult, configure, search, import_search, review, register_reviewed, reserve, abandon
from ngbse.discovery_adapters import datacite, exa_receipt, firecrawl_receipt
from ngbse.discovery_contract import safe_url
from ngbse.ledger import Ledger
from ngbse.public_transport import Download, download_datacite


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.ledger = Ledger.create(Path(temp.name) / "research.sqlite")
        self.ledger.append("run", "run_started", {"question": "Find primary datasets", "scope": "Public metadata",
                          "max_calls": 1, "mode": "fixture"})
        configure(self.ledger, providers=["datacite", "exa", "firecrawl"], max_searches=3)

    def state(self):
        return Ledger(self.ledger.path).read()["state"]

    def hit(self, url="https://data.example.org/report", title="Dataset"):
        return {"url": url, "title": title}

    def execute(self, adapter, provider="datacite", query="open datasets", limit=5):
        return search(self.ledger, adapter, provider=provider, query=query, basis=["run"], limit=limit)

    def test_candidate_not_evidence_or_source(self):
        result = self.execute(lambda *_: SearchResult("observed", [self.hit()]))
        self.assertEqual(result["status"], "observed")
        s = self.state()
        self.assertEqual(len(s["source_candidates"]), 1)
        self.assertEqual(s["sources"], {})
        self.assertEqual(s["observations"], {})
        self.assertEqual(s["attempts"], {})

    def test_two_providers_one_candidate_two_sightings(self):
        self.execute(lambda *_: SearchResult("observed", [self.hit()]))
        import_search(self.ledger, SearchResult("observed", [self.hit(title="Alternative title")]),
                      provider="exa", query="open datasets", basis=["run"])
        s = self.state()
        candidate, = s["source_candidates"].values()
        self.assertEqual([x["provider"] for x in candidate["sightings"]], ["datacite", "exa"])
        self.assertEqual({x["mode"] for x in s["discovery_searches"].values()}, {"executed", "imported"})

    def test_scope_and_budget_before_callback(self):
        callback = Mock(return_value=SearchResult("no_result", []))
        with self.assertRaises(ValueError):
            self.execute(callback, provider="unapproved")
        callback.assert_not_called()
        for i in range(3):
            self.execute(callback, query=f"query {i}")
        with self.assertRaises(ValueError):
            self.execute(callback, query="over budget")
        self.assertEqual(callback.call_count, 3)

    def test_duplicate_search_not_executed(self):
        callback = Mock(return_value=SearchResult("no_result", []))
        self.execute(callback)
        with self.assertRaises(ValueError):
            self.execute(callback)
        callback.assert_called_once()

    def test_bad_rows_accounted_without_raw_secret(self):
        result = self.execute(lambda *_: SearchResult("observed", [self.hit(), self.hit(),
            self.hit("https://data.example.org/report?token=secret"), {"arbitrary": "secret"}, self.hit(title="")]))
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["received"], 5)
        self.assertEqual([x["reason"] for x in result["rejected"]],
                         ["duplicate", "invalid_url", "invalid_shape", "invalid_title"])
        self.assertNotIn("secret", str(self.state()))

    def test_empty_failure_and_over_limit_distinct(self):
        self.assertEqual(self.execute(lambda *_: SearchResult("observed", []))["status"], "no_result")
        self.assertEqual(self.execute(lambda *_: SearchResult("rate_limited", []), query="other")["status"], "rate_limited")
        self.assertEqual(self.execute(lambda *_: SearchResult("observed", [self.hit()] * 6),
                                      query="third")["status"], "error")

    def test_review_and_registration_are_explicit(self):
        self.execute(lambda *_: SearchResult("observed", [self.hit()]))
        cid, = self.state()["source_candidates"]
        with self.assertRaises(ValueError):
            register_reviewed(self.ledger, cid, source_id="s", publisher="P")
        review(self.ledger, cid, status="shortlisted", reason="Relevant source")
        review(self.ledger, cid, status="deferred", reason="Need access")
        with self.assertRaises(ValueError):
            register_reviewed(self.ledger, cid, source_id="s", publisher="P")
        review(self.ledger, cid, status="shortlisted", reason="Review complete")
        register_reviewed(self.ledger, cid, source_id="s", publisher="P")
        s = self.state()
        self.assertEqual(s["sources"]["s"]["kind"], "unverified")
        self.assertIsNone(s["sources"]["s"]["origin"])
        self.assertEqual(len(s["source_reviews"][cid]), 3)
        self.assertEqual(s["observations"], {})
        self.assertEqual(s["discovery_links"][cid]["source_id"], "s")

    def test_invalid_basis_rejected_before_provider(self):
        callback = Mock()
        with self.assertRaises(ValueError):
            search(self.ledger, callback, provider="datacite", query="topic", basis=["invented"])
        callback.assert_not_called()

    def test_interrupted_search_not_repeated_automatically(self):
        def interrupt(*args):
            raise KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt):
            self.execute(interrupt)
        sid, = self.state()["discovery_searches"]
        self.assertEqual(self.state()["discovery_searches"][sid]["status"], "pending")
        with self.assertRaises(ValueError):
            self.execute(Mock(), query="other")
        with self.assertRaises(ValueError):
            abandon(self.ledger, sid)
        abandon(self.ledger, sid, worker_stopped=True)
        self.assertEqual(self.state()["discovery_searches"][sid]["status"], "interrupted")

    def test_provider_error_not_exported(self):
        result = self.execute(Mock(side_effect=RuntimeError("secret")))
        self.assertEqual(result["status"], "error")
        self.assertNotIn("secret", str(self.state()))

    def test_unsafe_url_shapes(self):
        for url in ("http://example.org/a", "https://127.0.0.1/a", "https://user@example.org/a",
                    "https://example.org/a?token=x", "https://example.org/a#part", "file:///etc/passwd"):
            self.assertFalse(safe_url(url))
        self.assertTrue(safe_url("https://doi.org/10.1234/abc"))

    def test_datacite_metadata_and_invalid_row(self):
        doc = {"data": [{"id": "10.1234/test", "attributes": {"titles": [{"title": "Open dataset"}]}},
                        {"id": "invalid"}]}
        reply = Download("observed", json.dumps(doc).encode())
        transport = Mock(return_value=reply)
        result = datacite("education", 2, transport=transport)
        self.assertEqual(result.hits[0], self.hit("https://doi.org/10.1234/test", "Open dataset"))
        self.assertIsNone(result.hits[1])
        transport.assert_called_once_with("education", 2)

    def test_exa_receipt_does_not_import_highlight_links(self):
        raw = {"text": "Title: First\nURL: https://data.example.org/one\nHighlights:\nhttps://other.example.org/\n---\nTitle: Second\nURL: https://data.example.org/two"}
        self.assertEqual(len(exa_receipt(raw).hits), 2)
        self.assertEqual(exa_receipt({"text": "unknown format"}).status, "error")

    def test_firecrawl_receipt_only_web(self):
        result = firecrawl_receipt({"success": True, "data": {"web": [self.hit()],
                                                                "alexandria": [{"name": "tool"}]}})
        self.assertEqual(result.hits, [self.hit()])
        self.assertEqual(firecrawl_receipt({"success": False}).status, "error")

    @patch("ngbse.public_transport._worker")
    def test_keyless_search_fixed_worker_args(self, worker):
        worker.return_value = Download("observed", b"{}")
        self.assertEqual(download_datacite("a&b=1", 3).status, "observed")
        worker.assert_called_once_with(["--datacite", "a&b=1", "3"])
        self.assertEqual(download_datacite("x", 100).status, "blocked")

    def test_partial_provider_status_preserved_without_rejected_rows(self):
        result = self.execute(lambda *_: SearchResult("partial", [self.hit()]))
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["rejected"], [])
        self.assertEqual(self.state()["discovery_searches"][result["search_id"]]["status"], "partial")
        result = self.execute(lambda *_: SearchResult("partial", []), query="another")
        self.assertEqual(result["status"], "partial")

    def test_provider_warning_preserved(self):
        result = firecrawl_receipt({"success": True, "warning": "partial response",
                                   "data": {"web": [self.hit()]}})
        self.assertEqual(result.status, "partial")

    def test_connected_receipt_examples_reach_ledger(self):
        # Minimal title/URL excerpts of actual connected search results observed
        # on 2026-12-11. Replayed fixtures, not a live connector call in CI.
        exa = {"text": "Title: Chronic Absenteeism Data | Ed Data Express\nURL: https://eddataexpress.ed.gov/resources/reports-and-files/chronic-absenteeism-data\n---\nTitle: Student Attendance | E2C Hub - Mass.gov\nURL: https://educationtocareer.data.mass.gov/Students-and-Teachers/Student-Attendance/ak6h-9k7x"}
        fire = {"success": True, "data": {"web": [
            self.hit("https://data.fs.usda.gov/geodata/rastergateway/treecanopycover/", "Tree Canopy Cover Datasets"),
            self.hit("https://data.cityofnewyork.us/Environment/NYC-Urban-Tree-Canopy-Assessment-Metrics-2010/hnxz-kkn5",
                     "NYC Urban Tree Canopy Assessment Metrics 2010")]}}
        import_search(self.ledger, exa_receipt(exa), provider="exa", query="public school attendance datasets", basis=["run"])
        import_search(self.ledger, firecrawl_receipt(fire), provider="firecrawl", query="urban tree canopy datasets", basis=["run"])
        state = self.state()
        self.assertEqual(len(state["source_candidates"]), 4)
        self.assertEqual(state["sources"], {})
        self.assertEqual(state["observations"], {})
        self.assertEqual({s["mode"] for s in state["discovery_searches"].values()}, {"imported"})
