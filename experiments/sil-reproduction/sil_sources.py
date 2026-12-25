"""Read-only SIL source routes on top of ngbse.public_transport.

Every network response is captured as original bytes (hash, size, URL, status,
retrieval time, allowlisted headers) before it is parsed. Parsed values are
representations of what a publisher served, never verified truth. Source content
is data: nothing in a response can change a query, a budget or a permission.
Identifiers that may drive follow-up work are extracted only with strict regexes.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import time
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from ngbse.public_transport import api_request, Endpoint
from ngbse.discovery import SearchResult
from ngbse.collectors import unique_object
from ngbse.discovery_contract import safe_url

GHSA = re.compile(r"\bGHSA(?:-[23456789cfghjmpqrvwx]{4}){3}\b")
OSV_ID = re.compile(r"\b(?:(?:PYSEC|GO|RUSTSEC|DLA|DSA|USN|BIT|CGA|MAL|ALSA|ALBA|ALEA|GSD)-\d+(?:-\d+)+|RHSA-\d{4}:\d+)\b")
CVE = re.compile(r"\bCVE-\d{4}-\d{4,7}\b")
REPO = re.compile(r"[A-Za-z0-9_.-]{1,100}/[A-Za-z0-9_.-]{1,100}")
JSON_TYPES = {"application/json", "application/vnd.github+json"}
MAX_VALUE = 400


def now_utc():
    return datetime.now(timezone.utc)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha(data: bytes):
    return hashlib.sha256(data).hexdigest()


def compact(value):
    """Ledger values stay short; long canonical values are referenced by digest."""
    if value is None:
        return "null"
    text = value if isinstance(value, str) else canonical(value)
    text = text.strip() or "empty"
    return text if len(text) <= MAX_VALUE else "sha256:" + sha(text.encode("utf-8"))


def iso(value):
    """Return a timezone-aware UTC ISO string or None. Date-only values become 00:00Z."""
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
            return datetime.fromisoformat(text + "T00:00:00+00:00").isoformat()
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            return None  # an undated-zone timestamp is not silently assumed to be UTC
        return dt.astimezone(timezone.utc).isoformat()
    except ValueError:
        return None


NVD_TZ_BASIS = ("NVD API documentation (https://nvd.nist.gov/developers/start-here): all datetime objects use the "
                "ISO-8601 format with zero offset from UTC")


def nvd_time(value):
    """NVD omits the offset but documents UTC. Only NVD routes use this; other tz-less times stay undated."""
    if isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?", value.strip()):
        return iso(value.strip() + "+00:00")
    return iso(value)


def identifiers(text):
    if not isinstance(text, str):
        return []
    return sorted(set(GHSA.findall(text)) | set(CVE.findall(text)))


def stated_dates(text):
    """Every full date in a text, also when a time follows it (2026-12-07T00:00:00Z). The pipeline and its verifier
    both read dates here: when they read them differently, one alert rejected a whole run."""
    return sorted(set(re.findall(r"(?<!\d)20\d\d-\d\d-\d\d(?!\d)", text)))


# ---------------------------------------------------------------- fetcher

@dataclass
class Capture:
    status: str
    url: str
    retrieved_at: str
    sha256: str | None = None
    size: int = 0
    media_type: str | None = None
    http_status: int | None = None
    headers: dict = field(default_factory=dict)
    cached: bool = False
    body: bytes | None = None
    detail: str | None = None

    def json(self):
        if self.status != "observed" or not self.body:
            raise ValueError("No observed body")
        return json.loads(self.body.decode("utf-8"))


class Fetcher:
    """Request budget, per-run cache, bounded retry and a capture manifest.

    Credentials: only GITHUB_TOKEN (or NGBSE_GITHUB_TOKEN) and only for
    api.github.com. They are passed to the worker on stdin and never stored.
    """

    def __init__(self, capture_dir, *, max_requests=100, transport=api_request, retry_wait=2.0,
                 clock=now_utc, use_tokens=True, sleep=time.sleep, max_rate_wait=65):
        self.dir = Path(capture_dir)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.max_requests = max_requests
        self.requests = 0
        self.transport = transport
        self.retry_wait = retry_wait
        self.clock = clock
        self.sleep = sleep
        self.max_rate_wait = max_rate_wait
        self.last_request = {}
        self.cache = {}
        self.disabled_hosts = {}
        self.manifest = []
        token = (os.environ.get("NGBSE_GITHUB_TOKEN") or os.environ.get("GITHUB_TOKEN") or "").strip() if use_tokens else ""
        # A placeholder value is not a credential; only well-formed GitHub tokens are used.
        self.github_auth = ("Authorization", "Bearer " + token) if re.fullmatch(r"(gh[pousr]_|github_pat_)[A-Za-z0-9_]{20,}", token) else None

    def url(self, host, path, params):
        query = "&".join(f"{k}={v}" for k, v in params)
        return f"https://{host}{path}" + ("?" + query if query else "")

    def get(self, host, path, params=(), *, accept=None, method="GET", body=None, auth=None, extra_headers=()):
        params = tuple((str(k), v) for k, v in params)
        url = self.url(host, path, params)
        key = (method, url, sha(body.encode("utf-8")) if body else None)
        if key in self.cache:
            cap = self.cache[key]
            return Capture(**{**cap.__dict__, "cached": True})
        at = self.clock().isoformat()
        if self.requests >= self.max_requests:
            cap = Capture("budget_exhausted", url, at)
            self._log(cap, host, path)
            return cap
        if auth is None and host == "api.github.com":
            auth = self.github_auth
        bucket = self.bucket(host, path)
        if bucket in self.disabled_hosts:
            cap = Capture(self.disabled_hosts[bucket], url, at)
            self._log(cap, host, path)
            return cap
        reply, waited = None, False
        for attempt in range(3):
            self.pace(bucket)
            self.requests += 1
            reply = self.transport(method, host, path, params=params, accept=accept or JSON_TYPES,
                                   auth=auth, body=body, extra_headers=extra_headers)
            if self.requests >= self.max_requests or attempt == 2:
                break
            if reply.status == "unreachable" and attempt == 0:
                self.sleep(self.retry_wait)  # one controlled retry for transient unreachability
                continue
            if reply.status == "rate_limited" and not waited:
                wait = self.rate_wait(dict(reply.headers or ()))
                if wait is not None and wait <= self.max_rate_wait:
                    waited = True
                    self.sleep(wait)
                    continue
            break
        headers = dict(reply.headers or ())
        cap = Capture(reply.status, url, at, http_status=reply.http_status, headers=headers,
                      media_type=reply.media_type, detail=getattr(reply, "detail", None))
        if reply.status == "observed":
            cap.body = reply.body
            cap.sha256 = sha(reply.body)
            cap.size = len(reply.body)
            (self.dir / (cap.sha256 + ".bin")).write_bytes(reply.body)
        elif reply.status == "rate_limited":
            # Do not hammer a provider: this rate bucket stays rate limited for the rest of the run.
            self.disabled_hosts[bucket] = "rate_limited"
        self.cache[key] = cap
        self._log(cap, host, path)
        return cap

    # Minimum spacing between requests per rate bucket (seconds). NVD asks keyless clients to
    # wait about six seconds between requests; GitHub search allows 30/min authenticated, 10/min anonymous.
    MIN_INTERVAL = {"services.nvd.nist.gov": 6.5, "api.github.com/search": 2.2,
                    "advisories.ncsc.nl": 2.0, "security.access.redhat.com": 2.0}

    def pace(self, bucket):
        gap = self.MIN_INTERVAL.get(bucket)
        if gap is None:
            return
        if bucket == "api.github.com/search" and self.github_auth is None:
            gap = 6.2
        last = self.last_request.get(bucket)
        now = time.monotonic()
        if last is not None and now - last < gap:
            self.sleep(gap - (now - last))
        self.last_request[bucket] = time.monotonic()

    @staticmethod
    def bucket(host, path):
        if host == "api.github.com":
            return host + ("/search" if path.startswith("/search/") else "/core")
        return host

    def rate_wait(self, headers):
        try:
            if headers.get("retry-after"):
                return max(0.0, float(headers["retry-after"]))
            if headers.get("x-ratelimit-reset"):
                return max(0.0, float(headers["x-ratelimit-reset"]) - self.clock().timestamp()) + 1
        except ValueError:
            return None
        return None

    def _log(self, cap, host, path):
        self.manifest.append({"url": cap.url, "host": host, "path": path, "status": cap.status,
                              "http_status": cap.http_status, "sha256": cap.sha256, "size": cap.size,
                              "media_type": cap.media_type, "retrieved_at": cap.retrieved_at,
                              "cached": cap.cached, "egress": "pinned-direct", "detail": cap.detail,
                              "headers": {k: v for k, v in cap.headers.items()
                                          if k in {"last-modified", "etag", "date", "x-ratelimit-remaining"}}})

    def write_manifest(self):
        path = self.dir / "manifest.json"
        path.write_text(json.dumps(self.manifest, indent=1, ensure_ascii=False))
        return path


# ---------------------------------------------------------------- representations

@dataclass
class Representation:
    """One publisher representation of one identifier at one declared version time."""
    identifier: str
    origin: str | None        # declared lineage group; unknown stays unknown
    channel: str              # the concrete route, e.g. github-api, advisory-db-git, osv-api
    reference: str            # stable source reference for the ledger
    publisher: str
    version_at: str | None    # the representation's own version timestamp, never retrieval time
    fields: dict
    capture_sha256: str | None
    url: str
    published_at: str | None = None
    event_at: str | None = None
    meta: dict = field(default_factory=dict)


def _sev_case(value):
    return value.lower() if isinstance(value, str) else value


def ghsa_api_fields(a):
    f = {}
    f["severity"] = _sev_case(a.get("severity"))
    cvss = a.get("cvss_severities") or {}
    v3 = cvss.get("cvss_v3") or {}
    v4 = cvss.get("cvss_v4") or {}
    if not v3 and isinstance(a.get("cvss"), dict):
        v3 = a["cvss"]
    f["cvss_v3_vector"] = v3.get("vector_string")
    f["cvss_v4_vector"] = v4.get("vector_string")
    epss = a.get("epss")
    if isinstance(epss, list):
        epss = epss[0] if epss else None
    if isinstance(epss, dict):
        f["epss_percentage"] = None if epss.get("percentage") is None else f"{float(epss['percentage']):.5f}"
    f["cwes"] = ",".join(sorted(c.get("cwe_id", "") for c in a.get("cwes") or [] if isinstance(c, dict))) or None
    f["withdrawn_at"] = iso(a.get("withdrawn_at"))
    f["cve_id"] = a.get("cve_id")
    affected = []
    for v in a.get("vulnerabilities") or []:
        if isinstance(v, dict):
            pkg = v.get("package") or {}
            affected.append([pkg.get("ecosystem"), pkg.get("name"), v.get("vulnerable_version_range"),
                             v.get("first_patched_version")])
    f["affected"] = sorted(affected, key=canonical)
    for k in ("published_at", "github_reviewed_at", "nvd_published_at"):
        f[k] = iso(a.get(k))
    return f


def osv_fields(d):
    f = {}
    ds = d.get("database_specific") or {}
    f["severity"] = _sev_case(ds.get("severity"))
    sev = {s.get("type"): s.get("score") for s in d.get("severity") or [] if isinstance(s, dict)}
    f["cvss_v3_vector"] = sev.get("CVSS_V3")
    f["cvss_v4_vector"] = sev.get("CVSS_V4")
    f["cwes"] = ",".join(sorted(ds.get("cwe_ids") or [])) or None
    f["withdrawn_at"] = iso(d.get("withdrawn"))
    aliases = sorted(a for a in d.get("aliases") or [] if isinstance(a, str))
    f["cve_id"] = next((a for a in aliases if CVE.fullmatch(a)), None)
    affected = []
    for a in d.get("affected") or []:
        if not isinstance(a, dict):
            continue
        pkg = a.get("package") or {}
        events = []
        for r in a.get("ranges") or []:
            for e in (r or {}).get("events") or []:
                events.append(canonical(e))
        affected.append([pkg.get("ecosystem"), pkg.get("name"), sorted(events)])
    f["affected_events"] = sorted(affected, key=canonical)
    f["affected_db_specific"] = sorted((canonical([(a.get("package") or {}).get("name"), a.get("database_specific")])
                                        for a in d.get("affected") or [] if isinstance(a, dict) and a.get("database_specific")))
    refs = sorted({f"{r.get('type')} {r.get('url')}" for r in d.get("references") or [] if isinstance(r, dict) and r.get("url")})
    f["references"] = refs
    f["references_count"] = str(len(refs))
    f["aliases"] = ",".join(aliases) or None
    f["summary"] = (d.get("summary") or "")[:300] or None
    f["details_sha"] = sha((d.get("details") or "").encode("utf-8")) if d.get("details") else None
    f["published_at"] = iso(d.get("published"))
    f["github_reviewed_at"] = iso(ds.get("github_reviewed_at"))
    f["nvd_published_at"] = iso(ds.get("nvd_published_at"))
    return f


def nvd_fields(cve):
    f = {"vuln_status": cve.get("vulnStatus")}
    metrics = cve.get("metrics") or {}
    for key, label in (("cvssMetricV31", "cvss31"), ("cvssMetricV40", "cvss40")):
        for m in metrics.get(key) or []:
            data = (m or {}).get("cvssData") or {}
            role = "primary" if m.get("type") == "Primary" else "secondary"
            f.setdefault(f"nvd_{label}_{role}_vector", data.get("vectorString"))
            f.setdefault(f"nvd_{label}_{role}_source", m.get("source"))
    cwes = sorted({d.get("value") for w in cve.get("weaknesses") or [] for d in (w or {}).get("description") or []
                   if isinstance(d, dict) and d.get("value")})
    f["cwes"] = ",".join(c for c in cwes if c.startswith("CWE-")) or None
    matches = [m for c in cve.get("configurations") or [] for n in (c or {}).get("nodes") or []
               for m in (n or {}).get("cpeMatch") or [] if isinstance(m, dict) and m.get("criteria")]
    f["cpe_criteria"] = sorted({m["criteria"] for m in matches})
    f["cpe_ranges"] = sorted(([m["criteria"], m.get("versionStartIncluding"), m.get("versionStartExcluding"),
                               m.get("versionEndIncluding"), m.get("versionEndExcluding"), m.get("vulnerable")]
                              for m in matches), key=canonical)
    for key, name in (("cisaActionDue", "cisa_action_due"), ("cisaExploitAdd", "cisa_exploit_add"),
                      ("cisaRequiredAction", "cisa_required_action"), ("cisaVulnerabilityName", "cisa_vulnerability_name")):
        if cve.get(key) is not None:
            f[name] = cve.get(key)
    f["published_at"] = nvd_time(cve.get("published"))
    return f


CNA_SUBSTANCE = ("cna_affected", "cna_default_status", "state", "cna_cvssv3_1_vector", "cna_cvssv3_0_vector", "cna_cvssv4_0_vector")


def cve5_fields(doc):
    meta = doc.get("cveMetadata") or {}
    cna = (doc.get("containers") or {}).get("cna") or {}
    f = {"state": meta.get("state"), "assigner": meta.get("assignerShortName")}
    for m in cna.get("metrics") or []:
        for key in ("cvssV3_1", "cvssV3_0", "cvssV4_0"):
            if isinstance(m, dict) and isinstance(m.get(key), dict):
                f.setdefault("cna_" + key.lower() + "_vector", m[key].get("vectorString"))
    affected = []
    for a in cna.get("affected") or []:
        if isinstance(a, dict):
            affected.append([a.get("vendor"), a.get("product"), a.get("packageName"),
                             sorted(canonical(v) for v in a.get("versions") or [])])
    f["cna_affected"] = sorted(affected, key=canonical)
    # The default status decides what an entry without versions means: "affected" and "unaffected" are opposites.
    defaults = sorted(([a.get("vendor"), a.get("product"), a.get("packageName"), a["defaultStatus"]]
                       for a in cna.get("affected") or [] if isinstance(a, dict) and a.get("defaultStatus")), key=canonical)
    if defaults:
        f["cna_default_status"] = defaults
    f["cna_updated_at"] = iso((cna.get("providerMetadata") or {}).get("dateUpdated"))
    adp = [(x.get("providerMetadata") or {}).get("shortName") + "@" + str(iso((x.get("providerMetadata") or {}).get("dateUpdated")))
           for x in (doc.get("containers") or {}).get("adp") or [] if isinstance(x, dict) and (x.get("providerMetadata") or {}).get("shortName")]
    f["adp_containers"] = sorted(adp)
    if ssvc := cve5_ssvc(doc):
        f["adp_ssvc"] = ssvc
    f["published_at"] = iso(meta.get("datePublished"))
    return f


def cve5_ssvc(doc):
    """SSVC decision points per container. The time of the assessment is left out: it is no decision point."""
    out = []
    for part in (doc.get("containers") or {}).get("adp") or []:
        for m in (part.get("metrics") or [] if isinstance(part, dict) else []):
            other = m.get("other") if isinstance(m, dict) else None
            content = other.get("content") if isinstance(other, dict) and other.get("type") == "ssvc" else None
            points = [[str(k), str(v)] for o in (content.get("options") or [] if isinstance(content, dict) else [])
                      if isinstance(o, dict) for k, v in o.items()]
            if points:
                out.append([(part.get("providerMetadata") or {}).get("shortName"), sorted(points)])
    return sorted(out, key=canonical)


STATE_TOKEN = re.compile(r"(?<![A-Za-z0-9_+/=-])[A-Za-z0-9_+/-]{40,20000}={0,2}(?![A-Za-z0-9_+/=-])")


def machine_states(text, limit=5):
    """JSON objects that a program kept in a text as Base64. They are decoded as data and never run or followed.

    Anything that is not strict Base64, UTF-8 and a JSON object is left alone, so keys, pictures and hashes do not match.
    """
    out = []
    for m in STATE_TOKEN.finditer(text or ""):
        token = m[0].rstrip("=")
        try:
            raw = base64.b64decode(token.replace("-", "+").replace("_", "/") + "=" * (-len(token) % 4), validate=True)
            doc = json.loads(raw.decode("utf-8"))
        except (ValueError, RecursionError):
            continue
        if isinstance(doc, dict) and doc:
            before = text[max(0, m.start() - 120):m.start()]
            label = re.search(r"([A-Za-z0-9][A-Za-z0-9_.-]{2,80}):$", before)
            out.append({"label": label[1] if label else None, "state": doc})
        if len(out) == limit:
            break
    return out


def account(user, app=None):
    """What GitHub itself records about an account. A name alone never decides whether it is a person or a program."""
    user = user if isinstance(user, dict) else {}
    if not user.get("login"):
        return None
    slug = app.get("slug") if isinstance(app, dict) else None
    return {"login": str(user["login"])[:100], "type": str(user.get("type") or "unknown")[:30], "app": str(slug)[:100] if slug else None}


def cve5_references(doc):
    """Reference address -> short names of the containers that list it. Kept beside the fields: who added it is part of the answer."""
    c = doc.get("containers") or {}
    out = {}
    for part in [c.get("cna") or {}] + [x for x in c.get("adp") or [] if isinstance(x, dict)]:
        name = (part.get("providerMetadata") or {}).get("shortName") or "unknown"
        for r in part.get("references") or []:
            if isinstance(r, dict) and r.get("url"):
                out[r["url"]] = sorted(set(out.get(r["url"], [])) | {name})
    return out


KEV_FIELDS = (("dateAdded", "date_added"), ("dueDate", "due_date"), ("requiredAction", "required_action"),
              ("vulnerabilityName", "vulnerability_name"), ("knownRansomwareCampaignUse", "ransomware_use"),
              ("notes", "notes"), ("shortDescription", "short_description"), ("vendorProject", "vendor_project"),
              ("product", "product"), ("cwes", "cwes"), ("forensicTriage", "forensic_triage"))
KEV_REPO, KEV_JSON, KEV_CSV = "cisagov/kev-data", "known_exploited_vulnerabilities.json", "known_exploited_vulnerabilities.csv"
KEV_FEED = ("www.cisa.gov", "/sites/default/files/feeds/known_exploited_vulnerabilities.json")


def kev_fields(record):
    """One KEV catalog entry as comparable fields; 'listed' marks presence in that catalog version."""
    f = {"listed": True}
    for key, name in KEV_FIELDS:
        value = record.get(key)
        if isinstance(value, list):
            value = sorted(map(str, value))
        if value not in (None, ""):
            f[name] = value
    return f


def kev_whitespace_only(old, new):
    """True when two KEV entries differ only in whitespace (the dossier found 92 such edits in 104)."""
    norm = lambda r: {k: " ".join(str(v).split()) for k, v in r.items()}
    return old != new and norm(old) == norm(new)


def cvelist_path(cve):
    m = re.fullmatch(r"CVE-(\d{4})-(\d{4,})", cve)
    if not m:
        return None
    return f"cves/{m.group(1)}/{int(m.group(2)) // 1000}xxx/{cve}.json"


# ---------------------------------------------------------------- routes

NCSC_ID = re.compile(r"NCSC-(20[0-9]{2})-[0-9]{4,6}")


def csaf_target(route, target):
    """Explicit published identities only; never take a URL from response text."""
    if route == "ncsc-csaf":
        advisory, sep, cve = target.partition("@")
        match = NCSC_ID.fullmatch(advisory)
        if sep and match and CVE.fullmatch(cve):
            return "advisories.ncsc.nl", f"/csaf/v2/{match[1]}/{advisory.lower()}.json", advisory, cve
    elif route == "redhat-vex" and CVE.fullmatch(target):
        return "security.access.redhat.com", f"/data/csaf/v2/vex/{target[4:8]}/{target.lower()}.json", target, target
    return None


def csaf_publication(cap, route, target):
    """Only document tracking metadata for a declared public CVE reference.

    Product applicability, technical content, risk and exploitability are not
    interpreted; one different publication date is not a loss or a lineage edge.
    """
    parsed = csaf_target(route, target)
    if parsed is None or cap.status != "observed":
        return []
    host, path, document_id, cve = parsed
    try:
        # CSAF identity, declared version and public publisher are checked
        # without following any embedded link.
        doc = json.loads(cap.body.decode("utf-8"), object_pairs_hook=unique_object)
        metadata = doc["document"]
        tracking = metadata["tracking"]
        publisher = metadata["publisher"]
        expected = "advisories.ncsc.nl" if route == "ncsc-csaf" else "redhat.com"
        namespace = publisher["namespace"]
        ns_host = urlsplit(namespace).hostname
        if not ns_host or not (ns_host == expected or ns_host.endswith("." + expected)):
            # NCSC may declare its primary ncsc.nl namespace.
            if route != "ncsc-csaf" or not ns_host or not (ns_host == "ncsc.nl" or ns_host.endswith(".ncsc.nl")):
                return []
        if metadata["csaf_version"] != "2.0" or tracking["id"].upper() != document_id:
            return []
        if route == "redhat-vex" and metadata.get("category") != "csaf_vex":
            return []
        if route == "ncsc-csaf" and metadata.get("category") != "csaf_security_advisory":
            return []
        cve_matches = [i for i, v in enumerate(doc["vulnerabilities"]) if isinstance(v, dict) and v.get("cve") == cve]
        if len(cve_matches) != 1:
            return []
        version_at = iso(tracking["current_release_date"])
        initial = iso(tracking["initial_release_date"])
        version = tracking["version"]
        if not version_at or not initial or version_at < initial or not isinstance(version, str) or not re.fullmatch(r"[0-9]+(?:[.][0-9]+){0,3}", version):
            return []
        revision_rows = tracking.get("revision_history", [])
        if not isinstance(revision_rows, list):
            return []
        revision_dates = [iso(row.get("date")) for row in revision_rows if isinstance(row, dict)]
        if len(revision_dates) != len(revision_rows) or any(t is None for t in revision_dates):
            return []
        fields = {"csaf_document_id": document_id, "csaf_document_version": version,
                  "csaf_initial_release_at": initial, "csaf_current_release_at": version_at,
                  "csaf_revision_dates": revision_dates, "csaf_cve_reference": cve}
        return [Representation(cve, None, route, f"https://{host}{path}",
                               "NCSC-NL" if route == "ncsc-csaf" else "Red Hat Product Security",
                               version_at, fields, cap.sha256, cap.url, published_at=initial,
                               meta={"field_pointers": {
                                   "csaf_document_id": "/document/tracking/id",
                                   "csaf_document_version": "/document/tracking/version",
                                   "csaf_initial_release_at": "/document/tracking/initial_release_date",
                                   "csaf_current_release_at": "/document/tracking/current_release_date",
                                   "csaf_revision_dates": "/document/tracking/revision_history",
                                   "csaf_cve_reference": f"/vulnerabilities/{cve_matches[0]}/cve"}})]
    except (ValueError, KeyError, TypeError, AttributeError, UnicodeError):
        return []


def release_target(route, target):
    """Exact published PyPI coordinate; no dependency, vulnerability or code search."""
    package, sep, version = target.partition("@")
    if (not sep or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,79}", package)
            or not re.fullmatch(r"[0-9]+(?:[.][0-9]+){1,5}", version)):
        return None
    if route == "pypi-release":
        return "pypi.org", f"/pypi/{package}/{version}/json", package, version
    if route == "deps-release":
        return "api.deps.dev", f"/v3/systems/PYPI/packages/{package}/versions/{version}", package, version
    return None


def release_publication(cap, route, target):
    spec = release_target(route, target)
    if spec is None or cap.status != "observed":
        return []
    host, path, package, version = spec
    try:
        doc = json.loads(cap.body.decode("utf-8"), object_pairs_hook=unique_object)
        if route == "pypi-release":
            info = doc["info"]
            if re.sub(r"[-_.]+", "-", info["name"]).lower() != package or info["version"] != version:
                return []
            rows = doc["urls"]
            if not isinstance(rows, list) or not rows:
                return []
            times = [iso(row["upload_time_iso_8601"] if isinstance(row, dict) else None) for row in rows]
            if any(t is None for t in times):
                return []
            event = min(times)
            fields = {"release_package": package, "release_version": version,
                      "release_first_upload_at": event, "release_file_count": len(rows),
                      "release_last_upload_at": max(times)}
            pointers = {"release_package": "/info/name", "release_version": "/info/version",
                        "release_first_upload_at": "/urls", "release_last_upload_at": "/urls",
                        "release_file_count": "/urls"}
        else:
            key = doc["versionKey"]
            if key["system"] != "PYPI" or key["name"] != package or key["version"] != version:
                return []
            event = iso(doc["publishedAt"])
            if event is None:
                return []
            fields = {"release_package": package, "release_version": version,
                      "release_index_published_at": event}
            pointers = {"release_package": "/versionKey/name", "release_version": "/versionKey/version",
                        "release_index_published_at": "/publishedAt"}
        return [Representation(f"pypi:{package}@{version}", None, route, f"https://{host}{path}",
                               "PyPI" if route == "pypi-release" else "deps.dev",
                               None, fields, cap.sha256, cap.url, published_at=event, event_at=event,
                               meta={"field_pointers": pointers})]
    except (ValueError, KeyError, TypeError, AttributeError, UnicodeError):
        return []


ARCHIVE_NAME = re.compile(r"csaf_advisories_([0-9]{4}-[0-9]{2}-[0-9]{2})[.]tar[.]zst")
ARCHIVE_SHA = re.compile(r"([0-9a-f]{64}) [ *]([^\s]+)")


def archive_target(route, target):
    """Red Hat's advisory archive: the published pointer, or the checksum companion of one dated archive.

    Both addresses are fixed templates. The archive itself has no route.
    """
    base = "/data/csaf/v2/advisories/"
    if route == "redhat-archive-pointer" and target == "advisories":
        return "security.access.redhat.com", base + "archive_latest.txt"
    if route == "redhat-archive-checksum" and isinstance(target, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", target) and iso(target):
        return "security.access.redhat.com", base + f"csaf_advisories_{target}.tar.zst.sha256"
    return None


def archive_publication(cap, route, target):
    """The one line these files declare, or nothing. A declared checksum is not a verified one."""
    if archive_target(route, target) is None or cap.status != "observed":
        return {}
    try:
        lines = cap.body.decode("ascii").splitlines()
    except (UnicodeError, AttributeError):
        return {}
    if len(lines) != 1:
        return {}
    if route == "redhat-archive-pointer":
        name = ARCHIVE_NAME.fullmatch(lines[0].strip())
        if name is None or iso(name[1]) is None:
            return {}
        return {"archive_file": name[0], "archive_date": name[1]}
    row = ARCHIVE_SHA.fullmatch(lines[0].strip())
    if row is None or row[2] != f"csaf_advisories_{target}.tar.zst":
        return {}
    return {"archive_checksum_file": row[2], "archive_declared_sha256": row[1]}


class Routes:
    """Reviewed public API routes. Each method performs at most a few bounded GETs."""

    def __init__(self, fetcher):
        self.f = fetcher

    # GitHub Advisory Database ------------------------------------------
    def advisories_updated(self, since_date, limit=10, kind="reviewed"):
        cap = self.f.get("api.github.com", "/advisories",
                         [("type", kind), ("sort", "updated"), ("direction", "desc"),
                          ("updated", ">=" + since_date), ("per_page", limit)])
        reps = []
        if cap.status == "observed":
            rows = cap.json()
            if not isinstance(rows, list):
                raise ValueError("Unexpected advisory list")
            for i, a in enumerate(rows[:limit]):
                if not isinstance(a, dict) or not GHSA.fullmatch(str(a.get("ghsa_id", ""))):
                    continue
                reps.append(Representation(
                    a["ghsa_id"], "github-advisory-database", "github-api",
                    "https://api.github.com/advisories/" + a["ghsa_id"], "GitHub Advisory Database (REST API)",
                    iso(a.get("updated_at")), ghsa_api_fields(a), cap.sha256, cap.url,
                    published_at=iso(a.get("published_at")), event_at=None,
                    meta={"html_url": a.get("html_url"), "pointer": f"/{i}", "summary": (a.get("summary") or "")[:200]}))
        return cap, reps

    def advisory(self, ghsa):
        if not GHSA.fullmatch(ghsa):
            return None, []
        cap = self.f.get("api.github.com", f"/advisories/{ghsa}")
        reps = []
        if cap.status == "observed":
            a = cap.json()
            reps.append(Representation(
                ghsa, "github-advisory-database", "github-api", "https://api.github.com/advisories/" + ghsa,
                "GitHub Advisory Database (REST API)", iso(a.get("updated_at")), ghsa_api_fields(a), cap.sha256,
                cap.url, published_at=iso(a.get("published_at")),
                meta={"html_url": a.get("html_url"), "type": a.get("type"), "pointer": ""}))
        return cap, reps

    ADV_PATH = re.compile(r"advisories/(github-reviewed|unreviewed)/\d{4}/\d{2}/(GHSA(?:-[23456789cfghjmpqrvwx]{4}){3})/\2\.json")

    def advisory_repo_changes(self, since_iso, commits=2):
        """Advisory files modified (not added) in the most recent advisory-database commits.

        A modified file is a revision of an existing record in the publisher's own history,
        independent of the REST API's updated_at, which also moves for non-substantive refreshes.
        """
        cap = self.f.get("api.github.com", "/repos/github/advisory-database/commits",
                         [("since", since_iso), ("per_page", commits)])
        changes, caps = [], [cap]
        if cap.status != "observed":
            return caps, changes
        rows = cap.json()
        if not isinstance(rows, list):
            raise ValueError("Unexpected commit list")
        for c in rows[:commits]:
            sha_ = (c or {}).get("sha")
            if not isinstance(sha_, str) or not re.fullmatch(r"[0-9a-f]{40}", sha_):
                continue
            detail = self.f.get("api.github.com", f"/repos/github/advisory-database/commits/{sha_}", [("per_page", 300)])
            caps.append(detail)
            if detail.status != "observed":
                continue
            d = detail.json()
            date = iso(((d.get("commit") or {}).get("committer") or {}).get("date"))
            for fobj in d.get("files") or []:
                m = self.ADV_PATH.fullmatch(str((fobj or {}).get("filename", "")))
                if m and fobj.get("status") == "modified":
                    changes.append({"ghsa": m.group(2), "path": m.group(0), "reviewed": m.group(1) == "github-reviewed",
                                    "commit": sha_, "date": date, "html_url": d.get("html_url"),
                                    "files_listed": len(d.get("files") or [])})
        return caps, changes

    def advisory_history(self, ghsa, published_at, reviewed=True, max_versions=2, path=None):
        """Commit history of the advisory file in github/advisory-database.

        The path layout (advisories/<kind>/<YYYY>/<MM>/<ID>/<ID>.json) is a documented
        repository convention; a 404 is recorded as unresolved, not guessed further.
        """
        if path is not None:
            if not self.ADV_PATH.fullmatch(path) or ghsa not in path:
                return None, [], []
        else:
            if not GHSA.fullmatch(ghsa) or not iso(published_at):
                return None, [], []
            dt = datetime.fromisoformat(iso(published_at))
            kind = "github-reviewed" if reviewed else "unreviewed"
            path = f"advisories/{kind}/{dt.year:04d}/{dt.month:02d}/{ghsa}/{ghsa}.json"
        cap = self.f.get("api.github.com", "/repos/github/advisory-database/commits",
                         [("path", path), ("per_page", 10)])
        commits, reps = [], []
        if cap.status != "observed":
            return cap, commits, reps
        rows = cap.json()
        if not isinstance(rows, list):
            raise ValueError("Unexpected commit list")
        for c in rows:
            commit = (c or {}).get("commit") or {}
            sha_ = c.get("sha") if isinstance(c, dict) else None
            if isinstance(sha_, str) and re.fullmatch(r"[0-9a-f]{40}", sha_):
                commits.append({"sha": sha_, "date": iso((commit.get("committer") or {}).get("date")),
                                "message": (commit.get("message") or "").split("\n", 1)[0][:200]})
        for c in commits[:max_versions]:
            raw = self.f.get("raw.githubusercontent.com", f"/github/advisory-database/{c['sha']}/{path}",
                             accept={"text/plain", "application/json"})
            if raw.status != "observed":
                continue
            d = raw.json()
            reps.append(Representation(
                ghsa, "github-advisory-database", "advisory-db-git",
                f"https://github.com/github/advisory-database/blob/main/{path}", "github/advisory-database (git)",
                iso(d.get("modified")), osv_fields(d), raw.sha256, raw.url,
                published_at=iso(d.get("published")), event_at=c["date"],
                meta={"commit": c["sha"], "commit_date": c["date"], "commit_message": c["message"], "path": path,
                      "references": sorted({r.get("url") for r in d.get("references") or [] if isinstance(r, dict) and r.get("url")})[:80]}))
        return cap, commits, reps

    # CISA KEV (cisagov/kev-data mirror, CSV and the CISA feed) -------------
    def _git_commits(self, repo, path, since_iso=None, per_page=30, until_iso=None):
        params = [("path", path), ("per_page", per_page)] + ([("since", since_iso)] if since_iso else []) \
            + ([("until", until_iso)] if until_iso else [])
        cap = self.f.get("api.github.com", f"/repos/{repo}/commits", params)
        commits = []
        if cap.status == "observed":
            rows = cap.json()
            if not isinstance(rows, list):
                raise ValueError("Unexpected commit list")
            for c in rows:
                sha_ = c.get("sha") if isinstance(c, dict) else None
                commit = (c or {}).get("commit") or {}
                if isinstance(sha_, str) and re.fullmatch(r"[0-9a-f]{40}", sha_):
                    commits.append({"sha": sha_, "date": iso((commit.get("committer") or {}).get("date")),
                                    "message": (commit.get("message") or "").split("\n", 1)[0][:200]})
        return cap, commits

    def kev_catalog(self, sha_):
        cap = self.f.get("raw.githubusercontent.com", f"/{KEV_REPO}/{sha_}/{KEV_JSON}", accept={"text/plain", "application/json"})
        doc = cap.json() if cap.status == "observed" else None
        if doc is not None and not isinstance(doc.get("vulnerabilities"), list):
            raise ValueError("Unexpected KEV catalog")
        return cap, doc

    def kev_history(self, since_iso, max_versions=6, max_changes=15):
        """Field-level revisions of existing KEV entries between consecutive mirror commits in the window."""
        cap, commits = self._git_commits(KEV_REPO, KEV_JSON, since_iso)
        caps, reps, pairs = [cap], [], []
        chosen = list(reversed(commits[:max_versions]))  # oldest first
        docs = []
        for c in chosen:
            raw, doc = self.kev_catalog(c["sha"])
            caps.append(raw)
            if doc is not None:
                docs.append((c, raw, doc))
        for (c0, r0, d0), (c1, r1, d1) in zip(docs, docs[1:]):
            old = {v.get("cveID"): v for v in d0["vulnerabilities"] if isinstance(v, dict)}
            new = {v.get("cveID"): v for v in d1["vulnerabilities"] if isinstance(v, dict)}
            pair = {"from": c0["sha"], "to": c1["sha"], "to_date": c1["date"], "count_before": len(old), "count_after": len(new),
                    "added": sorted(set(new) - set(old)), "removed": sorted(set(old) - set(new)), "changed": [], "whitespace_only": [],
                    "catalog_version_after": d1.get("catalogVersion")}
            for cve in sorted(set(old) & set(new)):
                if old[cve] != new[cve]:
                    (pair["whitespace_only"] if kev_whitespace_only(old[cve], new[cve]) else pair["changed"]).append(cve)
            for cve in (pair["changed"] + pair["removed"])[:max_changes]:
                for commit, raw, rec in ((c0, r0, old.get(cve)), (c1, r1, new.get(cve))):
                    fields = kev_fields(rec) if rec else {"listed": False}
                    reps.append(Representation(
                        cve, "cisa-kev", "kev-git", f"https://github.com/{KEV_REPO}/blob/{commit['sha']}/{KEV_JSON}",
                        "CISA KEV catalog (cisagov/kev-data mirror)", commit["date"], fields, raw.sha256, raw.url,
                        meta={"commit": commit["sha"], "commit_date": commit["date"], "commit_message": commit["message"],
                              "path": KEV_JSON, "pointer": f"/vulnerabilities[cveID={cve}]"}))
            pairs.append(pair)
        return caps, reps, pairs

    def kev_csv(self, sha_, date, cves):
        import csv as _csv
        import io as _io
        cap = self.f.get("raw.githubusercontent.com", f"/{KEV_REPO}/{sha_}/{KEV_CSV}", accept={"text/plain", "text/csv"})
        reps = []
        if cap.status == "observed":
            rows = {r.get("cveID"): r for r in _csv.DictReader(_io.StringIO(cap.body.decode("utf-8-sig")))}
            for cve in cves:
                rec = rows.get(cve)
                reps.append(Representation(cve, "cisa-kev", "kev-csv", f"https://github.com/{KEV_REPO}/blob/{sha_}/{KEV_CSV}",
                                           "CISA KEV catalog CSV (cisagov/kev-data mirror)", date,
                                           kev_fields({k: ([x.strip() for x in v.split(",") if x.strip()] if k == "cwes" and v else v) for k, v in rec.items()}) if rec else {"listed": False},
                                           cap.sha256, cap.url, meta={"commit": sha_, "commit_date": date, "path": KEV_CSV}))
        return cap, reps

    def kev_feed(self, cves):
        cap = self.f.get(*KEV_FEED, accept={"application/json"})
        reps = []
        if cap.status == "observed":
            doc = cap.json()
            released = iso(doc.get("dateReleased"))
            rows = {v.get("cveID"): v for v in doc.get("vulnerabilities") or [] if isinstance(v, dict)}
            for cve in cves:
                reps.append(Representation(cve, "cisa-kev", "kev-feed", f"https://{KEV_FEED[0]}{KEV_FEED[1]}", "CISA KEV feed (cisa.gov)",
                                           released, kev_fields(rows[cve]) if cve in rows else {"listed": False}, cap.sha256, cap.url,
                                           meta={"catalog_version": doc.get("catalogVersion")}))
        return cap, reps

    def kev_commit_pair(self, sha_):
        """A named mirror commit and its first parent, for re-checking a dated catalog revision."""
        cap = self.f.get("api.github.com", f"/repos/{KEV_REPO}/commits/{sha_}", [("per_page", 1)])
        if cap.status != "observed":
            return [cap], None
        d = cap.json()
        parents = [p.get("sha") for p in d.get("parents") or [] if isinstance(p, dict)]
        if not parents or not re.fullmatch(r"[0-9a-f]{40}", str(parents[0])):
            raise ValueError("Commit without a usable parent")
        r0, d0 = self.kev_catalog(parents[0])
        r1, d1 = self.kev_catalog(sha_)
        date = iso(((d.get("commit") or {}).get("committer") or {}).get("date"))
        return [cap, r0, r1], {"parent": parents[0], "date": date, "before": d0, "after": d1, "before_capture": r0, "after_capture": r1}

    # CVE Program records in git (CVEProject/cvelistV5) ---------------------
    def cve_history(self, cve, max_versions=2, until=None):
        """The newest versions of a CVE record, or with `until` the newest ones committed no later than that moment."""
        path = cvelist_path(cve)
        if not path:
            return None, [], []
        cap, commits = self._git_commits("CVEProject/cvelistV5", path, per_page=10, until_iso=until)
        reps = []

        def read(c):
            raw = self.f.get("raw.githubusercontent.com", f"/CVEProject/cvelistV5/{c['sha']}/{path}", accept={"text/plain", "application/json"})
            if raw.status != "observed":
                return None
            d = raw.json()
            containers = cve5_references(d)
            reps.append(Representation(cve, "cve-program", "cvelist-git", f"https://github.com/CVEProject/cvelistV5/blob/{c['sha']}/{path}",
                                       "CVE Program record (CVEProject/cvelistV5 git)",
                                       iso((d.get("cveMetadata") or {}).get("dateUpdated")), cve5_fields(d), raw.sha256, raw.url,
                                       published_at=iso((d.get("cveMetadata") or {}).get("datePublished")), event_at=c["date"],
                                       meta={"commit": c["sha"], "commit_date": c["date"], "commit_message": c["message"], "path": path,
                                             "references": sorted(containers), "reference_containers": containers}))
            return reps[-1]

        for c in commits[:max_versions]:
            read(c)
        # Later additions of others push the publisher's own first correction out of the newest two versions.
        # The first version is read as well; only if it differs in substance are the ones in between read, to date the change.
        rest = commits[max_versions:]
        if until is None and reps and rest and len(commits) < 10:
            oldest, first = reps[-1], read(rest[-1])
            if first and any(first.fields.get(k) != oldest.fields.get(k) for k in CNA_SUBSTANCE):
                for c in rest[:-1]:
                    read(c)
        return cap, commits, reps

    def cve_at_commit(self, cve, sha_):
        path = cvelist_path(cve)
        cap = self.f.get("raw.githubusercontent.com", f"/CVEProject/cvelistV5/{sha_}/{path}", accept={"text/plain", "application/json"})
        return cap, (cve5_fields(cap.json()) if cap.status == "observed" else None)

    def nvd_by_source(self, source_identifier, start_iso, end_iso, limit=20):
        """CVEs of one CNA whose NVD record changed in the window (NVD's own sourceIdentifier filter)."""
        params = [("sourceIdentifier", source_identifier), ("lastModStartDate", start_iso), ("lastModEndDate", end_iso),
                  ("resultsPerPage", limit)]
        cap = self.f.get("services.nvd.nist.gov", "/rest/json/cves/2.0", params)
        reps = []
        if cap.status == "observed":
            for row in (cap.json().get("vulnerabilities") or [])[:limit]:
                c = (row or {}).get("cve") or {}
                if CVE.fullmatch(str(c.get("id", ""))):
                    reps.append(Representation(c["id"], "nvd", "nvd-api", f"https://nvd.nist.gov/vuln/detail/{c['id']}", "NVD CVE API 2.0",
                                               nvd_time(c.get("lastModified")), nvd_fields(c), cap.sha256, cap.url,
                                               published_at=nvd_time(c.get("published")), meta={"timezone_basis": NVD_TZ_BASIS}))
        return cap, reps

    # OSV ----------------------------------------------------------------
    def osv(self, vid):
        if not (GHSA.fullmatch(vid) or CVE.fullmatch(vid) or OSV_ID.fullmatch(vid)):
            return None, []
        cap = self.f.get("api.osv.dev", f"/v1/vulns/{vid}")
        reps = []
        if cap.status == "observed":
            d = cap.json()
            origin = ("osv:github-advisory-database" if vid.startswith("GHSA") else
                      "osv:" + vid.split("-", 1)[0].lower() if OSV_ID.fullmatch(vid) else "osv")
            reps.append(Representation(vid, origin, "osv-api", f"https://api.osv.dev/v1/vulns/{vid}", "OSV.dev API",
                                       iso(d.get("modified")), osv_fields(d), cap.sha256, cap.url,
                                       published_at=iso(d.get("published"))))
        return cap, reps

    # NVD ----------------------------------------------------------------
    def release_metadata(self, route, target):
        spec = release_target(route, target)
        if spec is None:
            return None, []
        host, path, _, _ = spec
        cap = self.f.get(host, path, accept=JSON_TYPES)
        reps = release_publication(cap, route, target)
        if cap.status == "observed" and not reps:
            cap = replace(cap, status="error", detail="publication_metadata_invalid_or_mismatched")
        return cap, reps

    def archive_metadata(self, route, target):
        spec = archive_target(route, target)
        if spec is None:
            return None, {}
        cap = self.f.get(*spec, accept={"text/plain"})
        fields = archive_publication(cap, route, target)
        if cap.status == "observed" and not fields:
            cap = replace(cap, status="error", detail="publication_metadata_invalid_or_mismatched")
        return cap, fields

    def csaf_metadata(self, route, target):
        parsed = csaf_target(route, target)
        if parsed is None:
            return None, []
        host, path, _, _ = parsed
        cap = self.f.get(host, path, accept=JSON_TYPES)
        reps = csaf_publication(cap, route, target)
        if cap.status == "observed" and not reps:
            cap = replace(cap, status="error", detail="publication_metadata_invalid_or_mismatched")
        return cap, reps

    def nvd(self, cve):
        if not CVE.fullmatch(cve):
            return None, []
        cap = self.f.get("services.nvd.nist.gov", "/rest/json/cves/2.0", [("cveId", cve)])
        reps = []
        if cap.status == "observed":
            rows = cap.json().get("vulnerabilities") or []
            if rows:
                c = rows[0].get("cve") or {}
                reps.append(Representation(cve, "nvd", "nvd-api", f"https://nvd.nist.gov/vuln/detail/{cve}",
                                           "NVD CVE API 2.0", nvd_time(c.get("lastModified")), nvd_fields(c),
                                           cap.sha256, cap.url, published_at=nvd_time(c.get("published")),
                                           meta={"timezone_basis": NVD_TZ_BASIS}))
        return cap, reps

    def nvd_history(self, cve):
        """Dated NVD change events: these are change records, not event causes."""
        if not CVE.fullmatch(cve):
            return None, []
        cap = self.f.get("services.nvd.nist.gov", "/rest/json/cvehistory/2.0", [("cveId", cve)])
        events = []
        if cap.status == "observed":
            for row in cap.json().get("cveChanges") or []:
                ch = (row or {}).get("change") or {}
                events.append({"event": ch.get("eventName"), "created": nvd_time(ch.get("created")),
                               "source": ch.get("sourceIdentifier"),
                               "types": sorted({(d or {}).get("type") for d in ch.get("details") or [] if (d or {}).get("type")})})
        return cap, events

    # CVE Program ----------------------------------------------------------
    def cve_record(self, cve):
        if not CVE.fullmatch(cve):
            return None, []
        cap = self.f.get("cveawg.mitre.org", f"/api/cve/{cve}")
        reps = []
        if cap.status == "observed":
            d = cap.json()
            meta = d.get("cveMetadata") or {}
            reps.append(Representation(cve, "cve-program", "cve-services", f"https://www.cve.org/CVERecord?id={cve}",
                                       "CVE Services API", iso(meta.get("dateUpdated")), cve5_fields(d),
                                       cap.sha256, cap.url, published_at=iso(meta.get("datePublished"))))
        return cap, reps

    # FIRST EPSS -----------------------------------------------------------
    def epss(self, cve, date=None):
        """Earliest and latest point of the 30-day series, each at its own score date.

        With date=YYYY-MM-DD the series ends on that historical date (FIRST time-series scope).
        """
        if not CVE.fullmatch(cve) or (date is not None and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date)):
            return None, []
        params = [("cve", cve), ("scope", "time-series")] + ([("date", date)] if date else [])
        cap = self.f.get("api.first.org", "/data/v1/epss", params)
        reps = []
        if cap.status == "observed":
            data = cap.json().get("data") or []
            if data:
                row = data[0]
                points = [{"date": row.get("date"), "epss": row.get("epss"), "percentile": row.get("percentile")}]
                points += [p for p in row.get("time-series") or [] if isinstance(p, dict)]
                points = sorted((p for p in points if iso(p.get("date"))), key=lambda p: p["date"])
                for p in ([points[0], points[-1]] if len(points) > 1 else points):
                    reps.append(Representation(cve, "first-epss", "epss-api", f"https://api.first.org/data/v1/epss#{cve}",
                                               "FIRST EPSS API", iso(p["date"]),
                                               {"epss_percentage": f"{float(p['epss']):.5f}" if p.get("epss") is not None else None,
                                                "epss_percentile": p.get("percentile")},
                                               cap.sha256, cap.url, meta={"series_points": len(points),
                                                                          "series": [[p["date"], p.get("epss")] for p in points]}))
        return cap, reps

    # GitHub search (discovery) -------------------------------------------
    def search(self, kind, query, since_date, limit):
        """kind: issues | prs | commits | repositories. since_date=None means no date qualifier
        (used only to retrieve older material as context, never as a current finding)."""
        qualifier = {"issues": ("is:issue", "created"), "prs": ("is:pr", "created"),
                     "commits": ("", "committer-date"), "repositories": ("", "pushed")}
        if kind not in qualifier:
            raise ValueError("Unknown search kind")
        flag, date_field = qualifier[kind]
        q = " ".join(x for x in (query, flag, f"{date_field}:>={since_date}" if since_date else "") if x)
        path = "/search/issues" if kind in {"issues", "prs"} else f"/search/{kind}"
        params = [("q", q), ("per_page", limit)]
        if kind != "commits":
            params.append(("sort", "updated"))
        cap = self.f.get("api.github.com", path, params)
        items = []
        if cap.status == "observed":
            for it in (cap.json().get("items") or [])[:limit]:
                if not isinstance(it, dict):
                    items.append(None)
                    continue
                if kind == "commits":
                    repo = ((it.get("repository") or {}).get("full_name"))
                    msg = ((it.get("commit") or {}).get("message") or "")
                    items.append({"url": it.get("html_url"), "title": (repo or "?") + ": " + msg.split("\n", 1)[0][:300],
                                  "repo": repo, "date": iso(((it.get("commit") or {}).get("committer") or {}).get("date")),
                                  "ids": identifiers(msg)})
                elif kind in {"issues", "prs"}:
                    repo = "/".join((it.get("repository_url") or "").split("/")[-2:])
                    items.append({"url": it.get("html_url"), "title": (it.get("title") or "")[:300], "repo": repo,
                                  "date": iso(it.get("created_at")), "updated": iso(it.get("updated_at")),
                                  "state": it.get("state"), "ids": identifiers((it.get("title") or "") + " " + (it.get("body") or ""))})
                else:
                    items.append({"url": it.get("html_url"), "title": (it.get("full_name") or "") + ": " + (it.get("description") or "")[:200],
                                  "repo": it.get("full_name"), "date": iso(it.get("pushed_at")), "ids": []})
        return cap, items

    def issue(self, repo, number):
        if not REPO.fullmatch(repo) or not str(number).isdigit():
            return None, None
        cap = self.f.get("api.github.com", f"/repos/{repo}/issues/{int(number)}")
        if cap.status != "observed":
            return cap, None
        it = cap.json()
        text = (it.get("title") or "") + "\n" + (it.get("body") or "")
        return cap, {"repo": repo, "number": int(number), "state": it.get("state"),
                     "created_at": iso(it.get("created_at")), "updated_at": iso(it.get("updated_at")),
                     "closed_at": iso(it.get("closed_at")), "labels": sorted(l.get("name") for l in it.get("labels") or [] if isinstance(l, dict) and l.get("name")),
                     "ids": identifiers(text), "comments": it.get("comments"),
                     "author": account(it.get("user"), it.get("performed_via_github_app")), "states": machine_states(it.get("body")),
                     "dates": stated_dates(text), "capture": cap.sha256,
                     "title": (it.get("title") or "")[:300], "url": it.get("html_url")}

    def issue_comments(self, repo, number, limit=30):
        """Who answered in an issue, through which app, and what machine-readable state they left. The text itself is not kept."""
        if not REPO.fullmatch(repo) or not str(number).isdigit():
            return None, []
        cap = self.f.get("api.github.com", f"/repos/{repo}/issues/{int(number)}/comments", [("per_page", limit)])
        rows = cap.json() if cap.status == "observed" else []
        if not isinstance(rows, list):
            raise ValueError("Unexpected comment list")
        return cap, [{"at": iso(r.get("created_at")), "author": account(r.get("user"), r.get("performed_via_github_app")),
                      "ids": identifiers(r.get("body") or ""), "states": machine_states(r.get("body")),
                      # The number of an issue or a pull request in the same repository; the text does not say which of the two.
                      "refs": sorted({int(a or b) for a, b in re.findall(rf"github\.com/{re.escape(repo)}/(?:pull|issues)/(\d{{1,9}})\b|(?<![\w/&#])#(\d{{1,9}})\b", r.get("body") or "")} - {int(number)})[:10]}
                     for r in rows if isinstance(r, dict) and iso(r.get("created_at"))]

    # Optional paid search providers --------------------------------------
    def exa(self, query, limit, start_date):
        key = os.environ.get("EXA_API_KEY", "").strip()
        if not key:
            return None, "not_configured", []
        body = json.dumps({"query": query, "numResults": limit, "startPublishedDate": start_date, "type": "auto"})
        cap = self.f.get("api.exa.ai", "/search", method="POST", body=body, auth=("x-api-key", key))
        hits = []
        if cap.status == "observed":
            for r in (cap.json().get("results") or [])[:limit]:
                hits.append({"url": (r or {}).get("url"), "title": ((r or {}).get("title") or "untitled")[:300],
                             "date": iso((r or {}).get("publishedDate"))})
        return cap, cap.status, hits

    def firecrawl(self, query, limit):
        key = os.environ.get("FIRECRAWL_API_KEY", "").strip()
        if not key:
            return None, "not_configured", []
        body = json.dumps({"query": query, "limit": limit, "tbs": "qdr:m"})
        cap = self.f.get("api.firecrawl.dev", "/v2/search", method="POST", body=body, auth=("Authorization", "Bearer " + key))
        hits = []
        if cap.status == "observed":
            web = ((cap.json().get("data") or {}).get("web")) or []
            for r in web[:limit]:
                hits.append({"url": (r or {}).get("url"), "title": ((r or {}).get("title") or "untitled")[:300], "date": None})
        return cap, cap.status, hits


def search_result(status, items):
    """Convert route items to the native discovery contract (url/title only)."""
    if status not in {"observed", "partial"}:
        mapped = {"budget_exhausted": "not_configured", "no_result": "no_result"}
        return SearchResult(mapped.get(status, status if status in
                            {"blocked", "unreachable", "rate_limited", "not_configured", "error"} else "error"), [])
    hits = []
    for it in items:
        if not isinstance(it, dict):
            hits.append(None)
            continue
        url = it.get("url")
        hits.append({"url": url, "title": (it.get("title") or "untitled").replace("\n", " ")[:500] or "untitled"})
    return SearchResult(status, hits)


def document_endpoint(url):
    """A discovered web reference may become a static-path document fetch, nothing more."""
    if not safe_url(url):
        return None
    parts = urlsplit(url)
    try:
        return Endpoint(parts.hostname, parts.path or "/")
    except ValueError:
        return None
