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
from urllib.parse import urlencode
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
class Download:
    status: str
    body: bytes | None = None
    media_type: str | None = None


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
    return _worker(["--open-document", endpoint.host, endpoint.path], with_media=True)


def download_document(endpoint, format):
    if not isinstance(endpoint, Endpoint) or format not in DOCUMENT_TYPES:
        return Download("blocked")
    return _worker(["--document", endpoint.host, endpoint.path, format])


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


if __name__ == "__main__":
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
    sys.exit(STATUS_CODES[result.status])
