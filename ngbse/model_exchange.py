"""Explicit request/receipt exchange for browser or other model runtimes."""
from __future__ import annotations

import argparse
import hashlib
import json
import uuid
from pathlib import Path

from .ballm import prepare_intake
from .collectors import unique_object
from .ledger import Ledger, ConflictError
from .model_contract import build_request, digest, validate_output, usage_valid, MAX_OUTPUT_BYTES
from .seeds import require_active

RECEIPT_KEYS = {"id", "request_sha256", "runtime", "model", "status", "output", "usage"}
FAILURES = {"error", "unsupported", "cancelled", "truncated"}


def configure(ledger, *, max_jobs):
    snap = ledger.read()
    require_active(snap)
    ledger.append("model-scope", "model_exchange_configured", {"max_jobs": max_jobs}, expected_head=snap["head"])


def issue(ledger, *, task, runtime, model, passage_ids=(), gap_ids=(), claim_id=None, max_output_tokens=1024):
    snap = ledger.read()
    s = require_active(snap)
    job_id = "model:" + uuid.uuid4().hex
    request = build_request(s, job_id, task=task, runtime=runtime, model=model,
                            passage_ids=list(passage_ids), gap_ids=list(gap_ids),
                            claim_id=claim_id, max_output_tokens=max_output_tokens)
    body = {"request": request, "request_sha256": digest(request)}
    ledger.append(job_id, "model_job_started", body, expected_head=snap["head"])
    return body


def submit(ledger, receipt):
    snap = ledger.read()
    s = require_active(snap)
    if not isinstance(receipt, dict) or set(receipt) != RECEIPT_KEYS or not isinstance(receipt["id"], str):
        raise ValueError("Invalid receipt envelope")
    job_id = receipt["id"]
    job = s["model_jobs"].get(job_id)
    if job is None or job["status"] != "pending":
        raise ValueError("Unknown or completed model job")
    request = job["request"]
    if (receipt["request_sha256"] != job["request_sha256"] or receipt["runtime"] != request["runtime"]
            or receipt["model"] != request["model"] or not usage_valid(receipt["usage"])
            or not isinstance(receipt["status"], str) or receipt["status"] not in FAILURES | {"completed"}):
        raise ValueError("Receipt does not match pending job")
    if snap["events"][-1]["id"] != job_id:
        raise ConflictError("Model context changed; cancel and issue a new request")
    status = receipt["status"]
    raw_hash = None
    entries, accepted = [], []
    producer = "model-job:" + job_id
    if status == "completed":
        try:
            output = receipt["output"]
            if not isinstance(output, str):
                raise ValueError("Expected raw JSON string")
            raw = output.encode("utf-8")
            if len(raw) > MAX_OUTPUT_BYTES:
                raise ValueError("Model output exceeds byte limit")
            raw_hash = hashlib.sha256(raw).hexdigest()
            obj = json.loads(output, object_pairs_hook=unique_object)
            items = validate_output(request, obj)
            if request["task"] == "ballm":
                entries, result = prepare_intake(snap, items, producer=producer, expected_head=snap["head"])
                if result["rejected"]:
                    raise ValueError("Model proposal intake rejected")
                accepted = result["accepted_ids"]
            else:
                for index, item in enumerate(items):
                    aid = job_id + ":assessment:" + str(index)
                    entries.append((aid, "document_assessment_proposed",
                                    {"claim_id": request["claim_id"], **item, "producer": producer}))
                    accepted.append(aid)
        except (ValueError, TypeError, UnicodeError, RecursionError, OverflowError):
            status, entries, accepted = "invalid_output", [], []
    elif receipt["output"] is not None:
        raise ValueError("Failed receipt must not contain output")
    payload = {"job_id": job_id, "status": status, "output_sha256": raw_hash,
               "accepted_ids": accepted, "usage": receipt["usage"]}
    entries.append((job_id + ":finish", "model_job_finished", payload))
    ledger.append_many(entries, expected_head=snap["head"])
    return payload


def cancel(ledger, job_id):
    snap = ledger.read()
    require_active(snap)
    body = {"job_id": job_id, "status": "cancelled", "output_sha256": None,
            "accepted_ids": [], "usage": None}
    ledger.append(job_id + ":finish", "model_job_finished", body, expected_head=snap["head"])
    return body


def main():
    parser = argparse.ArgumentParser(description="Local model request/receipt exchange. No provider calls.")
    parser.add_argument("journal")
    commands = parser.add_subparsers(dest="command", required=True)
    config = commands.add_parser("configure")
    config.add_argument("--jobs", type=int, required=True)
    req = commands.add_parser("issue")
    req.add_argument("--task", choices=["ballm", "semantic"], required=True)
    req.add_argument("--runtime", choices=["webllm", "ollama", "external"], default="webllm")
    req.add_argument("--model", required=True)
    req.add_argument("--passage", action="append", default=[])
    req.add_argument("--gap", action="append", default=[])
    req.add_argument("--claim")
    req.add_argument("--tokens", type=int, default=1024)
    finish = commands.add_parser("submit")
    finish.add_argument("receipt")
    stop = commands.add_parser("cancel")
    stop.add_argument("id")
    args = parser.parse_args()
    ledger = Ledger(args.journal)
    if args.command == "configure":
        configure(ledger, max_jobs=args.jobs)
        result = {"configured": True}
    elif args.command == "issue":
        result = issue(ledger, task=args.task, runtime=args.runtime, model=args.model,
                       passage_ids=args.passage, gap_ids=args.gap, claim_id=args.claim, max_output_tokens=args.tokens)
    elif args.command == "submit":
        with Path(args.receipt).open("rb") as stream:
            data = stream.read(6 * MAX_OUTPUT_BYTES + 1)
        if len(data) > 6 * MAX_OUTPUT_BYTES:
            raise ValueError("Receipt too large")
        result = submit(ledger, json.loads(data.decode("utf-8"), object_pairs_hook=unique_object))
    else:
        result = cancel(ledger, args.id)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
