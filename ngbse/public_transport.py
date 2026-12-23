"""Read-only public HTTPS transport for reviewed, operator-configured endpoints."""
from __future__ import annotations

import http.client
import ipaddress
import os
import re
import socket
import ssl
import subprocess
import sys
import threading
import time
from urllib.parse import urlencode, urljoin, urlsplit
from dataclasses import dataclass
from pathlib import Path

MAX_BYTES = 6 * 1024 * 1024
SOCKET_TIMEOUT = 8
WALL_TIMEOUT = 25
HOST = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+")
PATH = re.compile(r"/[A-Za-z0-9._~/-]{0,2047}")
CONTENT_TYPES = {"application/json", "application/geo+json", "application/vnd.api+json", "text/plain", "application/octet-stream"}
EXIT_CODES = {0: "observed", 10: "blocked", 11: "rate_limited", 12: "unreachable", 13: "error"}
STATUS_CODES = {status: code for code, status in EXIT_CODES.items()}
REDIRECTED = 14      # still "blocked": no redirect is followed, but the reason is known
SIGN_IN = re.compile(r"(?:^|[^a-z])(?:log-?in|log-?on|sign-?in|sign-?on|auth|oauth2?|sso|saml|account|accounts|captcha|challenge)(?:[^a-z]|$)")


@dataclass(frozen=True)
class Endpoint:
    host: str
    path: str

    def __post_init__(self):
        if (not isinstance(self.host, str) or not HOST.fullmatch(self.host)
                or len(self.host) > 253 or not isinstance(self.path, str)
                or not PATH.fullmatch(self.path) or self.path.startswith("//")
                or any(part in {".", ".."} for part in self.path.split("/"))):
            raise ValueError("Expected a reviewed HTTPS hostname and absolute static path")

    @property
    def reference(self):
        return "https://" + self.host + self.path


@dataclass(frozen=True)
class ArchiveCapture:
    """One exact Wayback Machine capture. The host is fixed; the archived address is a plain path, never fetched itself."""
    timestamp: str
    original: str
    host = "web.archive.org"

    def __post_init__(self):
        match = re.fullmatch(r"https?://([^/:]+)(?::(?:80|443))?(/.*)", self.original) if isinstance(self.original, str) else None
        if not isinstance(self.timestamp, str) or not re.fullmatch(r"[0-9]{14}", self.timestamp) or match is None:
            raise ValueError("Expected an exact capture of a static public address")
        Endpoint(match[1].lower(), match[2])

    @property
    def path(self):
        return f"/web/{self.timestamp}id_/{self.original}"

    @property
    def reference(self):
        return "https://" + self.host + self.path

    @classmethod
    def parse(cls, reference):
        match = re.fullmatch(r"https://web[.]archive[.]org/web/([0-9]{14})id_/(.+)", reference)
        if match is None:
            raise ValueError("Not an exact capture reference")
        return cls(match[1], match[2])


@dataclass(frozen=True)
class Download:
    status: str
    body: bytes | None = None
    media_type: str | None = None
    detail: str | None = None


class Blocked(ValueError):
    pass


def public_address(host):
    addresses = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM, proto=socket.IPPROTO_TCP)
    if not addresses:
        raise OSError("No address")
    approved = []
    for family, kind, proto, _, addr in addresses:
        ip = ipaddress.ip_address(addr[0])
        if (family not in {socket.AF_INET, socket.AF_INET6} or not ip.is_global
                or ip.is_multicast or ip.is_reserved or ip.is_loopback
                or ip.is_link_local or ip.is_unspecified
                or getattr(ip, "is_site_local", False)
                or getattr(ip, "ipv4_mapped", None) is not None
                or getattr(ip, "scope_id", None) is not None):
            raise Blocked("Non-public DNS result")
        approved.append((family, kind, proto, addr))
    approved.sort(key=lambda row: row[0] != socket.AF_INET)
    return approved[0]


class PinnedHTTPS(http.client.HTTPSConnection):
    def connect(self):
        family, kind, proto, addr = public_address(self.host)
        raw = socket.socket(family, kind, proto)
        try:
            raw.settimeout(SOCKET_TIMEOUT)
            raw.connect(addr)
            self.sock = self._context.wrap_socket(raw, server_hostname=self.host)
        except BaseException:
            raw.close()
            raise


def page_key(value):
    """Address without scheme, default port, www prefix and closing slash."""
    p = urlsplit(value)
    return (p.hostname or "").removeprefix("www."), p.path.rstrip("/"), p.query


