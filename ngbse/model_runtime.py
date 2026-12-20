"""Opt-in runtime model invocation for BALLM proposals.

This is the first Python path that can call a hosted model. It is never used by
default: the caller names a provider, a model and the environment variable that
holds the key. The key stays in the worker's stdin and is never returned,
logged or written to a journal. Model output is untrusted text that must pass
the existing BALLM intake (ngbse.ballm) before anything is recorded; it is not
evidence and grants no permission.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass

from .public_transport import api_request

PROVIDERS = {
    # provider: (host, path, key header, key prefix, extra headers)
    "anthropic": ("api.anthropic.com", "/v1/messages", "x-api-key", "", (("anthropic-version", "2023-06-01"),)),
    "openai": ("api.openai.com", "/v1/chat/completions", "Authorization", "Bearer ", ()),
}
DEFAULT_KEYS = {"anthropic": "ANTHROPIC_API_KEY", "openai": "OPENAI_API_KEY"}
MODEL_NAME = re.compile(r"[A-Za-z0-9._:/-]{1,160}")
MAX_PROMPT = 200_000


@dataclass(frozen=True)
class ModelReply:
    status: str                 # completed | not_configured | blocked | rate_limited | unreachable | error | invalid_output
    text: str | None = None
    provider: str | None = None
    model: str | None = None
    request_sha256: str | None = None
    response_sha256: str | None = None
    usage: dict | None = None


def available(provider, key_env=None):
    key_env = key_env or DEFAULT_KEYS.get(provider, "")
    return provider in PROVIDERS and bool(os.environ.get(key_env, "").strip())


def _body(provider, model, system, prompt, max_tokens):
    if provider == "anthropic":
        return {"model": model, "max_tokens": max_tokens, "system": system,
                "messages": [{"role": "user", "content": prompt}]}
    return {"model": model, "max_tokens": max_tokens,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]}


def _text(provider, doc):
    if provider == "anthropic":
        parts = [b.get("text") for b in doc.get("content", []) if isinstance(b, dict) and b.get("type") == "text"]
        usage = doc.get("usage") if isinstance(doc.get("usage"), dict) else None
    else:
        choices = doc.get("choices") or []
        parts = [choices[0].get("message", {}).get("content")] if choices else []
        usage = doc.get("usage") if isinstance(doc.get("usage"), dict) else None
    text = "".join(p for p in parts if isinstance(p, str))
    usage = {k: v for k, v in (usage or {}).items() if isinstance(v, int)}
    return text, usage


def complete(prompt, *, provider, model, system, key_env=None, max_tokens=2000, transport=api_request):
    """One bounded request. No retries, no provider fallback, no tool use."""
    if provider not in PROVIDERS or not isinstance(model, str) or not MODEL_NAME.fullmatch(model):
        return ModelReply("blocked", provider=provider, model=model)
    if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > MAX_PROMPT:
        return ModelReply("blocked", provider=provider, model=model)
    key = os.environ.get(key_env or DEFAULT_KEYS[provider], "").strip()
    if not key:
        return ModelReply("not_configured", provider=provider, model=model)
    host, path, header, prefix, extra = PROVIDERS[provider]
    body = json.dumps(_body(provider, model, system, prompt, int(max_tokens)), ensure_ascii=False)
    request_sha = hashlib.sha256(body.encode("utf-8")).hexdigest()
    reply = transport("POST", host, path, auth=(header, prefix + key), body=body,
                      accept={"application/json"}, extra_headers=extra)
    if reply.status != "observed":
        return ModelReply(reply.status if reply.status in {"blocked", "rate_limited", "unreachable"} else "error",
                          provider=provider, model=model, request_sha256=request_sha)
    try:
        doc = json.loads(reply.body.decode("utf-8"))
        text, usage = _text(provider, doc)
    except (ValueError, UnicodeError, AttributeError, TypeError):
        return ModelReply("invalid_output", provider=provider, model=model, request_sha256=request_sha)
    return ModelReply("completed" if text.strip() else "invalid_output", text or None, provider, model,
                      request_sha, hashlib.sha256(reply.body).hexdigest(), usage)


def json_block(text):
    """Extract the first JSON object from model text; malformed output is an error, not empty."""
    if not isinstance(text, str):
        raise ValueError("No text")
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("No JSON object")
    return json.loads(text[start:end + 1])
