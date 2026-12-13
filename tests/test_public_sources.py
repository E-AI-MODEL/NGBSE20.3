import hashlib
import json
import socket
import subprocess
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock, patch

from ngbse.ledger import Ledger
from ngbse.public_catalogs import Catalog, Field, PublicCatalogs, decode, git_blob_id
from ngbse.public_transport import Endpoint, Download, Blocked, MAX_BYTES, download, fetch_once, public_address
from ngbse.research import run
from ngbse.source_examples import KEV, USGS


def encoded(value):
    return json.dumps(value).encode("utf-8")


class PublicCatalogTests(unittest.TestCase):
    def setUp(self):
        # A third domain uses exactly the same generic parser.
        self.spec = Catalog(Endpoint("data.example.org", "/statistics.json"),
                            "Example statistics office", "Population series", ("items",), ("code",),
                            ("released",), "iso8601", ("total",),
                            (Field("population", ("metrics", "population"), "integer"),),
                            (Field("count", ("total",), "integer"),))
        self.raw = encoded({"released": "2026-01-01T00:00:00Z", "total": 1,
                            "items": [{"code": "region", "metrics": {"population": 0}}]})

    def test_generic_third_domain_zero_value(self):
        value, version, location = decode(self.spec, self.raw, "region", "population")
        self.assertEqual(value, "0")
        self.assertEqual(version, "2026-01-01T00:00:00+00:00")
        self.assertEqual(location, "/items/0/metrics/population")

    def test_missing_field_or_record(self):
        self.assertIsNone(decode(self.spec, self.raw, "absent", "population"))
        doc = json.loads(self.raw)
        doc["items"][0]["metrics"] = {}
        self.assertIsNone(decode(self.spec, encoded(doc), "region", "population"))

    def test_invalid_type_duplicate_id_count(self):
        for change in (
                lambda d: d["items"][0]["metrics"].update(population=True),
                lambda d: (d["items"].append(d["items"][0]), d.update(total=2)),
                lambda d: d.update(total=2)):
            doc = json.loads(self.raw)
            change(doc)
            with self.assertRaises(ValueError):
                decode(self.spec, encoded(doc), "region", "population")

    def test_hash_pinned_archive(self):
        spec = replace(self.spec, git_blob=git_blob_id(self.raw))
        self.assertEqual(decode(spec, self.raw, "region", "population")[0], "0")
        with self.assertRaises(ValueError):
            decode(spec, self.raw + b" ", "region", "population")

    def test_unapproved_source_and_field_never_call_transport(self):
        transport = Mock()
        collector = PublicCatalogs({"s": self.spec}, transport=transport)
        self.assertEqual(collector("unknown", self.spec.source(), "region", "population").status, "not_configured")
        self.assertEqual(collector("s", {**self.spec.source(), "reference": "https://other.example/x"},
                                   "region", "population").status, "rejected_scope")
        self.assertEqual(collector("s", self.spec.source(), "region", "arbitrary").status, "rejected_scope")
        transport.assert_not_called()

    def test_record_never_selects_url_and_bytes_retained(self):
        with tempfile.TemporaryDirectory() as temp:
            transport = Mock(return_value=Download("observed", self.raw))
            collector = PublicCatalogs({"s": self.spec}, transport=transport, capture_dir=temp)
            result = collector("s", self.spec.source(), "region", "population")
            digest = hashlib.sha256(self.raw).hexdigest()
            self.assertEqual(result.status, "observed")
            self.assertEqual(result.observation.locator, "sha256:" + digest + "#/items/0/metrics/population")
            self.assertEqual((Path(temp) / (digest + ".json")).read_bytes(), self.raw)
            self.assertEqual(collector("s", self.spec.source(), "https://other.example/x", "population").status, "no_result")
            self.assertEqual([x.args for x in transport.call_args_list], [(self.spec.endpoint,), (self.spec.endpoint,)])

    def test_two_domains_same_loop(self):
        register = encoded({"dateReleased": "2026-01-01T00:00:00Z", "count": 1, "vulnerabilities":
                            [{"cveID": "CVE-fixture", "forensicTriage": "Yes"}]})
        science = encoded({"metadata": {"generated": 1767225600000, "count": 1}, "features":
                           [{"id": "earthquake-fixture", "properties": {"mag": 4.25}}]})
        documents = {KEV.endpoint: register, USGS.endpoint: science}
        with tempfile.TemporaryDirectory() as temp:
            ledger = Ledger.create(Path(temp) / "run.sqlite")
            ledger.append("run", "run_started", {"question": "Read fields", "scope": "Synthetic public shapes",
                          "max_calls": 2, "mode": "fixture"})
            for sid, spec, record, field in (("register", KEV, "CVE-fixture", "forensicTriage"),
                                             ("science", USGS, "earthquake-fixture", "magnitude")):
                ledger.append(sid, "source_registered", spec.source())
                ledger.append("exp:" + sid, "expectation_registered",
                              {"type": "evidence", "source_ids": [sid], "record": record, "field": field,
                               "min_versions": 1, "purpose": "Read declared field"})
            result = run(ledger, PublicCatalogs({"register": KEV, "science": USGS},
                                                transport=lambda ep: Download("observed", documents[ep])),
                         allowed_sources=["register", "science"], max_new_calls=2)
            self.assertEqual([c["status"] for c in result["checks"]], ["met_in_records"] * 2)
            self.assertEqual({o["value"] for o in ledger.read()["state"]["observations"].values()}, {"Yes", "4.25"})

    def test_empty_science_feed_metadata_is_observation(self):
        raw = encoded({"metadata": {"generated": 1767225600000, "count": 0}, "features": []})
        self.assertEqual(decode(USGS, raw, "@catalog", "count")[0], "0")

    def test_provider_failure_distinct_from_empty_result(self):
        for status in ("blocked", "rate_limited", "unreachable", "error"):
            collector = PublicCatalogs({"s": self.spec}, transport=Mock(return_value=Download(status)))
            self.assertEqual(collector("s", self.spec.source(), "region", "population").status, status)