def sent_elsewhere(reference, location):
    """True when a page now points to a different page. A sign-in page is a refusal; the same page elsewhere still exists."""
    try:
        target = urljoin(reference, location) if isinstance(location, str) and location else ""
        parts = urlsplit(target)
        return (parts.scheme in {"http", "https"} and bool(parts.hostname) and page_key(target) != page_key(reference)
                and not SIGN_IN.search((parts.hostname + parts.path + "?" + parts.query).lower()))
    except ValueError:
        return False


def fetch_once(endpoint, *, query_params=(), accepted_types=CONTENT_TYPES, with_media=False):
    """One direct HTTPS GET, with no redirects, proxy or credentials."""
    connection = None
    try:
        context = ssl.create_default_context()
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        connection = PinnedHTTPS(endpoint.host, port=443, timeout=SOCKET_TIMEOUT, context=context)
        target = endpoint.path + ("?" + urlencode(query_params) if query_params else "")
        connection.request("GET", target, headers={
            "User-Agent": "NGBSE-research/1 (https://eaimodel.nl/ngbse/)",
            "Accept": ", ".join(sorted(accepted_types)),
            "Accept-Encoding": "identity", "Connection": "close"})
        response = connection.getresponse()
        status = response.status
        if status == 429:
            return Download("rate_limited")
        if status in {301, 302, 303, 307, 308} and sent_elsewhere(
                "https://" + endpoint.host + endpoint.path, response.getheader("Location")):
            return Download("blocked", detail="redirected")
        if status in {401, 403} or 300 <= status < 400:
            return Download("blocked")
        if status in {404, 408, 410} or 500 <= status < 600:
            return Download("unreachable")
        if status != 200:
            return Download("error")
        encoding = (response.getheader("Content-Encoding") or "identity").lower().strip()
        mime = (response.getheader("Content-Type") or "").split(";", 1)[0].strip().lower()
        if encoding != "identity" or mime not in accepted_types:
            return Download("error")
        length = response.getheader("Content-Length")
        if length is not None:
            if not length.isascii() or not length.isdecimal():
                return Download("error")
            expected = int(length)
            if expected > MAX_BYTES:
                return Download("error")
        else:
            expected = None
        body = response.read(MAX_BYTES + 1)
        if not body or len(body) > MAX_BYTES or (expected is not None and len(body) != expected):
            return Download("error")
        return Download("observed", body, mime if with_media else None)
    except Blocked:
        return Download("blocked")
    except (TimeoutError, OSError):
        return Download("unreachable")
    except (http.client.HTTPException, ValueError, UnicodeError):
        return Download("error")
    finally:
        if connection is not None:
            connection.close()


def _worker(args, *, with_media=False):
    """Trusted worker process; total deadline includes DNS and response reads."""
    worker = Path(__file__).resolve()
    env = {name: os.environ[name] for name in ("SystemRoot", "WINDIR") if name in os.environ}
    try:
        result = subprocess.run([sys.executable, "-I", str(worker), *args],
                                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, timeout=WALL_TIMEOUT, check=False, env=env)
    except (subprocess.TimeoutExpired, OSError):
        return Download("unreachable")
    if result.returncode == REDIRECTED:
        return Download("blocked", detail="redirected")
    status = EXIT_CODES.get(result.returncode, "error")
    if status != "observed":
        return Download(status)
    if with_media:
        header, separator, body = result.stdout.partition(b"\n")
        try:
            media = header.decode("ascii")
        except UnicodeError:
            return Download("error")
        if not separator or media not in OPEN_DOCUMENT_TYPES or not 1 <= len(body) <= MAX_BYTES:
            return Download("error")
        return Download("observed", body, media)
    if not result.stdout or len(result.stdout) > MAX_BYTES:
        return Download("error")
    return Download("observed", result.stdout)


def download(endpoint):
    if not isinstance(endpoint, Endpoint):
        return Download("blocked")
    return _worker([endpoint.host, endpoint.path])


DOCUMENT_TYPES = {"text": {"text/plain", "text/markdown"}, "html": {"text/html", "application/xhtml+xml"}}
OPEN_DOCUMENT_TYPES = {
    "text/plain": "text", "text/markdown": "text", "text/csv": "csv",
    "text/html": "html", "application/xhtml+xml": "html",
    "application/json": "json", "application/geo+json": "json", "application/vnd.api+json": "json",
}


