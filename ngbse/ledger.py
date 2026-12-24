"""Local, append-only research journal. Recorded information is not verified truth."""
from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from .discovery_contract import safe_url, source_candidate_id, PROVIDER_STATUSES, text_ok
from .open_contract import endpoint_for, admitted_id, sightings, linked_sightings
from . import structured, productive, handoff
from .public_transport import OPEN_DOCUMENT_TYPES
from .model_contract import build_request, digest as request_digest, FINISH as MODEL_FINISH, usage_valid, validate_output
from .document_contract import (FORMATS, EXTRACTORS, RELATIONS, DOC_FAILURES, MAX_RAW_BYTES,
                                valid_text, valid_digest, passage_id, ranked_ranges, sha)

GENESIS = "0" * 64
SCHEMA = 1
MAX_EVENT_BYTES = 262_144
ATTEMPT_STATUSES = {"observed", "partial", "no_result", "error", "rejected_scope",
                    "blocked", "unreachable", "rate_limited", "not_configured"}
SOURCE_KINDS = {"external", "user", "fixture", "generated", "unverified"}


class IntegrityError(RuntimeError):
    """The stored history or a supplied checkpoint cannot be verified."""


class ConflictError(ValueError):
    """A request ID was reused or the expected journal head changed."""


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False)


def utc_time(value):
    if not isinstance(value, str):
        raise ValueError("Timestamp must be a string")
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError("Timestamp requires a timezone")
    return dt.astimezone(timezone.utc).isoformat()


def hash_event(event):
    return hashlib.sha256(("NGBSE-ledger-v1:" + canonical(event)).encode()).hexdigest()


def fields(payload, keys):
    if not isinstance(payload, dict) or set(payload) != set(keys.split()):
        raise ValueError("Unexpected event fields")


def nonempty(*values):
    if any(not isinstance(value, str) or not value.strip() for value in values):
        raise ValueError("Nonempty text required")


def refs(values, registry, *, required=False):
    if (not isinstance(values, list) or (required and not values)
            or any(not isinstance(value, str) or value not in registry for value in values)
            or len(set(values)) != len(values)):
        raise ValueError("Invalid or duplicate references")


def fresh_state():
    return {"run": None, "sources": {}, "attempts": {}, "observations": {},
            "claims": {}, "links": [], "gaps": {}, "seeds": {}, "expectations": {},
            "seed_candidates": {}, "seed_plans": {}, "ballm_intakes": {},
            "research_loops": {}, "expectation_checks": {},
            "discovery_scope": None, "discovery_searches": {}, "source_candidates": {},
            "source_reviews": {}, "discovery_links": {}, "documents": {}, "passages": {},
            "passage_searches": {}, "document_assessments": {}, "document_reviews": {},
            "orchestration": None, "orchestration_rounds": {},
            "model_scope": None, "model_jobs": {}, "stop": None}


def expectation_records(state, expectation):
    """Eligible recorded observations only; no source authenticity or truth claim."""
    matches, seen = {}, set()
    for oid, obs in state["observations"].items():
        source = state["sources"][obs["source_id"]]
        attempt = state["attempts"][obs["attempt_id"]]
        if (attempt["status"] not in {"observed", "partial"}
                or source["kind"] == "generated"
                or (source["kind"] == "fixture" and state["run"]["mode"] != "fixture")
                or obs["source_id"] not in expectation["source_ids"]
                or (obs["record"], obs["field"]) != (expectation["record"], expectation["field"])
                or obs["fingerprint"] in seen):
            continue
        seen.add(obs["fingerprint"])
        matches[oid] = obs
    versions = {utc_time(obs["version_at"]) for obs in matches.values()}
    return matches, versions


def seed_expectation(state, seed):
    gap = state["gaps"].get(seed["gap_id"], {})
    found = [ref for ref in seed["basis"] if ref in state["expectations"]
             and ref in gap.get("basis", [])
             and gap.get("type") == "expected_" + state["expectations"][ref]["type"]
             and state["expectations"][ref]["record"] == seed["record"]
             and state["expectations"][ref]["field"] == seed["field"]
             and seed["source_id"] in state["expectations"][ref]["source_ids"]]
    if len(found) != 1:
        raise ValueError("Expected one matching field expectation")
    return found[0]


