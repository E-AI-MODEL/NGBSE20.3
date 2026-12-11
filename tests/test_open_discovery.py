import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from ngbse.discovery import SearchResult
from ngbse.discovery_adapters import datacite_sources, wikipedia
from ngbse.ledger import Ledger
from ngbse.open_contract import endpoint_for
from ngbse.orchestrator import Policy, execute, report
from ngbse.public_transport import Download, Endpoint, download_open_document, download_wikipedia


class OpenDiscoveryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.ledger = Ledger.create(Path(temp.name) / "run.sqlite")

    @staticmethod
    def hit(url, title="water measurement"):
        return {"url": url, "title": title}

    def run_open(self, hits, transport, **kwargs):
        return execute(self.ledger, "water measurement", scope="Public synthetic records",
                       providers={"index": Mock(return_value=SearchResult("observed", hits))},
                       policy=Policy(max_actions=kwargs.pop("actions", 5)), open_discovery=True,
                       open_transport=transport, **kwargs)

    def test_discovered_hosts_not_preconfigured_and_mime_not_filename(self):
        urls = ["https://first.example.org/report", "https://new.example.net/table.html"]
        transport = Mock(side_effect=[
            Download("observed", b"<p>water measurement</p>", "text/html"),
            Download("observed", b'{"measurement": 12, "water": "river"}', "application/json")])
        r = self.run_open([self.hit(u) for u in urls], transport)
        self.assertEqual([x.args[0].reference for x in transport.call_args_list], urls)
        self.assertEqual(r["actions"], 3)
        self.assertEqual(len(r["admitted_sources"]), 2)
        self.assertEqual({d["format"] for d in r["documents"].values()}, {"html", "json"})
        self.assertEqual({a["status"] for a in r["attempts"].values()}, {"partial"})
        self.assertEqual(len(r["discovery_links"]), 2)
        self.assertTrue(all(s["kind"] == "unverified" and s["origin"] is None for s in r["sources"].values()))
        self.assertTrue(r["passages"])
        self.assertEqual(r["model_jobs"], {})
        self.assertEqual(report(Ledger(self.ledger.path)), r)

    def test_default_does_not_fetch_discovered_sources(self):
        transport = Mock()
        r = execute(self.ledger, "water measurement", scope="Fixture",
                    providers={"index": Mock(return_value=SearchResult("observed", [
                        self.hit("https://new.example.org/report")]))}, open_transport=transport)
        transport.assert_not_called()
        self.assertFalse(r.get("open_discovery", False))

    def test_malformed_reference_and_budget_leave_agenda(self):
        transport = Mock(return_value=Download("observed", b"water measurement", "text/plain"))
        hits = [self.hit("https://one.example.org/path/../x"),
                self.hit("https://one.example.org/path/%2e%2e/x"),
                self.hit("https://one.example.org/path//x"),
                self.hit("https://two.example.org/path"),
                self.hit("https://three.example.org/path")]
        r = self.run_open(hits, transport, actions=2)
        transport.assert_called_once_with(Endpoint("two.example.org", "/path"))
        self.assertEqual(r["actions"], 2)
        self.assertEqual([x["status"] for x in r["agenda"]].count("deferred"), 4)
        self.assertEqual(len(r["admitted_sources"]), 1)

    def test_discovery_cannot_spend_last_action_before_retrieval(self):
        first = Mock(return_value=SearchResult("observed", [self.hit("https://one.example.org/result")]))
        second = Mock()
        transport = Mock(return_value=Download("observed", b"water measurement", "text/plain"))
        r = execute(self.ledger, "water measurement", scope="Fixture", providers={"first": first, "second": second},
                    policy=Policy(max_actions=2), open_discovery=True, open_transport=transport)
        second.assert_not_called()
        transport.assert_called_once()
        self.assertEqual(r["reason"], "action_budget")

    def test_bad_mime_does_not_create_document(self):
        transport = Mock(return_value=Download("observed", b"some bytes", "application/pdf"))
        r = self.run_open([self.hit("https://other.example.org/file")], transport)
        self.assertEqual(next(iter(r["attempts"].values()))["status"], "error")
        self.assertEqual(r["documents"], {})

    def test_blocked_transport_is_recorded(self):
        r = self.run_open([self.hit("https://other.example.org/file")], Mock(return_value=Download("blocked")))
        self.assertEqual(r["agenda"][0]["status"], "blocked")
        self.assertEqual(r["documents"], {})
        self.assertTrue(r["current_gaps"])

    def test_ledger_rejects_unadmitted_auto_attempt(self):
        def search(q, limit):
            self.ledger.append("forged", "source_registered",
                               {"publisher": "P", "reference": "https://other.example.org/file",
                                "origin": None, "kind": "unverified"})
            with self.assertRaises(ValueError):
                self.ledger.append("forged-attempt", "document_attempt_started",
                                   {"source_id": "forged", "format": "auto", "mode": "public", "basis": ["run"]})
            return SearchResult("no_result", [])
        r = execute(self.ledger, "water measurement", scope="Fixture",
                    providers={"index": search}, open_discovery=True)
        self.assertEqual(r["attempts"], {})

    def test_admission_and_reservation_are_atomic_before_network(self):
        def transport(endpoint):
            state = self.ledger.read()["state"]
            self.assertEqual(len(state["orchestration"]["admitted_sources"]), 1)
            self.assertEqual(len(state["discovery_links"]), 1)
            self.assertEqual([a["status"] for a in state["attempts"].values()], ["pending"])
            raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            self.run_open([self.hit("https://other.example.org/file")], transport)
        r = report(self.ledger)
        self.assertEqual(r["status"], "running")
        self.assertEqual(r["agenda"][0]["status"], "pending")

    def test_syntax_is_not_a_private_network_permission(self):
        for url in ("http://example.org/a", "https://127.0.0.1/a", "https://user@example.org/a",
                    "https://example.org:443/a", "https://example.org/x?token=secret",
                    "https://example.org/../a", "https://example.org/%2e%2e/a"):
            self.assertIsNone(endpoint_for(url))
        self.assertIsNotNone(endpoint_for("https://previously-unknown.example.org/"))

    def test_datacite_uses_returned_content_and_landing_references(self):
        body = {"data": [{"attributes": {"titles": [{"title": "water data"}],
                "url": "https://unknown.example.org/resource/5",
                "contentUrl": ["https://files.example.net/new.json"]}}]}
        result = datacite_sources("water", 3, transport=Mock(return_value=Download("observed", json.dumps(body).encode())))
        self.assertEqual(result.status, "observed")
        self.assertEqual([x["url"] for x in result.hits],
                         ["https://files.example.net/new.json", "https://unknown.example.org/resource/5"])

    def test_wikipedia_uses_search_results(self):
        transport = Mock(return_value=Download("observed", b'{"pages":[{"key":"River","title":"River"}]}'))
        result = wikipedia("water", 3, transport=transport)
        self.assertEqual(result.hits, [{"url": "https://en.wikipedia.org/wiki/River", "title": "River"}])
        transport.assert_called_once_with("water", 3)

    @patch("ngbse.public_transport._worker")
    def test_worker_entrypoints(self, worker):
        worker.return_value = Download("observed", b"data", "text/plain")
        self.assertEqual(download_open_document(Endpoint("new.example.org", "/report")).media_type, "text/plain")
        worker.assert_called_once_with(["--open-document", "new.example.org", "/report"], with_media=True)
        worker.reset_mock()
        download_wikipedia("water & river", 3)
        worker.assert_called_once_with(["--wikipedia", "water & river", "3"])
