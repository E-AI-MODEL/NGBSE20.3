"""Conservative, offline structural observations; not proof of content validity.

No URL follows, scripts, AI calls, secret extraction or raw text in reports.
A representation can be useful despite nonconformance. Classifications remain
observations/candidates until independent contextual review.
"""
from __future__ import annotations
import re
import hashlib

LIMIT=5*1024*1024
HTML_START=re.compile(r"^\s*(?:<!doctype\s+html\b|<html\b|<head\b|<body\b)",re.I)
H1=re.compile(r"^#\s+\S",re.M)
H2=re.compile(r"^##\s+\S",re.M)
LINK=re.compile(r"^\s*[-*+]\s+\[[^\]\n]+\]\([^\n)]+\)",re.M)


def observe(body, *, mime, status, representation, archive_boundary):
    if not isinstance(body,bytes) or len(body)>LIMIT:
        raise ValueError("unapproved byte type or bound")
    if type(status) is not int or representation not in {"llms_txt","llms_full_txt","markdown","html","api"}:
        raise ValueError("invalid input classification")
    receipt={"sha256":hashlib.sha256(body).hexdigest(),"bytes":len(body),"http_status":status,
             "declared_mime":mime.split(";")[0].strip().lower(),"representation":representation,
             "archive_boundary_status":archive_boundary,"usable_confirmed":False,"loss_claimed":False}
    if status!=200:
        return receipt|{"observation":"response_not_200","structure":None}
    try:
        text=body.decode("utf-8-sig")
    except UnicodeError:
        return receipt|{"observation":"unsupported_encoding","structure":None}
    if not text.strip():
        return receipt|{"observation":"empty","structure":None}
    if representation in {"llms_txt","llms_full_txt","markdown"} and (receipt["declared_mime"] in {"text/html","application/xhtml+xml"} or HTML_START.search(text)):
        return receipt|{"observation":"html_in_text_slot","structure":None}
    if representation not in {"llms_txt","llms_full_txt","markdown"}:
        return receipt|{"observation":"representation_requires_type_specific_review","structure":None}
    if receipt["declared_mime"] not in {"text/plain","text/markdown","text/x-markdown"}:
        return receipt|{"observation":"text_mime_unconfirmed","structure":None}
    structure={"h1_count":len(H1.findall(text)),"h2_count":len(H2.findall(text)),"list_link_count":len(LINK.findall(text))}
    # llms-full is often expanded prose; a link-list is not mandatory for all
    # text representations. No automatic promotion or omission claim.
    if archive_boundary in {"archive_incomplete","suspected_incomplete","unknown_origin_completeness"}:
        obs="text_structure_observed_archive_completeness_unresolved"
    else:
        obs="text_structure_observed_needs_context_review"
    return receipt|{"observation":obs,"structure":structure}