def apply(state, eid, kind, p):
    """Replay the same typed event rules used at write time."""
    nonempty(eid, kind)
    if len(eid) > 256:
        raise ValueError("Event ID too long")
    if kind == "run_started":
        fields(p, "question scope max_calls mode")
        nonempty(p["question"], p["scope"])
        if (state["run"] is not None or type(p["max_calls"]) is not int
                or p["max_calls"] < 1 or p["mode"] not in {"fixture", "unverified", "live"}):
            raise ValueError("Invalid run")
        state["run"] = {"id": eid, **p}
        return
    if state["run"] is None or state["stop"] is not None:
        raise ValueError("No active run")
    orchestration = state["orchestration"]
    if orchestration is not None and kind in {"discovery_search_started", "document_attempt_started",
                                               "attempt_started", "planned_attempt_started", "research_loop_started"}:
        # A combined ceiling, not a second independent allowance per adapter.
        rounds = state["orchestration_rounds"]
        active = [r for r in rounds.values() if r["status"] == "running"]
        if (orchestration["status"] != "running" or len(active) != 1
                or len(state["attempts"]) + len(state["discovery_searches"]) >= orchestration["max_actions"]):
            raise ValueError("Orchestration inactive or shared action budget exhausted")
        if "checkpoint" in active[0]:
            raise ValueError("Complete the BALLM checkpoint before another external action")
        if kind == "discovery_search_started":
            seed = state["seed_candidates"].get(active[0]["candidate_id"])
            if (p["provider"] not in productive.providers_for(state, seed) or p["query"] != active[0]["query"]
                    or p["mode"] != "executed" or p["basis"] != active[0]["basis"]):
                raise ValueError("Discovery outside current orchestration round")
        elif kind == "document_attempt_started":
            admitted = orchestration.get("admitted_sources", {}).get(p["source_id"])
            if ((p["source_id"] not in orchestration["source_ids"] and admitted is None)
                    or p["basis"] != active[0]["basis"]
                    or (admitted is not None and
                        (p["mode"] != "public" or p["format"] != "auto"
                         or admitted["round_id"] != active[0]["id"]))
                    or (admitted is None and p["format"] == "auto")):
                raise ValueError("Document source or basis outside orchestration scope")
            if admitted is not None:
                cid = admitted["candidate_id"]
                link = state["discovery_links"][cid]
                reviews = state["source_reviews"].get(cid, [])
                if not reviews or reviews[-1]["id"] != link["review_id"] or reviews[-1]["status"] != "shortlisted":
                    raise ValueError("Discovered source review is no longer current")
        elif kind == "research_loop_started":
            refs(p["allowed_sources"], state["sources"])
            if ("field_source_ids" not in orchestration
                    or not set(p["allowed_sources"]) <= set(orchestration["field_source_ids"])
                    or type(p["call_limit"]) is not int
                    or not 0 <= p["call_limit"] <= orchestration["max_actions"] - len(state["attempts"]) - len(state["discovery_searches"])
                    or any(x["status"] == "pending" for x in state["discovery_searches"].values())):
                raise ValueError("Field loop outside orchestration scope or shared budget")
        elif kind == "planned_attempt_started":
            loop = state["research_loops"].get(p["loop_id"], {})
            seed = state["seed_candidates"].get(p["candidate_id"], {})
            if ("field_source_ids" not in orchestration
                    or loop.get("round_id") != active[0]["id"]
                    or seed.get("source_id") not in orchestration["field_source_ids"]
                    or seed_expectation(state, seed) not in orchestration["field_expectation_ids"]):
                raise ValueError("Field attempt outside authorized round or expectation")
        else:
            raise ValueError("Use scoped document/discovery/field paths for this orchestration")
        if kind in {"discovery_search_started", "document_attempt_started"} and any(
                loop["status"] == "running" for loop in state["research_loops"].values()):
            raise ValueError("Finish the field loop before other retrieval")
    if kind == "orchestration_started":
        extended = "field_source_ids" in p or "field_expectation_ids" in p
        fields(p, "providers source_ids max_actions max_rounds" +
               (" field_source_ids field_expectation_ids" if extended else "") +
               (" open_discovery" if "open_discovery" in p else "") +
               (" structured_research" if "structured_research" in p else "") +
               (" productive_research" if "productive_research" in p else "") +
               (" model_handoff" if "model_handoff" in p else ""))
        if "model_handoff" in p:
            if p.get("productive_research") is not True:
                raise ValueError("BALLM checkpoint requires productive public research")
            handoff.validate(p["model_handoff"], p["providers"])
        if "productive_research" in p and (p["productive_research"] is not True
                or p.get("structured_research") is not True or p["source_ids"] or extended
                or type(p["max_rounds"]) is not int or p["max_rounds"] < 2):
            raise ValueError("Productive research requires explicit public-only structured scope and multiple rounds")
        if "structured_research" in p and (p["structured_research"] is not True or p.get("open_discovery") is not True):
            raise ValueError("Structured research requires explicit open discovery")
        if "open_discovery" in p and (p["open_discovery"] is not True or not p["providers"]):
            raise ValueError("Open discovery must be explicitly enabled with providers")
        refs(p["source_ids"], state["sources"])
        if extended:
            refs(p["field_source_ids"], state["sources"], required=True)
            refs(p["field_expectation_ids"], state["expectations"], required=True)
            if (set(p["source_ids"]) & set(p["field_source_ids"])
                    or set(p["field_expectation_ids"]) != set(state["expectations"])
                    or any(not set(e["source_ids"]) <= set(p["field_source_ids"])
                           for e in state["expectations"].values())):
                raise ValueError("Field and document scopes must be explicit and separate")
        if (orchestration is not None or state["attempts"] or state["discovery_searches"]
                or not isinstance(p["providers"], list) or any(not text_ok(x, 100) for x in p["providers"])
                or len(set(p["providers"])) != len(p["providers"])
                or type(p["max_actions"]) is not int or not 1 <= p["max_actions"] <= 50
                or type(p["max_rounds"]) is not int or not 1 <= p["max_rounds"] <= 10
                or p["max_actions"] != state["run"]["max_calls"]):
            raise ValueError("Invalid orchestration scope or budget")
        state["orchestration"] = {**p, "id": eid, "status": "running", "reason": None}
        if p.get("open_discovery"):
            state["orchestration"]["admitted_sources"] = {}
    elif kind == "orchestration_source_admitted":
        linked = "link_id" in p
        fields(p, "candidate_id source_id round_id " + ("link_id" if linked else "search_id"))
        cid, sid = p["candidate_id"], p["source_id"]
        round_ = state["orchestration_rounds"].get(p["round_id"])
        source = state["sources"].get(sid)
        candidate = state["source_candidates"].get(cid)
        link = state["discovery_links"].get(cid)
        reviews = state["source_reviews"].get(cid, [])
        if (orchestration is None or orchestration["status"] != "running"
                or orchestration.get("open_discovery") is not True
                or round_ is None or round_["status"] != "running"
                or source is None or candidate is None or link is None
                or sid != admitted_id(cid) or eid != "admission:" + cid
                or link["source_id"] != sid or not reviews
                or reviews[-1]["id"] != link["review_id"] or reviews[-1]["status"] != "shortlisted"
                or ((cid, p["link_id"]) not in linked_sightings(state, p["round_id"]) if linked
                    else (cid, p["search_id"]) not in sightings(state, p["round_id"]))
                or sid in orchestration["source_ids"] or sid in orchestration.get("field_source_ids", [])
                or sid in orchestration["admitted_sources"]
                or len(state["attempts"]) + len(state["discovery_searches"]) >= orchestration["max_actions"]
                or any(a["status"] == "pending" for a in state["attempts"].values())
                or any(a["status"] == "pending" for a in state["discovery_searches"].values())):
            raise ValueError("No active authorized discovery for source admission")
        endpoint = endpoint_for(candidate["url"])
        if (endpoint is None or source != {"publisher": endpoint.host, "reference": endpoint.reference,
                                           "origin": None, "kind": "unverified"}):
            raise ValueError("Discovered source does not match public reference")
        orchestration["admitted_sources"][sid] = {**p, "event_id": eid}
    elif kind == "orchestration_round_started":
        fields(p, "query basis candidate_id approval")
        rounds = state["orchestration_rounds"]
        if (orchestration is None or orchestration["status"] != "running"
                or len(rounds) >= orchestration["max_rounds"] or any(r["status"] == "running" for r in rounds.values())
                or not text_ok(p["query"], 2000)
                or any(r["query"] == p["query"] for r in rounds.values())
                or len(state["attempts"]) + len(state["discovery_searches"]) >= orchestration["max_actions"]):
            raise ValueError("Round outside orchestration scope")
        if not rounds:
            if (p["candidate_id"] is not None or p["approval"] != "initial_question"
                    or p["query"] != state["run"]["question"] or p["basis"] != [state["run"]["id"]]):
                raise ValueError("First round must use the original question")
        else:
            previous = list(rounds.values())[-1]
            if "checkpoint" in previous:
                expected = handoff.next_choice(state, previous)
                if expected != (p["candidate_id"], p["query"], p["approval"]):
                    raise ValueError("Round must match the recorded checkpoint decision")
            seed = state["seed_candidates"].get(p["candidate_id"])
            if seed is not None and seed["task"] == "gap_discovery":
                if (p["approval"] != "public_gap_policy" or p["query"] != seed["query"]
                        or p["basis"] != [p["candidate_id"]]
                        or not productive.eligible(state, p["candidate_id"])
                        or orchestration["max_actions"] - len(state["attempts"]) - len(state["discovery_searches"]) < 2):
                    raise ValueError("Follow-up outside current productive public policy")
            elif (seed is None or seed["origin"] != "ballm" or p["approval"] != "caller_approved"
                    or p["query"] != seed["question"] or p["basis"] != [p["candidate_id"]]):
                raise ValueError("Follow-up requires a recorded candidate and caller approval")
        rounds[eid] = {**p, "id": eid, "status": "running", "start_actions": len(state["attempts"]) + len(state["discovery_searches"])}
    elif kind == "orchestration_model_checkpoint":
        fields(p, "round_id job_id rule_candidates")
        rid = p["round_id"]
        if (not handoff.can_checkpoint(state, rid)
                or not isinstance(p["job_id"], str)
                or not p["job_id"].startswith("model:")
                or p["job_id"] in state["model_jobs"]
                or p["rule_candidates"] != [cid for cid, _, _ in productive.candidate_entries(state)]
                or any(cid not in state["seed_candidates"] for cid in p["rule_candidates"])):
            raise ValueError("Invalid BALLM checkpoint")
        state["orchestration_rounds"][rid]["checkpoint"] = dict(p)
    elif kind == "orchestration_round_finished":
        round_ = state["orchestration_rounds"].get(p["round_id"])
        checkpoint = round_.get("checkpoint") if round_ else None
        fields(p, "round_id action_count candidate_ids" +
               (" selected_model_candidate" if checkpoint is not None else ""))
        refs(p["candidate_ids"], state["seed_candidates"])
        if checkpoint is not None:
            job = state["model_jobs"].get(checkpoint["job_id"])
            if (job is None or job["status"] == "pending"
                    or p["candidate_ids"] != checkpoint["rule_candidates"] + job["accepted_ids"]
                    or not handoff.selected_valid(state, checkpoint, p["selected_model_candidate"])):
                raise ValueError("Checkpoint requires a completed receipt or cancellation and explicit selection")
            round_["selected_model_candidate"] = p["selected_model_candidate"]
        if (round_ is None or round_["status"] != "running"
                or type(p["action_count"]) is not int
                or p["action_count"] != len(state["attempts"]) + len(state["discovery_searches"]) - round_["start_actions"]
                or any(a["status"] == "pending" for a in state["attempts"].values())
                or any(a["status"] == "pending" for a in state["discovery_searches"].values())
                or any(loop["status"] == "running" for loop in state["research_loops"].values())):
            raise ValueError("Invalid orchestration round completion")
        round_.update(status="finished", action_count=p["action_count"], candidate_ids=p["candidate_ids"])
    elif kind == "orchestration_finished":
        fields(p, "reason")
        if (orchestration is None or orchestration["status"] != "running"
                or any(r["status"] == "running" for r in state["orchestration_rounds"].values())
                or p["reason"] not in {"action_budget", "round_budget", "no_approved_followup", "no_actions",
                                       "no_productive_task", "followup_budget"}
                or (p["reason"] in {"no_productive_task", "followup_budget"} and not orchestration.get("productive_research"))
                or (p["reason"] == "followup_budget" and orchestration["max_actions"] - len(state["attempts"]) - len(state["discovery_searches"]) >= 2)
                or (p["reason"] == "action_budget" and len(state["attempts"]) + len(state["discovery_searches"]) < orchestration["max_actions"])
                or (p["reason"] == "round_budget" and len(state["orchestration_rounds"]) < orchestration["max_rounds"])):
            raise ValueError("Invalid orchestration stop")
        orchestration.update(status="finished", reason=p["reason"])
    elif kind == "model_exchange_configured":
        fields(p, "max_jobs")
        if (state["model_scope"] is not None or type(p["max_jobs"]) is not int
                or not 1 <= p["max_jobs"] <= 50
                or (orchestration is not None and "model_handoff" in orchestration
                    and p["max_jobs"] != orchestration["model_handoff"]["max_jobs"])):
            raise ValueError("Invalid model budget")
        state["model_scope"] = dict(p)
    elif kind == "model_job_started":
        fields(p, "request request_sha256")
        request = p["request"]
        scope = state["model_scope"]
        if (scope is None or len(state["model_jobs"]) >= scope["max_jobs"]
                or any(j["status"] == "pending" for j in state["model_jobs"].values())
                or not isinstance(request, dict)):
            raise ValueError("Model budget or pending job")
        if orchestration is not None and "model_handoff" in orchestration:
            rows = [r for r in state["orchestration_rounds"].values() if r["status"] == "running"]
            if len(rows) != 1 or rows[0].get("checkpoint", {}).get("job_id") != eid:
                raise ValueError("Model job requires the current checkpoint")
            expected = handoff.request(state, eid, rows[0]["id"])
        else:
            expected = build_request(state, eid, **{key: request[key] for key in
                ("task", "runtime", "model", "passage_ids", "gap_ids", "claim_id", "max_output_tokens")})
        if request != expected or p["request_sha256"] != request_digest(expected):
            raise ValueError("Model request does not match recorded context")
        state["model_jobs"][eid] = {**p, "status": "pending", "accepted_ids": [], "usage": None}
    elif kind == "model_job_finished":
        fields(p, "job_id status output_sha256 accepted_ids usage")
        job = state["model_jobs"].get(p["job_id"])
        if (job is None or job["status"] != "pending" or p["status"] not in MODEL_FINISH
                or not usage_valid(p["usage"])
                or (p["output_sha256"] is not None and not valid_digest(p["output_sha256"]))
                or (p["status"] == "completed" and not valid_digest(p["output_sha256"]))
                or (p["status"] != "completed" and p["accepted_ids"])):
            raise ValueError("Invalid model job completion")
        request = job["request"]
        producer = "model-job:" + p["job_id"]
        registry = state["seed_candidates"] if request["task"] == "ballm" else state["document_assessments"]
        refs(p["accepted_ids"], registry)
        if p["status"] == "completed":
            items = []
            for cid in p["accepted_ids"]:
                item = registry[cid]
                if item["producer"] != producer:
                    raise ValueError("Model output producer mismatch")
                if request["task"] == "ballm":
                    if item["origin"] != "ballm":
                        raise ValueError("Invalid model proposal")
                    items.append({key: item[key] for key in
                        ("gap_id", "basis", "question", "expected", "counter_observation", "rationale", "source_id")})
                else:
                    if item["claim_id"] != request["claim_id"]:
                        raise ValueError("Model claim mismatch")
                    items.append({key: item[key] for key in ("passage_ids", "relation", "rationale", "limitations")})
            validate_output(request, {"proposals" if request["task"] == "ballm" else "assessments": items})
        job.update(status=p["status"], output_sha256=p["output_sha256"],
                   accepted_ids=p["accepted_ids"], usage=p["usage"])
    elif kind == "discovery_configured":
        fields(p, "providers max_searches")
        if (state["discovery_scope"] is not None or not isinstance(p["providers"], list)
                or not p["providers"] or any(not text_ok(x, 100) for x in p["providers"])
                or len(set(p["providers"])) != len(p["providers"])
                or type(p["max_searches"]) is not int or not 1 <= p["max_searches"] <= 50):
            raise ValueError("Invalid discovery scope")
        state["discovery_scope"] = dict(p)
    elif kind == "discovery_search_started":
        fields(p, "provider query basis limit mode")
        scope = state["discovery_scope"]
        registry = {state["run"]["id"]: state["run"], **state["gaps"], **state["expectations"],
                    **state["claims"], **state["observations"], **state["seed_candidates"],
                    **state["passages"], **state["documents"], **state["document_assessments"]}
        refs(p["basis"], registry, required=True)
        if (scope is None or p["provider"] not in scope["providers"] or not text_ok(p["query"], 2000)
                or p["mode"] not in {"executed", "imported"}
                or type(p["limit"]) is not int or not 1 <= p["limit"] <= 25
                or len(state["discovery_searches"]) >= scope["max_searches"]
                or any(x["status"] == "pending" for x in state["discovery_searches"].values())
                or any(x["provider"] == p["provider"] and x["query"] == p["query"]
                       for x in state["discovery_searches"].values())):
            raise ValueError("Discovery scope, budget or duplicate request")
        state["discovery_searches"][eid] = {**p, "status": "pending", "hits": []}
    elif kind == "discovery_search_finished":
        fields(p, "search_id status received hits rejected")
        search = state["discovery_searches"].get(p["search_id"])
        if (search is None or search["status"] != "pending" or p["status"] not in PROVIDER_STATUSES
                or type(p["received"]) is not int or not 0 <= p["received"] <= search["limit"]
                or not isinstance(p["hits"], list) or not isinstance(p["rejected"], list)):
            raise ValueError("Invalid discovery completion")
        positions, urls = set(), set()
        for hit in p["hits"]:
            fields(hit, "index url title")
            if (type(hit["index"]) is not int or not 0 <= hit["index"] < p["received"]
                    or hit["index"] in positions or not safe_url(hit["url"])
                    or hit["url"] in urls or not text_ok(hit["title"], 500)):
                raise ValueError("Invalid discovery hit")
            positions.add(hit["index"])
            urls.add(hit["url"])
        for rejection in p["rejected"]:
            fields(rejection, "index reason")
            if (type(rejection["index"]) is not int or not 0 <= rejection["index"] < p["received"]
                    or rejection["index"] in positions
                    or rejection["reason"] not in {"invalid_shape", "invalid_url", "invalid_title", "duplicate"}):
                raise ValueError("Invalid discovery rejection")
            positions.add(rejection["index"])
        if len(positions) != p["received"]:
            raise ValueError("Incomplete discovery accounting")
        if p["status"] == "observed" and (not p["hits"] or p["rejected"]):
            raise ValueError("Observed discovery must contain clean hits")
        if p["status"] not in {"observed", "partial"} and p["received"] != 0:
            raise ValueError("Failed or empty search cannot contain hits")
        for hit in p["hits"]:
            cid = source_candidate_id(hit["url"])
            candidate = state["source_candidates"].setdefault(cid, {"url": hit["url"], "sightings": []})
            candidate["sightings"].append({"search_id": p["search_id"], "provider": search["provider"],
                                           "index": hit["index"], "title": hit["title"]})
        search.update({k: p[k] for k in ("status", "received", "hits", "rejected")})
    elif kind == "source_candidate_reviewed":
        fields(p, "candidate_id status reason")
        if (p["candidate_id"] not in state["source_candidates"]
                or p["status"] not in {"shortlisted", "deferred", "rejected"}
                or not text_ok(p["reason"], 2000)):
            raise ValueError("Invalid source review")
        state["source_reviews"].setdefault(p["candidate_id"], []).append({"id": eid, **p})
    elif kind == "discovery_source_linked":
        fields(p, "candidate_id source_id review_id")
        candidate = state["source_candidates"].get(p["candidate_id"])
        source = state["sources"].get(p["source_id"])
        reviews = state["source_reviews"].get(p["candidate_id"], [])
        if (candidate is None or source is None or not reviews or reviews[-1]["id"] != p["review_id"]
                or reviews[-1]["status"] != "shortlisted" or source["reference"] != candidate["url"]
                or source["kind"] != "unverified" or p["candidate_id"] in state["discovery_links"]):
            raise ValueError("Source registration requires a currently shortlisted candidate")
        state["discovery_links"][p["candidate_id"]] = dict(p)
    elif kind == "source_registered":
        fields(p, "publisher reference origin kind")
        nonempty(p["publisher"], p["reference"])
        if p["origin"] is not None:
            nonempty(p["origin"])
        if p["kind"] not in SOURCE_KINDS:
            raise ValueError("Unknown source kind")
        for source in state["sources"].values():
            if source["reference"] == p["reference"]:
                raise ValueError("Reuse registered source reference")
        state["sources"][eid] = dict(p)
    elif kind == "expectation_registered":
        if orchestration is not None and "field_source_ids" in orchestration:
            raise ValueError("Orchestrated field expectations are fixed at start")
        fields(p, "type source_ids record field min_versions purpose")
        nonempty(p["record"], p["field"], p["purpose"])
        refs(p["source_ids"], state["sources"], required=True)
        if p["type"] not in {"coverage", "evidence", "method", "observability", "temporal"}:
            raise ValueError("Invalid expectation type")
        if type(p["min_versions"]) is not int or p["min_versions"] < 1:
            raise ValueError("Positive version count required")
        if p["min_versions"] > 1:
            origins = {state["sources"][sid]["origin"] for sid in p["source_ids"]}
            if None in origins or len(origins) != 1:
                raise ValueError("Version expectations require one declared source origin")
        state["expectations"][eid] = dict(p)
    elif kind in {"gap_opened", "gap_detected"}:
        fields(p, "type question expected basis" if kind == "gap_opened" else
               "type question expected basis topic_key candidate_sources rationale")
        nonempty(p["type"], p["question"], p["expected"])
        registry = {**state["sources"], **state["attempts"], **state["observations"],
                    **state["claims"], **state["expectations"], **state["documents"],
                    **state["passages"], **state["document_assessments"]}
        refs(p["basis"], registry, required=True)
        if kind == "gap_detected":
            nonempty(p["topic_key"], p["rationale"])
            refs(p["candidate_sources"], state["sources"])
        state["gaps"][eid] = {**p, "status": "open", "assessments": []}
    elif kind == "seed_proposed":
        fields(p, "gap_id question source_id")
        nonempty(p["question"])
        if p["gap_id"] not in state["gaps"] or p["source_id"] not in state["sources"]:
            raise ValueError("Seed must reference a registered gap and source")
        state["seeds"][eid] = dict(p)
    elif kind == "seed_candidate_recorded":
        fields(p, "origin producer gap_id basis question expected counter_observation rationale source_id task query record field")
        nonempty(p["producer"], p["question"], p["expected"], p["counter_observation"], p["rationale"])
        registry = {**state["sources"], **state["attempts"], **state["observations"],
                    **state["claims"], **state["expectations"], **state["gaps"], **state["documents"],
                    **state["passages"], **state["document_assessments"]}
        refs(p["basis"], registry, required=True)
        if p["gap_id"] is not None and p["gap_id"] not in state["gaps"]:
            raise ValueError("Unknown gap")
        if p["source_id"] is not None and p["source_id"] not in state["sources"]:
            raise ValueError("Unknown seed source")
        if p["origin"] not in {"rule", "ballm"} or p["task"] not in {"field_lookup", "review_question", "gap_discovery"}:
            raise ValueError("Invalid candidate origin/task")
        if p["origin"] == "ballm" and p["task"] != "review_question":
            raise ValueError("BALLM proposals require review")
        if p["origin"] == "rule":
            gap = state["gaps"].get(p["gap_id"])
            if (gap is None or "topic_key" not in gap or p["gap_id"] not in p["basis"]
                    or (p["source_id"] is not None and p["source_id"] not in gap["candidate_sources"])):
                raise ValueError("Rule seed must trace to a detected gap and suggested source")
        if p["task"] == "gap_discovery":
            if productive.derive(state, p["gap_id"]) != p:
                raise ValueError("Productive task must be derived from a current public gap")
        elif p["task"] == "field_lookup":
            nonempty(p["record"], p["field"], p["query"])
            if p["origin"] != "rule" or p["source_id"] is None:
                raise ValueError("Field lookup requires a rule and registered source")
            matching = [state["expectations"][ref] for ref in p["basis"]
                        if ref in state["expectations"]
                        and ref in gap["basis"]
                        and gap["type"] == "expected_" + state["expectations"][ref]["type"]
                        and state["expectations"][ref]["record"] == p["record"]
                        and state["expectations"][ref]["field"] == p["field"]
                        and p["source_id"] in state["expectations"][ref]["source_ids"]]
            if len(matching) != 1 or p["query"] != canonical([p["record"], p["field"]]):
                raise ValueError("Field lookup must match an explicit expectation")
        elif any(p[key] is not None for key in ("query", "record", "field")):
            raise ValueError("Review question cannot carry an executable field query")
        if eid != "candidate:" + hashlib.sha256(canonical(p).encode()).hexdigest():
            raise ValueError("Candidate identity mismatch")
        state["seed_candidates"][eid] = dict(p)
    elif kind == "ballm_intake_recorded":
        fields(p, "producer received accepted_ids rejected")
        nonempty(p["producer"])
        refs(p["accepted_ids"], state["seed_candidates"])
        if any(state["seed_candidates"][sid]["origin"] != "ballm"
               or state["seed_candidates"][sid]["producer"] != p["producer"] for sid in p["accepted_ids"]):
            raise ValueError("Intake must reference its producer's BALLM candidates")
        if type(p["received"]) is not int or p["received"] < 0 or not isinstance(p["rejected"], list):
            raise ValueError("Invalid intake count")
        indices = set()
        for rejected in p["rejected"]:
            fields(rejected, "index reason")
            if (type(rejected["index"]) is not int or not 0 <= rejected["index"] < p["received"]
                    or rejected["index"] in indices or rejected["reason"] not in
                    {"invalid_shape", "invalid_text", "invalid_basis", "unknown_gap", "unknown_source", "duplicate"}):
                raise ValueError("Invalid intake rejection")
            indices.add(rejected["index"])
        if len(p["accepted_ids"]) + len(indices) != p["received"]:
            raise ValueError("Every intake item must be accounted for")
        state["ballm_intakes"][eid] = dict(p)
    elif kind == "seed_plan_recorded":
        fields(p, "allowed_sources preferred_gaps call_limit decisions" + (" deferred_candidates" if "deferred_candidates" in p else ""))
        deferred = p.get("deferred_candidates", [])
        refs(deferred, state["seed_candidates"])
        if any(state["seed_candidates"][cid]["origin"] != "rule" or state["seed_candidates"][cid]["task"] != "field_lookup" for cid in deferred):
            raise ValueError("Invalid advisory carry deferral")
        refs(p["allowed_sources"], state["sources"])
        refs(p["preferred_gaps"], state["gaps"])
        if type(p["call_limit"]) is not int or not 0 <= p["call_limit"] <= state["run"]["max_calls"] - len(state["attempts"]):
            raise ValueError("Invalid planning budget")
        if not isinstance(p["decisions"], list):
            raise ValueError("Invalid decisions")
        seen, topics = set(), set()
        selected = 0
        for row in p["decisions"]:
            fields(row, "candidate_id status")
            sid = row["candidate_id"]
            if sid not in state["seed_candidates"] or sid in seen:
                raise ValueError("Unknown or duplicate candidate decision")
            seen.add(sid)
            seed = state["seed_candidates"][sid]
            status = row["status"]
            if status not in {"selected", "budget_deferred", "same_topic_deferred",
                              "source_not_allowed", "needs_review", "no_source",
                              "already_attempted", "historical", "gap_inactive", "source_kind_ineligible",
                              "pending_source", "carry_review_deferred"}:
                raise ValueError("Invalid decision status")
            if (sid in deferred) != (status == "carry_review_deferred"):
                raise ValueError("Carry deferral and candidate decision disagree")
            if status == "selected":
                gap = state["gaps"].get(seed["gap_id"], {})
                topic = gap.get("topic_key")
                source = state["sources"].get(seed["source_id"], {})
                if (seed["origin"] != "rule" or seed["task"] != "field_lookup"
                        or seed["source_id"] not in p["allowed_sources"]
                        or gap.get("status") not in {"open", "unresolved"}
                        or not topic or topic in topics
                        or source.get("kind") == "generated"
                        or (source.get("kind") == "fixture" and state["run"]["mode"] != "fixture")
                        or any(a["source_id"] == seed["source_id"] and
                               (a["query"] == seed["query"] or a["status"] == "pending")
                               for a in state["attempts"].values())):
                    raise ValueError("Ineligible selected candidate")
                topics.add(topic)
                selected += 1
        if seen != set(state["seed_candidates"]) or selected > p["call_limit"]:
            raise ValueError("Incomplete plan or exceeded budget")
        state["seed_plans"][eid] = dict(p)
    elif kind == "research_loop_started":
        fields(p, "allowed_sources call_limit" + (" carry_receipt" if "carry_receipt" in p else ""))
        refs(p["allowed_sources"], state["sources"])
        if "carry_receipt" in p:
            cr = p["carry_receipt"]
            fields(cr, "schema origin_head envelope_sha256 engine_revision_asserted retry_question_ids current_head deferred_candidates preferred_gaps" + (" recheck_before" if "recheck_before" in cr else ""))
            if "recheck_before" in cr and utc_time(cr["recheck_before"]) != cr["recheck_before"]:
                raise ValueError("Invalid carry recheck time")
            if cr["schema"] != "ngbse-weightless-carry/v1" or not valid_digest(cr["envelope_sha256"]) or not isinstance(cr["engine_revision_asserted"], str) or not re.fullmatch(r"[0-9a-f]{40}", cr["engine_revision_asserted"]):
                raise ValueError("Invalid carry receipt")
            for head in (cr["origin_head"], cr["current_head"]):
                fields(head, "count digest")
                if type(head["count"]) is not int or head["count"] < 0 or not valid_digest(head["digest"]):
                    raise ValueError("Invalid carry checkpoint")
            retry = cr["retry_question_ids"]
            if not isinstance(retry, list) or any(not valid_digest(q) for q in retry) or len(set(retry)) != len(retry):
                raise ValueError("Invalid carry retry IDs")
            refs(cr["deferred_candidates"], state["seed_candidates"])
            refs(cr["preferred_gaps"], state["gaps"])
        if (type(p["call_limit"]) is not int
                or not 0 <= p["call_limit"] <= state["run"]["max_calls"] - len(state["attempts"])
                or any(loop["status"] == "running" for loop in state["research_loops"].values())
                or any(a["status"] == "pending" for a in state["attempts"].values())):
            raise ValueError("Invalid budget or unfinished research")
        state["research_loops"][eid] = {**p, "status": "running", "attempt_ids": [], "reason": None}
        if orchestration is not None:
            state["research_loops"][eid]["round_id"] = active[0]["id"]
    elif kind == "planned_attempt_started":
        fields(p, "loop_id plan_id candidate_id")
        loop = state["research_loops"].get(p["loop_id"])
        plan = state["seed_plans"].get(p["plan_id"])
        seed = state["seed_candidates"].get(p["candidate_id"])
        if loop is None or loop["status"] != "running" or plan is None or seed is None:
            raise ValueError("Unknown or inactive execution context")
        if not any(row["candidate_id"] == p["candidate_id"] and row["status"] == "selected"
                   for row in plan["decisions"]):
            raise ValueError("Candidate not selected")
        sid = seed["source_id"]
        gap = state["gaps"].get(seed["gap_id"], {})
        source = state["sources"].get(sid, {})
        if (seed["origin"] != "rule" or seed["task"] != "field_lookup"
                or sid not in loop["allowed_sources"] or sid not in plan["allowed_sources"]
                or gap.get("status") not in {"open", "unresolved"}
                or source.get("kind") == "generated"
                or (source.get("kind") == "fixture" and state["run"]["mode"] != "fixture")
                or len(loop["attempt_ids"]) >= loop["call_limit"]
                or len(state["attempts"]) >= state["run"]["max_calls"]
                or sum(a.get("plan_id") == p["plan_id"] for a in state["attempts"].values()) >= plan["call_limit"]
                or any(a["status"] == "pending" or
                       (a["source_id"] == sid and a["query"] == seed["query"])
                       for a in state["attempts"].values())):
            raise ValueError("Candidate is not currently eligible")
        if "carry_receipt" in loop and any(
                state["seed_candidates"][cid]["source_id"] == sid
                and state["seed_candidates"][cid]["query"] == seed["query"]
                for cid in loop["carry_receipt"]["deferred_candidates"]):
            raise ValueError("Candidate repeats a carry-deferred action in this loop")
        exp_id = seed_expectation(state, seed)
        _, versions = expectation_records(state, state["expectations"][exp_id])
        if len(versions) >= state["expectations"][exp_id]["min_versions"]:
            raise ValueError("Expected observations already recorded")
        state["attempts"][eid] = {**p, "source_id": sid, "query": seed["query"],
                                  "seed_id": None, "record": seed["record"], "field": seed["field"],
                                  "expectation_id": exp_id, "status": "pending", "observations": []}
        loop["attempt_ids"].append(eid)
    elif kind == "expectation_checked":
        fields(p, "attempt_id expectation_id observation_ids status")
        attempt = state["attempts"].get(p["attempt_id"])
        if (attempt is None or "loop_id" not in attempt or attempt["status"] == "pending"
                or attempt["expectation_id"] != p["expectation_id"]
                or state["research_loops"][attempt["loop_id"]]["status"] != "running"):
            raise ValueError("Check requires a completed planned attempt")
        exp = state["expectations"][p["expectation_id"]]
        matches, versions = expectation_records(state, exp)
        refs(p["observation_ids"], state["observations"])
        status = "met_in_records" if len(versions) >= exp["min_versions"] else "unmet"
        if set(p["observation_ids"]) != set(matches) or p["status"] != status:
            raise ValueError("Expectation assessment disagrees with recorded observations")
        if any(c["attempt_id"] == p["attempt_id"] for c in state["expectation_checks"].values()):
            raise ValueError("Attempt already assessed")
        state["expectation_checks"][eid] = {**p, "distinct_versions": len(versions)}
    elif kind == "research_loop_finished":
        fields(p, "loop_id reason")
        loop = state["research_loops"].get(p["loop_id"])
        if (loop is None or loop["status"] != "running"
                or p["reason"] not in {"run_budget", "invocation_budget", "no_eligible_candidates", "interrupted"}
                or any(state["attempts"][aid]["status"] == "pending" for aid in loop["attempt_ids"])):
            raise ValueError("Invalid loop completion")
        checked = {c["attempt_id"] for c in state["expectation_checks"].values()}
        if p["reason"] != "interrupted" and not set(loop["attempt_ids"]) <= checked:
            raise ValueError("Completed attempts require recorded reassessment")
        if p["reason"] == "run_budget" and len(state["attempts"]) < state["run"]["max_calls"]:
            raise ValueError("Run budget not exhausted")
        if p["reason"] == "invocation_budget" and len(loop["attempt_ids"]) < loop["call_limit"]:
            raise ValueError("Invocation budget not exhausted")
        loop["status"] = "finished"
        loop["reason"] = p["reason"]
    elif kind == "document_attempt_started":
        fields(p, "source_id format mode basis")
        source = state["sources"].get(p["source_id"])
        registry = {state["run"]["id"]: state["run"], **state["gaps"], **state["claims"],
                    **state["expectations"], **state["seed_candidates"], **state["passages"]}
        refs(p["basis"], registry, required=True)
        if (source is None or source["kind"] == "generated"
                or (source["kind"] == "fixture" and state["run"]["mode"] != "fixture")
                or (p["format"] not in FORMATS and not
                    (p["format"] == "auto" and p["mode"] == "public"
                     and orchestration is not None
                     and p["source_id"] in orchestration.get("admitted_sources", {})))
                or p["mode"] not in {"local", "public", "imported"}
                or (p["mode"] == "public" and p["format"] == "pdf_text")
                or (p["mode"] == "imported" and p["format"] != "pdf_text")
                or (p["mode"] == "public" and not safe_url(source["reference"]))
                or len(state["attempts"]) >= state["run"]["max_calls"]
                or any(loop["status"] == "running" for loop in state["research_loops"].values())
                or any(a["status"] == "pending" for a in state["attempts"].values())
                or any(a.get("document_format") == p["format"] and a["source_id"] == p["source_id"]
                       for a in state["attempts"].values())):
            raise ValueError("Document attempt outside current scope, budget or duplicate")
        state["attempts"][eid] = {"source_id": p["source_id"], "query": "document:" + p["format"],
                                  "seed_id": None, "status": "pending", "observations": [],
                                  "document_format": p["format"], "document_mode": p["mode"],
                                  "basis": p["basis"], "document_id": None}
    elif kind == "document_recorded":
        attempt = state["attempts"].get(p["attempt_id"])
        auto = attempt is not None and attempt.get("document_format") == "auto"
        fields(p, "attempt_id raw_sha256 raw_size text text_sha256 captured_at version_at extractor truncated"
               + (" media_type" if auto else ""))
        format = (OPEN_DOCUMENT_TYPES.get(p["media_type"]) if auto else
                  attempt.get("document_format") if attempt is not None else None)
        if (attempt is None or "document_format" not in attempt or attempt["status"] != "pending"
                or format not in EXTRACTORS
                or attempt["document_id"] is not None or not valid_digest(p["raw_sha256"])
                or type(p["raw_size"]) is not int or not 1 <= p["raw_size"] <= MAX_RAW_BYTES
                or not valid_text(p["text"]) or sha(p["text"].encode("utf-8")) != p["text_sha256"]
                or type(p["truncated"]) is not bool
                or p["extractor"] != EXTRACTORS[format]):
            raise ValueError("Invalid captured document")
        utc_time(p["captured_at"])
        if p["version_at"] is not None:
            utc_time(p["version_at"])
        state["documents"][eid] = {**p, "source_id": attempt["source_id"], "format": format,
                                   "mode": attempt["document_mode"]}
        attempt["document_id"] = eid
    elif kind == "structured_raw_chunk":
        fields(p, "document_id index data")
        did = p["document_id"]
        doc = state["documents"].get(did)
        if (orchestration is None or not orchestration.get("structured_research")
                or doc is None or doc["format"] not in {"json", "csv"} or doc["mode"] != "public"
                or state["attempts"][doc["attempt_id"]]["status"] != "pending"):
            raise ValueError("Raw chunk outside structured public capture")
        chunks = state.setdefault("structured_raw", {}).setdefault(did, [])
        if p["index"] != len(chunks) or eid != did + ":raw:" + str(p["index"]):
            raise ValueError("Unexpected raw chunk sequence")
        structured.validate_chunk(p["data"], p["index"], doc["raw_size"])
        chunks.append(p["data"])
    elif kind == "document_attempt_finished":
        fields(p, "attempt_id status reason")
        attempt = state["attempts"].get(p["attempt_id"])
        if (attempt is None or "document_format" not in attempt or attempt["status"] != "pending"
                or not text_ok(p["reason"], 200)):
            raise ValueError("Invalid document completion")
        doc = state["documents"].get(attempt["document_id"])
        if doc is None:
            if p["status"] not in DOC_FAILURES:
                raise ValueError("No recorded document")
        else:
            if (orchestration is not None and orchestration.get("structured_research")
                    and attempt["document_format"] == "auto" and doc["format"] in {"json", "csv"}):
                structured.retained(state, attempt["document_id"])
            status = "partial" if doc["truncated"] or doc["extractor"] != "utf8" else "observed"
            if p["status"] != status:
                raise ValueError("Document completion must retain extraction limits")
        attempt["status"] = p["status"]
        attempt["reason"] = p["reason"]
    elif kind == "document_version_links_recorded":
        extended = isinstance(p, dict) and "identifiers" in p
        fields(p, "document_id round_id status links identifiers" if extended else "document_id round_id status links")
        did, rid = p["document_id"], p["round_id"]
        doc = state["documents"].get(did)
        round_ = state["orchestration_rounds"].get(rid)
        admitted = orchestration.get("admitted_sources", {}).get(doc["source_id"]) if orchestration and doc else None
        scans = state.setdefault("version_link_scans", {})
        if (orchestration is None or not orchestration.get("structured_research")
                or doc is None or doc["format"] != "json" or admitted is None or admitted["round_id"] != rid
                or round_ is None or round_["status"] != "running" or did in scans
                or state["attempts"][doc["attempt_id"]]["status"] not in {"observed", "partial"}
                or eid != did + ":version-links"
                or {k: v for k, v in p.items() if k not in {"document_id", "round_id"}} != (
                     structured.version_scan(state, did) if extended else structured.version_links(state, did))):
            raise ValueError("Version links must match current retained source metadata")
        scans[did] = dict(p)
        for link in p["links"]:
            cid = source_candidate_id(link["target"])
            candidate = state["source_candidates"].setdefault(cid, {"url": link["target"], "sightings": []})
            candidate.setdefault("version_sightings", []).append(link["id"])
            state.setdefault("version_links", {})[link["id"]] = {**link, "document_id": did, "round_id": rid}
    elif kind == "passage_recorded":
        fields(p, "document_id start end quote")
        doc = state["documents"].get(p["document_id"])
        if (doc is None or state["attempts"][doc["attempt_id"]]["status"] not in {"observed", "partial"}
                or type(p["start"]) is not int or type(p["end"]) is not int
                or not 0 <= p["start"] < p["end"] <= len(doc["text"])
                or p["end"] - p["start"] > 800
                or doc["text"][p["start"]:p["end"]] != p["quote"] or not p["quote"].strip()
                or eid != passage_id(p["document_id"], p["start"], p["end"])):
            raise ValueError("Passage does not match recorded document")
        state["passages"][eid] = dict(p)
    elif kind == "passage_search_recorded":
        fields(p, "document_id query limit passage_ids")
        doc = state["documents"].get(p["document_id"])
        if doc is None or state["attempts"][doc["attempt_id"]]["status"] not in {"observed", "partial"}:
            raise ValueError("Search requires a completed document")
        refs(p["passage_ids"], state["passages"])
        expected = [passage_id(p["document_id"], start, end)
                    for start, end in ranked_ranges(doc["text"], p["query"], p["limit"])]
        if p["passage_ids"] != expected:
            raise ValueError("Passage search does not match deterministic retrieval")
        state["passage_searches"][eid] = dict(p)
    elif kind == "document_assessment_proposed":
        fields(p, "claim_id passage_ids relation rationale limitations producer")
        refs(p["passage_ids"], state["passages"], required=True)
        if (p["claim_id"] not in state["claims"] or p["relation"] not in RELATIONS
                or any(not text_ok(p[key], 4000) for key in ("rationale", "limitations", "producer"))):
            raise ValueError("Invalid document assessment proposal")
        state["document_assessments"][eid] = dict(p)
    elif kind == "document_assessment_reviewed":
        fields(p, "assessment_id status reason")
        if (p["assessment_id"] not in state["document_assessments"]
                or p["status"] not in {"accepted", "rejected", "deferred"}
                or not text_ok(p["reason"], 4000)):
            raise ValueError("Invalid assessment review")
        state["document_reviews"].setdefault(p["assessment_id"], []).append({"id": eid, **p})
    elif kind == "attempt_started":
        fields(p, "source_id query seed_id")
        if any(loop["status"] == "running" for loop in state["research_loops"].values()):
            raise ValueError("Use the planned attempt path while a research loop is active")
        nonempty(p["query"])
        if p["source_id"] not in state["sources"]:
            raise ValueError("Unknown source")
        if len(state["attempts"]) >= state["run"]["max_calls"]:
            raise ValueError("Call budget exhausted")
        if p["seed_id"] is not None:
            seed = state["seeds"].get(p["seed_id"])
            if seed is None or seed["source_id"] != p["source_id"]:
                raise ValueError("Seed/source mismatch")
        state["attempts"][eid] = {**p, "status": "pending", "observations": []}
    elif kind == "observation_recorded":
        fields(p, "attempt_id record field value version_at locator")
        nonempty(p["record"], p["field"], p["value"], p["locator"])
        utc_time(p["version_at"])
        attempt = state["attempts"].get(p["attempt_id"])
        if attempt is None or attempt["status"] != "pending" or "document_format" in attempt:
            raise ValueError("Field observation requires an unfinished field attempt")
        if "candidate_id" in attempt and (p["record"], p["field"]) != (attempt["record"], attempt["field"]):
            raise ValueError("Observation does not match the reserved field lookup")
        source = state["sources"][attempt["source_id"]]
        identity = {"origin": source["origin"], "reference": source["reference"],
                    "record": p["record"], "field": p["field"], "value": p["value"],
                    "version_at": utc_time(p["version_at"]), "locator": p["locator"]}
        # This fingerprint identifies the recorded observation, not the source file.
        state["observations"][eid] = {**p, "source_id": attempt["source_id"],
                                     "fingerprint": hashlib.sha256(canonical(identity).encode()).hexdigest()}
        attempt["observations"].append(eid)
    elif kind == "attempt_finished":
        fields(p, "attempt_id status")
        attempt = state["attempts"].get(p["attempt_id"])
        if (attempt is None or attempt["status"] != "pending" or "document_format" in attempt
                or p["status"] not in ATTEMPT_STATUSES):
            raise ValueError("Invalid field attempt completion")
        if bool(attempt["observations"]) != (p["status"] in {"observed", "partial"}):
            raise ValueError("Completion and observations disagree")
        attempt["status"] = p["status"]
    elif kind == "claim_recorded":
        fields(p, "statement type")
        nonempty(p["statement"])
        if p["type"] not in {"source_claim", "inference", "hypothesis"}:
            raise ValueError("Invalid claim type")
        state["claims"][eid] = dict(p)
    elif kind == "claim_linked":
        fields(p, "claim_id observation_id relation")
        if (p["claim_id"] not in state["claims"] or p["observation_id"] not in state["observations"]
                or p["relation"] not in {"supports", "contradicts", "context"}):
            raise ValueError("Invalid evidence relation")
        obs = state["observations"][p["observation_id"]]
        source = state["sources"][obs["source_id"]]
        if p["relation"] != "context":
            if source["kind"] in {"generated", "unverified"}:
                raise ValueError("Generated/unverified observations are context only")
            if source["kind"] == "fixture" and state["run"]["mode"] != "fixture":
                raise ValueError("Fixture cannot support a non-fixture claim")
            if state["attempts"][obs["attempt_id"]]["status"] not in {"observed", "partial"}:
                raise ValueError("Incomplete attempt cannot support a claim")
        if p in state["links"]:
            raise ValueError("Duplicate evidence relation")
        state["links"].append(dict(p))
    elif kind == "gap_assessed":
        fields(p, "gap_id status reason observation_ids")
        gap = state["gaps"].get(p["gap_id"])
        nonempty(p["reason"])
        if gap is None or p["status"] not in {"open", "unresolved", "resolved_for_observed_versions", "dismissed"}:
            raise ValueError("Invalid gap assessment")
        refs(p["observation_ids"], state["observations"],
             required=p["status"] == "resolved_for_observed_versions")
        if p["status"] == "resolved_for_observed_versions":
            # The legacy two-version experiment has a narrow comparison contract.
            # Detector gaps require a rule-specific resolver, not this generic status.
            if "topic_key" in gap:
                raise ValueError("Detected gap requires rule-specific resolution")
            if any(state["attempts"][state["observations"][oid]["attempt_id"]]["status"] not in {"observed", "partial"}
                   for oid in p["observation_ids"]):
                raise ValueError("Resolution references incomplete attempts")
        gap["status"] = p["status"]
        gap["assessments"].append(dict(p))
    elif kind == "run_stopped":
        fields(p, "reason")
        nonempty(p["reason"])
        if any(j["status"] == "pending" for j in state["model_jobs"].values()):
            raise ValueError("Finish or cancel pending model job before stopping")
        if state["orchestration"] is not None and state["orchestration"]["status"] != "finished":
            raise ValueError("Finish orchestration before stopping the run")
        if any(x["status"] == "pending" for x in state["discovery_searches"].values()):
            raise ValueError("Finish pending discovery before stopping the run")
        if any(loop["status"] == "running" for loop in state["research_loops"].values()):
            raise ValueError("Finish the research loop before stopping the run")
        if any(a["status"] == "pending" for a in state["attempts"].values()):
            raise ValueError("Record completion of pending attempts before stopping")
        state["stop"] = dict(p)
    else:
        raise ValueError("Unknown event kind")


