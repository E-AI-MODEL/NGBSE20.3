import json
import unittest
from unittest.mock import Mock, patch

from ngbse.providers import PROVIDERS, Reply, inventory, https_probe


class ProviderTests(unittest.TestCase):
    def state(self, name, env, selected=(), transport=None):
        rows = inventory(env, selected, transport or Mock(side_effect=AssertionError))
        return next(row for row in rows if row["provider"] == name)

    def test_no_keys(self):
        transport = Mock()
        rows = inventory({}, tuple(PROVIDERS), transport)
        self.assertTrue(all(row["status"] == "not_configured" for row in rows))
        transport.assert_not_called()

    def test_default_offline_even_with_keys(self):
        transport = Mock()
        row = self.state("github", {"GITHUB_TOKEN": "fixture"}, transport=transport)
        self.assertEqual(row["status"], "not_checked")
        transport.assert_not_called()

    def test_one_explicit_probe(self):
        transport = Mock(return_value=Reply(200, {"id": 1, "login": "fixture"}))
        rows = inventory({"GITHUB_TOKEN": "fixture", "FIRECRAWL_API_KEY": "other"}, ("github", "github"), transport)
        self.assertEqual([r["status"] for r in rows[:2]], ["available", "not_checked"])
        transport.assert_called_once()

    def test_incomplete_legacy_pair(self):
        row = self.state("censys_legacy", {"CENSYS_API_ID": "fixture"}, ("censys_legacy",))
        self.assertEqual(row["status"], "incomplete_configuration")

    def test_not_implemented_probe(self):
        transport = Mock()
        row = self.state("exa", {"EXA_API_KEY": "fixture"}, ("exa",), transport)
        self.assertEqual(row["status"], "probe_unavailable")
        transport.assert_not_called()

    def test_all_statuses(self):
        for status, limited, expected in [(401, False, "authentication_failed"),
                (402, False, "quota_or_payment_required"), (403, False, "forbidden"),
                (403, True, "rate_limited"), (429, False, "rate_limited"),
                (302, False, "redirect_blocked"), (503, False, "provider_error")]:
            with self.subTest(status=status, limited=limited):
                row = self.state("github", {"GITHUB_TOKEN": "fixture"}, ("github",),
                                 Mock(return_value=Reply(status, limited=limited)))
                self.assertEqual(row["status"], expected)
                self.assertIsNotNone(row["checked_at"])

    def test_invalid_success_payload(self):
        for payload in ({}, {"success": False}, "HTML", None):
            row = self.state("github", {"GITHUB_TOKEN": "fixture"}, ("github",),
                             Mock(return_value=Reply(200, payload)))
            self.assertEqual(row["status"], "unexpected_response")

    def test_firecrawl_and_urlscan(self):
        for name, key, payload in (
            ("firecrawl", "FIRECRAWL_API_KEY", {"success": True, "data": {"remainingCredits": 0}}),
            ("urlscan", "URLSCAN_API_KEY", {"scope": "team", "limits": {}})):
            row = self.state(name, {key: "fixture"}, (name,), Mock(return_value=Reply(200, payload)))
            self.assertEqual(row["status"], "available")

    def test_errors_are_redacted(self):
        for error, expected in ((TimeoutError("fixture-secret"), "unreachable"),
                                (RuntimeError("fixture-secret"), "provider_error")):
            row = self.state("github", {"GITHUB_TOKEN": "fixture-secret"}, ("github",),
                             Mock(side_effect=error))
            self.assertEqual(row["status"], expected)
            self.assertNotIn("fixture-secret", json.dumps(row))

    def test_payload_not_exported(self):
        row = self.state("github", {"GITHUB_TOKEN": "fixture-secret"}, ("github",),
                         Mock(return_value=Reply(200, {"id": 1, "login": "private-user", "token": "fixture-secret"})))
        self.assertNotIn("private-user", json.dumps(row))
        self.assertNotIn("fixture-secret", json.dumps(row))

    def test_invalid_header_never_sent(self):
        transport = Mock()
        row = self.state("github", {"GITHUB_TOKEN": "a\r\nb"}, ("github",), transport)
        self.assertEqual(row["status"], "invalid_credential_format")
        transport.assert_not_called()

    def test_unknown_provider(self):
        with self.assertRaises(ValueError):
            inventory({}, ("unknown",), Mock())

    @patch("ngbse.providers.http.client.HTTPSConnection")
    def test_transport_no_redirect_or_retry(self, connection):
        conn = connection.return_value
        conn.getresponse.return_value.status = 302
        conn.getresponse.return_value.getheader.return_value = None
        reply = https_probe(PROVIDERS["github"].probe, "fixture")
        self.assertEqual(reply.status, 302)
        connection.assert_called_once()
        conn.request.assert_called_once()
        args, kwargs = conn.request.call_args
        self.assertEqual(args, ("GET", "/user"))
        self.assertEqual(kwargs["headers"]["Authorization"], "Bearer fixture")
        conn.getresponse.return_value.read.assert_not_called()
        conn.close.assert_called_once()

    @patch("ngbse.providers.http.client.HTTPSConnection")
    def test_transport_caps_body(self, connection):
        conn = connection.return_value
        response = conn.getresponse.return_value
        response.status = 200
        response.read.return_value = b"x" * 65537
        reply = https_probe(PROVIDERS["github"].probe, "fixture")
        self.assertIsNone(reply.payload)
        response.read.assert_called_once_with(65537)
        conn.close.assert_called_once()