def download_open_document(endpoint):
    """One bounded public GET, identifying the actual response MIME."""
    if not isinstance(endpoint, Endpoint):
        return Download("blocked")
    record = re.fullmatch(r"/([1-9][0-9]{0,11})/", endpoint.path) if endpoint.host == "pubmed.ncbi.nlm.nih.gov" else None
    if record is not None:
        return download_pubmed_record(record[1])
    return _worker(["--open-document", endpoint.host, endpoint.path], with_media=True)


def download_archive_capture(capture, format):
    if not isinstance(capture, ArchiveCapture) or format not in DOCUMENT_TYPES:
        return Download("blocked")
    return _worker(["--archive-capture", capture.timestamp, capture.original, format])


def download_document(endpoint, format):
    if not isinstance(endpoint, Endpoint) or format not in DOCUMENT_TYPES:
        return Download("blocked")
    return _worker(["--document", endpoint.host, endpoint.path, format])


API_TYPES = {"application/json", "application/vnd.github+json", "text/plain", "application/geo+json"}
API_HEADERS = ("link", "x-ratelimit-remaining", "x-ratelimit-reset", "retry-after",
               "last-modified", "etag", "date")
API_MAX_BODY = 1_000_000
QUERY_LIMIT = 4096


@dataclass(frozen=True)
class ApiReply:
    status: str
    body: bytes | None = None
    media_type: str | None = None
    headers: tuple = ()
    http_status: int | None = None
    detail: str | None = None


def _api_spec_ok(spec):
    try:
        Endpoint(spec["host"], spec["path"])
        params = spec.get("params", [])
        if (spec.get("method") not in {"GET", "POST"} or not isinstance(params, list)
                or any(not isinstance(p, list) or len(p) != 2 or not all(isinstance(x, (str, int)) for x in p)
                       for p in params)
                or len(urlencode([tuple(p) for p in params])) > QUERY_LIMIT):
            return False
        auth = spec.get("auth")
        if auth is not None and (not isinstance(auth, list) or len(auth) != 2
                                 or auth[0] not in {"Authorization", "x-api-key"}
                                 or not isinstance(auth[1], str) or not auth[1]
                                 or any(ord(ch) < 33 and ch != " " for ch in auth[1])):
            return False
        extra = spec.get("extra_headers", [])
        if (not isinstance(extra, list) or any(
                not isinstance(h, list) or len(h) != 2 or h[0] not in {"anthropic-version", "X-GitHub-Api-Version"}
                or not isinstance(h[1], str) for h in extra)):
            return False
        body = spec.get("body")
        return body is None or (spec["method"] == "POST" and isinstance(body, str) and len(body) <= API_MAX_BODY)
    except (KeyError, TypeError, ValueError):
        return False


def api_once(spec):
    """One pinned HTTPS GET/POST to a reviewed API host; no redirects or proxy.

    Credentials and request bodies arrive via the worker's stdin, never argv.
    Only a fixed allowlist of response headers is returned (pagination/rate/version).
    """
    if not _api_spec_ok(spec):
        return ApiReply("blocked", detail="request_spec_rejected")
    connection = None
    try:
        context = ssl.create_default_context()
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        connection = PinnedHTTPS(spec["host"], port=443, timeout=SOCKET_TIMEOUT, context=context)
        params = [tuple(p) for p in spec.get("params", [])]
        target = spec["path"] + ("?" + urlencode(params) if params else "")
        accepted = set(spec.get("accept") or API_TYPES) & (API_TYPES | {"application/json"})
        headers = {"User-Agent": "NGBSE-research/1 (https://eaimodel.nl/ngbse/)",
                   "Accept": ", ".join(sorted(accepted)), "Accept-Encoding": "identity",
                   "Connection": "close"}
        for name, value in spec.get("extra_headers", []):
            headers[name] = value
        if spec.get("auth"):
            headers[spec["auth"][0]] = spec["auth"][1]
        body = spec.get("body")
        if body is not None:
            headers["Content-Type"] = "application/json"
        connection.request(spec["method"], target, body=body.encode("utf-8") if body is not None else None,
                           headers=headers)
        response = connection.getresponse()
        status = response.status
        kept = tuple((h, response.getheader(h)) for h in API_HEADERS if response.getheader(h) is not None)
        if status == 429 or (status == 403 and response.getheader("x-ratelimit-remaining") == "0"):
            return ApiReply("rate_limited", headers=kept, http_status=status)
        if status in {401, 403} or 300 <= status < 400:
            return ApiReply("blocked", headers=kept, http_status=status)
        if status in {404, 410}:
            return ApiReply("no_result", headers=kept, http_status=status)
        if status in {408} or 500 <= status < 600:
            return ApiReply("unreachable", headers=kept, http_status=status)
        if status != 200:
            return ApiReply("error", headers=kept, http_status=status)
        encoding = (response.getheader("Content-Encoding") or "identity").lower().strip()
        mime = (response.getheader("Content-Type") or "").split(";", 1)[0].strip().lower()
        if encoding != "identity" or mime not in accepted:
            return ApiReply("error", headers=kept, http_status=status)
        data = response.read(MAX_BYTES + 1)
        if not data or len(data) > MAX_BYTES:
            return ApiReply("error", headers=kept, http_status=status)
        return ApiReply("observed", data, mime, kept, status)
    except Blocked:
        return ApiReply("blocked", detail="dns_non_public_address")
    except ssl.SSLError:
        return ApiReply("unreachable", detail="tls_error")
    except (TimeoutError, OSError) as exc:
        return ApiReply("unreachable", detail="network_" + type(exc).__name__)
    except (http.client.HTTPException, ValueError, UnicodeError):
        return ApiReply("error", detail="protocol_error")
    finally:
        if connection is not None:
            connection.close()