class Ledger:
    """One local research run per SQLite file; explicit create, fail-closed open."""
    def __init__(self, path):
        self.path = Path(path).resolve()

    @classmethod
    def create(cls, path):
        ledger = cls(path)
        # Exclusive creation; never silently replace an existing journal.
        fd = os.open(ledger.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(fd)
        with closing(sqlite3.connect(ledger.path)) as conn:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("""CREATE TABLE events (
                seq INTEGER PRIMARY KEY, event_id TEXT NOT NULL UNIQUE,
                kind TEXT NOT NULL, recorded_at TEXT NOT NULL,
                payload TEXT NOT NULL, prev_hash TEXT NOT NULL, digest TEXT NOT NULL
            )""")
            conn.execute("""CREATE TRIGGER no_event_update BEFORE UPDATE ON events
                            BEGIN SELECT RAISE(ABORT, 'append only'); END""")
            conn.execute("""CREATE TRIGGER no_event_delete BEFORE DELETE ON events
                            BEGIN SELECT RAISE(ABORT, 'append only'); END""")
            conn.execute("PRAGMA user_version=1")
            conn.commit()
        return ledger

    def _connect(self):
        conn = sqlite3.connect(self.path.as_uri() + "?mode=rw", uri=True, timeout=5)
        try:
            conn.execute("PRAGMA synchronous=FULL")
            if conn.execute("PRAGMA user_version").fetchone()[0] != SCHEMA:
                raise IntegrityError("Unsupported or uninitialized journal")
            return conn
        except BaseException:
            conn.close()
            raise

    def _load(self, conn):
        state, events, seen = fresh_state(), [], set()
        previous = GENESIS
        try:
            rows = conn.execute("SELECT seq,event_id,kind,recorded_at,payload,prev_hash,digest FROM events ORDER BY seq")
            for seq, eid, kind, at, raw, prev, digest in rows:
                payload = json.loads(raw)
                event = {"seq": seq, "id": eid, "kind": kind, "recorded_at": at,
                         "payload": payload, "prev_hash": prev}
                if (seq != len(events) + 1 or prev != previous or eid in seen
                        or canonical(payload) != raw or utc_time(at) != at
                        or hash_event(event) != digest):
                    raise IntegrityError("Journal chain mismatch")
                if kind == "research_loop_started" and "carry_receipt" in payload and payload["carry_receipt"]["current_head"] != {"count": seq - 1, "digest": prev}:
                    raise IntegrityError("Carry receipt does not bind to preceding journal head")
                apply(state, eid, kind, payload)
                events.append({**event, "digest": digest})
                seen.add(eid)
                previous = digest
        except (ValueError, KeyError, TypeError, OverflowError, sqlite3.Error) as exc:
            raise IntegrityError("Invalid journal event or schema") from exc
        return {"events": events, "state": state,
                "head": {"count": len(events), "digest": previous}}

    @staticmethod
    def _check_anchor(snapshot, anchor):
        if anchor is None:
            return
        count = anchor.get("count")
        if type(count) is not int or not 0 <= count <= snapshot["head"]["count"]:
            raise IntegrityError("Checkpoint beyond retained history")
        actual = GENESIS if count == 0 else snapshot["events"][count - 1]["digest"]
        if actual != anchor.get("digest"):
            raise IntegrityError("Checkpoint mismatch")

    def read(self, anchor=None):
        with closing(self._connect()) as conn:
            conn.execute("BEGIN")
            snapshot = self._load(conn)
            self._check_anchor(snapshot, anchor)
            return snapshot

    def append(self, eid, kind, payload, expected_head=None):
        return self.append_many([(eid, kind, payload)], expected_head)[0]

    def append_many(self, entries, expected_head=None):
        """Atomic batch, same request ID/payload is an idempotent retry."""
        entries = list(entries)
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            snapshot = self._load(conn)
            state = snapshot["state"]
            known = {event["id"]: event for event in snapshot["events"]}
            previous = snapshot["head"]["digest"]
            count = snapshot["head"]["count"]
            results = []
            for eid, kind, payload in entries:
                nonempty(eid, kind)
                raw = canonical(payload)
                if len(raw.encode()) > MAX_EVENT_BYTES:
                    raise ValueError("Event too large")
                if eid in known:
                    old = known[eid]
                    if old["kind"] != kind or canonical(old["payload"]) != raw:
                        raise ConflictError("Event ID already used for different content")
                    results.append(old)
                    continue
                if expected_head is not None and snapshot["head"] != expected_head:
                    raise ConflictError("Journal head changed")
                # Copy the caller's payload before replay, never mutate input.
                data = json.loads(raw)
                if kind == "research_loop_started" and "carry_receipt" in data and data["carry_receipt"].get("current_head") != {"count": count, "digest": previous}:
                    raise ConflictError("Carry receipt does not bind to preceding journal head")
                apply(state, eid, kind, data)
                count += 1
                at = datetime.now(timezone.utc).isoformat()
                event = {"seq": count, "id": eid, "kind": kind, "recorded_at": at,
                         "payload": data, "prev_hash": previous}
                digest = hash_event(event)
                conn.execute("INSERT INTO events VALUES (?,?,?,?,?,?,?)",
                             (count, eid, kind, at, raw, previous, digest))
                previous = digest
                result = {**event, "digest": digest}
                known[eid] = result
                results.append(result)
            conn.commit()
            return results


def evidence_summary(snapshot, claim_id):
    """Group declared provenance, never equate groups with independence or truth."""
    state = snapshot["state"]
    if claim_id not in state["claims"]:
        raise KeyError("Unknown claim")
    result = {}
    for relation in ("supports", "contradicts", "context"):
        origins, unknown, fingerprints, observation_ids = set(), set(), set(), set()
        for link in state["links"]:
            if link["claim_id"] != claim_id or link["relation"] != relation:
                continue
            oid = link["observation_id"]
            obs = state["observations"][oid]
            source = state["sources"][obs["source_id"]]
            observation_ids.add(oid)
            fingerprints.add(obs["fingerprint"])
            if source["origin"] is None:
                unknown.add(obs["source_id"])
            else:
                origins.add(source["origin"])
        result[relation] = {"declared_origin_groups": sorted(origins),
                            "unknown_origin_source_ids": sorted(unknown),
                            "observation_ids": sorted(observation_ids),
                            "distinct_observation_fingerprints": len(fingerprints)}
    return result
