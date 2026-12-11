"""Minimal provider-neutral discovery data contract; no fetching."""
import hashlib
import re
from urllib.parse import urlsplit

PROVIDER_STATUSES = {"observed", "partial", "no_result", "blocked", "unreachable",
                     "rate_limited", "not_configured", "error", "interrupted"}
HOST = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+")


def text_ok(value, limit):
    return (isinstance(value, str) and 0 < len(value) <= limit and bool(value.strip())
            and not any(ord(ch) < 32 or ord(ch) == 127 for ch in value))


def safe_url(value):
    # Narrow initial candidate contract: public HTTPS-shaped reference, no query,
    # credentials or fragments. This is syntax validation, not DNS validation.
    if not text_ok(value, 2048) or any(ch.isspace() or ch == "\\" for ch in value):
        return False
    try:
        parts = urlsplit(value)
        return bool(parts.scheme == "https" and parts.hostname and HOST.fullmatch(parts.hostname)
                    and any(ch.isalpha() for ch in parts.hostname.rsplit(".", 1)[-1])
                    and parts.netloc == parts.hostname and not parts.query and not parts.fragment
                    and "?" not in value and "#" not in value)
    except ValueError:
        return False


def source_candidate_id(url):
    return "source-candidate:" + hashlib.sha256(url.encode("utf-8")).hexdigest()