class TransportTests(unittest.TestCase):
    def setUp(self):
        self.endpoint = Endpoint("data.example.org", "/data.json")

    def test_reject_unsafe_endpoint_syntax(self):
        for host, path in (("localhost", "/x"), ("data.example.org:80", "/x"),
                           ("data.example.org", "//other.example/x"), ("data.example.org", "/../x"),
                           ("data.example.org", "/x?token=secret"), ("data.example.org", "/x\r\n")):
            with self.assertRaises(ValueError):
                Endpoint(host, path)

    @patch("ngbse.public_transport.socket.getaddrinfo")
    def test_dns_private_or_mixed_blocked(self, resolve):
        public = (socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", ("8.8.8.8", 443))
        private = (socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", ("127.0.0.1", 443))
        resolve.return_value = [public, private]
        with self.assertRaises(Blocked):
            public_address("data.example.org")
        resolve.return_value = [public]
        self.assertEqual(public_address("data.example.org"), (public[0], public[1], public[2], public[4]))

    @patch("ngbse.public_transport.socket.getaddrinfo")
    def test_dns_ipv6_nonpublic_rejected(self, resolve):
        public = (socket.AF_INET6, socket.SOCK_STREAM, socket.IPPROTO_TCP, "",
                  ("2606:4700:4700::1111", 443, 0, 0))
        for host in ("fec0::1", "fd00::1", "fe80::1", "::1", "ff02::1", "::", "::ffff:8.8.8.8"):
            private = (socket.AF_INET6, socket.SOCK_STREAM, socket.IPPROTO_TCP, "",
                       (host, 443, 0, 0))
            for answers in ([private], [public, private]):
                with self.subTest(host=host, mixed=len(answers) > 1):
                    resolve.return_value = answers
                    with self.assertRaises(Blocked):
                        public_address("data.example.org")
        resolve.return_value = [public]
        self.assertEqual(public_address("data.example.org"),
                         (public[0], public[1], public[2], public[4]))

    @patch("ngbse.public_transport.PinnedHTTPS")
    def test_redirect_is_blocked_without_following(self, connection):
        conn = connection.return_value
        conn.getresponse.return_value.status = 302
        self.assertEqual(fetch_once(self.endpoint).status, "blocked")
        conn.request.assert_called_once()
        conn.getresponse.return_value.read.assert_not_called()
        conn.close.assert_called_once()

    @patch("ngbse.public_transport.PinnedHTTPS")
    def test_oversized_or_wrong_media_response(self, connection):
        response = connection.return_value.getresponse.return_value
        response.status = 200
        for headers in ({"Content-Type": "text/html"},
                        {"Content-Type": "application/json", "Content-Length": str(MAX_BYTES + 1)},
                        {"Content-Type": "application/json", "Content-Encoding": "gzip"}):
            response.getheader.side_effect = headers.get
            self.assertEqual(fetch_once(self.endpoint).status, "error")
        response.read.assert_not_called()

    @patch("ngbse.public_transport.PinnedHTTPS")
    def test_truncated_body_rejected(self, connection):
        response = connection.return_value.getresponse.return_value
        response.status = 200
        response.getheader.side_effect = {"Content-Type": "application/json", "Content-Length": "3"}.get
        response.read.return_value = b"{}"
        self.assertEqual(fetch_once(self.endpoint).status, "error")

    @patch("ngbse.public_transport.subprocess.run")
    def test_worker_deadline_and_no_credentials(self, proc):
        proc.side_effect = subprocess.TimeoutExpired("worker", 25)
        self.assertEqual(download(self.endpoint).status, "unreachable")
        kwargs = proc.call_args.kwargs
        self.assertEqual(kwargs["timeout"], 25)
        self.assertNotIn("OPENAI_API_KEY", kwargs["env"])
        self.assertNotIn("HTTPS_PROXY", kwargs["env"])