API_EXIT = {"observed": 0, "blocked": 10, "rate_limited": 11, "unreachable": 12, "error": 13, "no_result": 14}
API_EXIT_STATUS = {code: status for status, code in API_EXIT.items()}


def api_request(method, host, path, *, params=(), accept=None, auth=None, body=None, extra_headers=()):
    """Bounded worker call for a reviewed JSON API route (query parameters allowed).

    The spec, including any credential, is passed on stdin. The worker inherits no
    environment variables (no ambient proxy or cookies). A secret is never returned.
    """
    import json as _json
    spec = {"method": method, "host": host, "path": path,
            "params": [[str(k), v if isinstance(v, int) else str(v)] for k, v in params],
            "accept": sorted(accept) if accept else None,
            "auth": list(auth) if auth else None, "body": body,
            "extra_headers": [list(h) for h in extra_headers]}
    if not _api_spec_ok(spec):
        return ApiReply("blocked", detail="request_spec_rejected")
    worker = Path(__file__).resolve()
    env = {name: os.environ[name] for name in ("SystemRoot", "WINDIR") if name in os.environ}
    try:
        result = subprocess.run([sys.executable, "-I", str(worker), "--api"],
                                input=_json.dumps(spec).encode("utf-8"),
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                timeout=WALL_TIMEOUT, check=False, env=env)
    except subprocess.TimeoutExpired:
        return ApiReply("unreachable", detail="worker_deadline")
    except OSError:
        return ApiReply("unreachable", detail="worker_failed")
    status = API_EXIT_STATUS.get(result.returncode, "error")
    header, separator, data = result.stdout.partition(b"\n")
    try:
        meta = _json.loads(header.decode("utf-8")) if separator else {}
    except (UnicodeError, ValueError):
        return ApiReply("error")
    kept = tuple((str(k), str(v)) for k, v in meta.get("headers", []) if k in API_HEADERS)
    detail = meta.get("detail") if isinstance(meta.get("detail"), str) and len(meta.get("detail")) <= 80 else None
    if status != "observed":
        return ApiReply(status, headers=kept, http_status=meta.get("http_status"), detail=detail)
    if not data or len(data) > MAX_BYTES or meta.get("media") not in API_TYPES:
        return ApiReply("error")
    return ApiReply("observed", data, meta["media"], kept, meta.get("http_status"))


def valid_search(query, limit):
    return (isinstance(query, str) and 0 < len(query) <= 2000 and bool(query.strip())
            and not any(ord(ch) < 32 or ord(ch) == 127 for ch in query)
            and type(limit) is int and 1 <= limit <= 25)


def download_datacite(query, limit):
    if not valid_search(query, limit):
        return Download("blocked")
    return _worker(["--datacite", query, str(limit)])


def download_wikipedia(query, limit):
    if not valid_search(query, limit):
        return Download("blocked")
    return _worker(["--wikipedia", query, str(limit)])


# Respect the documented anonymous per-process list/search request limits.
# Separate processes are not coordinated; callers must not parallelize runs
# beyond the provider's shared-IP limits. No retry is performed.
_DISCOVERY_LOCK = threading.Lock()
_DISCOVERY_LAST = {}


def _keyless_metadata(provider, interval, host, path, params, accept=frozenset({"application/json"})):
    with _DISCOVERY_LOCK:
        elapsed = time.monotonic() - _DISCOVERY_LAST.get(provider, -1e9)
        if elapsed < interval:
            time.sleep(interval - elapsed)
        _DISCOVERY_LAST[provider] = time.monotonic()
        result = api_request("GET", host, path, params=params, accept=accept)
    return Download(result.status, result.body, result.media_type)


