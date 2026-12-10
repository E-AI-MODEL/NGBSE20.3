"""Optional provider inventory and explicit, read-only account probes.

Never expose credential values, response bodies, account data or raw errors.
A successful probe establishes only access to the named endpoint.
"""
from __future__ import annotations

import argparse
import http.client
import json
import os
import ssl
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable, Mapping

MAX_BODY = 65_536
TIMEOUT = 5


@dataclass(frozen=True)
class Probe:
    host: str
    path: str
    header: str
    prefix: str = ""


@dataclass(frozen=True)
class Provider:
    credentials: tuple[str, ...]
    purpose: str
    probe: Probe | None = None


PROVIDERS = {
    "github": Provider(("GITHUB_TOKEN",), "Repository and revision research",
                       Probe("api.github.com", "/user", "Authorization", "Bearer ")),
    "firecrawl": Provider(("FIRECRAWL_API_KEY",), "Search and extraction",
                         Probe("api.firecrawl.dev", "/v2/team/credit-usage", "Authorization", "Bearer ")),
    "urlscan": Provider(("URLSCAN_API_KEY",), "Existing public scan data",
                       Probe("urlscan.io", "/api/v1/quotas", "api-key")),
    "exa": Provider(("EXA_API_KEY",), "Search"),
    "shodan": Provider(("SHODAN_API_KEY",), "Public infrastructure observations"),
    "censys_legacy": Provider(("CENSYS_API_ID", "CENSYS_API_SECRET"), "Legacy Censys credential pair"),
    "leakix": Provider(("LEAKIX_API_KEY",), "Public exposure reports"),
    "virustotal": Provider(("VIRUSTOTAL_API_KEY",), "Malware classification metadata"),
    "greynoise": Provider(("GREYNOISE_API_KEY",), "Public threat telemetry"),
    "abusech": Provider(("ABUSECH_AUTH_KEY",), "Public threat intelligence"),
    "news": Provider(("NEWS_API_KEY",), "News retrieval"),
    "openai": Provider(("OPENAI_API_KEY",), "Optional model"),
    "anthropic": Provider(("ANTHROPIC_API_KEY",), "Optional model"),
    "google": Provider(("GOOGLE_API_KEY",), "Optional model"),
    "azure_openai": Provider(("AZURE_OPENAI_API_KEY",), "Optional model"),
}


@dataclass(frozen=True)
class Reply:
    status: int
    payload: object = None
    limited: bool = False


def https_probe(probe: Probe, credential: str) -> Reply:
    # Fixed endpoint, HTTPS with certificate validation, no redirects or ambient
    # proxies, no retries and no submission of research queries.
    headers = {"Accept": "application/json", "User-Agent": "NGBSE-Provider-Health",
               probe.header: probe.prefix + credential}
    if probe.host == "api.github.com":
        headers["X-GitHub-Api-Version"] = "2026-03-10"
    conn = http.client.HTTPSConnection(probe.host, timeout=TIMEOUT,
                                       context=ssl.create_default_context())
    try:
        conn.request("GET", probe.path, headers=headers)
        response = conn.getresponse()
        limited = (response.getheader("X-RateLimit-Remaining") == "0"
                   or response.getheader("Retry-After") is not None)
        if response.status != 200:
            return Reply(response.status, limited=limited)
        raw = response.read(MAX_BODY + 1)
        if len(raw) > MAX_BODY:
            return Reply(200)
        try:
            return Reply(200, json.loads(raw))
        except (ValueError, UnicodeError):
            return Reply(200)
    finally:
        conn.close()


def expected_response(name: str, payload: object) -> bool:
    if not isinstance(payload, dict):
        return False
    if name == "github":
        return type(payload.get("id")) is int and bool(payload.get("login"))
    if name == "urlscan":
        return isinstance(payload.get("scope"), str) and isinstance(payload.get("limits"), dict)
    if name == "firecrawl":
        data = payload.get("data")
        return (payload.get("success") is True and isinstance(data, dict)
                and type(data.get("remainingCredits")) in (int, float))
    return False


def classify(name: str, reply: Reply) -> str:
    status = reply.status
    if status == 200:
        return "available" if expected_response(name, reply.payload) else "unexpected_response"
    if status == 401:
        return "authentication_failed"
    if status == 402:
        return "quota_or_payment_required"
    if status == 429 or (status == 403 and reply.limited):
        return "rate_limited"
    if status == 403:
        return "forbidden"
    if 300 <= status < 400:
        return "redirect_blocked"
    return "provider_error"


def inventory(env: Mapping[str, str], selected: tuple[str, ...] = (),
              transport: Callable[[Probe, str], Reply] = https_probe) -> list[dict]:
    """Inventory is offline unless the caller explicitly selects named probes."""
    if set(selected) - PROVIDERS.keys():
        raise ValueError("Unknown provider")
    results = []
    for name, provider in PROVIDERS.items():
        values = [env.get(key, "") for key in provider.credentials]
        present = [isinstance(value, str) and bool(value.strip()) for value in values]
        configured = all(present)
        endpoint = provider.probe
        result = {
            "provider": name, "purpose": provider.purpose,
            "credential_names": list(provider.credentials), "configured": configured,
            "probe_supported": endpoint is not None,
            "probe_scope": f"GET https://{endpoint.host}{endpoint.path}" if endpoint else None,
            "status": "not_checked", "checked_at": None,
        }
        if not configured:
            result["status"] = "incomplete_configuration" if any(present) else "not_configured"
        elif name not in selected:
            pass
        elif endpoint is None:
            result["status"] = "probe_unavailable"
        elif any(value != value.strip() or any(not 32 <= ord(ch) <= 126 for ch in value)
                 for value in values):
            result["status"] = "invalid_credential_format"
        else:
            result["checked_at"] = datetime.now(timezone.utc).isoformat()
            try:
                reply = transport(endpoint, values[0])
                result["status"] = classify(name, reply)
            except (TimeoutError, OSError):
                result["status"] = "unreachable"
            except Exception:
                result["status"] = "provider_error"
        results.append(result)
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Optional provider status; offline by default.")
    parser.add_argument("--probe", action="append", choices=tuple(PROVIDERS), default=[],
                        help="Explicitly allow a single read-only account probe for this provider.")
    args = parser.parse_args()
    print(json.dumps(inventory(os.environ, tuple(args.probe)), indent=2))


if __name__ == "__main__":
    main()