def download_pubmed(query, limit):
    """One ESearch JSON call, no authentication, history or follow-up calls."""
    if not valid_search(query, limit):
        return Download("blocked")
    return _keyless_metadata("pubmed", 0.35, "eutils.ncbi.nlm.nih.gov", "/entrez/eutils/esearch.fcgi",
                            (("db", "pubmed"), ("term", query), ("retmode", "json"), ("retmax", limit),
                             ("retstart", 0), ("sort", "relevance")))


def download_pubmed_record(pmid):
    """The citation and abstract of one PubMed record, through NCBI's interface for programs.

    The record page itself answers programs with a bot check, which is left alone. The reply must name the record.
    """
    reply = _keyless_metadata("pubmed", 0.35, "eutils.ncbi.nlm.nih.gov", "/entrez/eutils/efetch.fcgi",
                              (("db", "pubmed"), ("id", pmid), ("rettype", "abstract"), ("retmode", "text")),
                              accept={"text/plain"})
    if reply.status == "observed" and not re.search(rb"(?m)^PMID: " + pmid.encode() + rb"\b", reply.body):
        return Download("error")
    return reply


def download_crossref(query, limit):
    """One Works list call; request only DOI/title metadata."""
    if not valid_search(query, limit):
        return Download("blocked")
    return _keyless_metadata("crossref", 1.05, "api.crossref.org", "/works",
                            (("query.bibliographic", query), ("rows", limit), ("select", "DOI,title")))

def _api_main():
    import json as _json
    try:
        spec = _json.loads(sys.stdin.buffer.read(API_MAX_BODY + 65_536).decode("utf-8"))
        reply = api_once(spec) if isinstance(spec, dict) else ApiReply("blocked")
    except (ValueError, UnicodeError):
        reply = ApiReply("blocked")
    meta = {"media": reply.media_type, "headers": [list(h) for h in reply.headers],
            "http_status": reply.http_status, "detail": reply.detail}
    sys.stdout.buffer.write(_json.dumps(meta).encode("utf-8") + b"\n")
    if reply.status == "observed":
        sys.stdout.buffer.write(reply.body)
    sys.exit(API_EXIT[reply.status])


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "--api":
        _api_main()
    try:
        if len(sys.argv) == 4 and sys.argv[1] == "--datacite":
            query, limit = sys.argv[2], int(sys.argv[3])
            result = (fetch_once(Endpoint("api.datacite.org", "/dois"),
                      query_params=(("query", query), ("page[size]", limit), ("disable-facets", "true")))
                      if valid_search(query, limit) else Download("blocked"))
        elif len(sys.argv) == 4 and sys.argv[1] == "--wikipedia":
            query, limit = sys.argv[2], int(sys.argv[3])
            result = (fetch_once(Endpoint("en.wikipedia.org", "/w/rest.php/v1/search/page"),
                      query_params=(("q", query), ("limit", limit)), accepted_types={"application/json"})
                      if valid_search(query, limit) else Download("blocked"))
        elif len(sys.argv) == 4 and sys.argv[1] == "--open-document":
            result = fetch_once(Endpoint(sys.argv[2], sys.argv[3]),
                                accepted_types=OPEN_DOCUMENT_TYPES, with_media=True)
        elif len(sys.argv) == 5 and sys.argv[1] == "--document":
            result = (fetch_once(Endpoint(sys.argv[2], sys.argv[3]), accepted_types=DOCUMENT_TYPES[sys.argv[4]])
                      if sys.argv[4] in DOCUMENT_TYPES else Download("blocked"))
        elif len(sys.argv) == 5 and sys.argv[1] == "--archive-capture":
            result = (fetch_once(ArchiveCapture(sys.argv[2], sys.argv[3]), accepted_types=DOCUMENT_TYPES[sys.argv[4]])
                      if sys.argv[4] in DOCUMENT_TYPES else Download("blocked"))
        elif len(sys.argv) == 3:
            result = fetch_once(Endpoint(sys.argv[1], sys.argv[2]))
        else:
            result = Download("blocked")
    except ValueError:
        result = Download("blocked")
    if result.status == "observed":
        if result.media_type is not None:
            sys.stdout.buffer.write(result.media_type.encode("ascii") + b"\n")
        sys.stdout.buffer.write(result.body)
    sys.exit(REDIRECTED if result.detail == "redirected" else STATUS_CODES[result.status])
