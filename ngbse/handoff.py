"""Pure contract for an optional, local-first BALLM checkpoint."""
import re
from .model_contract import build_request, RUNTIMES
from .discovery_contract import text_ok
from . import productive

PROFILE = "research-loop-v1"


def validate(config, providers):
    if (not isinstance(config, dict) or set(config) != {
            "runtime", "model", "max_jobs", "max_output_tokens", "hits_per_search",
            "passages_per_document", "provider_order"}):
        raise ValueError("Invalid BALLM handoff configuration")
    if (not isinstance(config["runtime"], str) or config["runtime"] not in RUNTIMES
            or not isinstance(config["model"], str)
            or not re.fullmatch(r"[A-Za-z0-9._:/-]{1,160}", config["model"])
            or not isinstance(config["provider_order"], list)
            or any(not isinstance(p, str) for p in config["provider_order"])
            or len(config["provider_order"]) != len(providers)
            or set(config["provider_order"]) != set(providers)):
        raise ValueError("Invalid BALLM runtime or providers")
    for key, lo, hi in (("max_jobs", 1, 10), ("max_output_tokens", 128, 4096),
                        ("hits_per_search", 1, 25), ("passages_per_document", 1, 5)):
        if type(config[key]) is not int or not lo <= config[key] <= hi:
            raise ValueError("Invalid BALLM handoff limits")


def request(state, job_id, rid):
    o = state["orchestration"]
    config = o["model_handoff"]
    # Prefer substantive differences and failed source access, with recent
    # passages from different documents. The model may suggest a new gap.
    ranks = {"structured_difference": 0, "source_access": 1,
             "structured_alignment": 2, "structured_version_unresolved": 3}
    gids = [gid for gid, gap in sorted(state["gaps"].items(),
                key=lambda item: (ranks.get(item[1]["type"], 9), item[0]))
            if gap["status"] in {"open", "unresolved"}][:6]
    pids, seen = [], set()
    for pid, p in reversed(list(state["passages"].items())):
        did = p["document_id"]
        if did not in seen:
            pids.append(pid)
            seen.add(did)
        if len(pids) >= 4:
            break
    if not (pids or gids):
        return None
    return build_request(state, job_id, task="ballm", runtime=config["runtime"],
                         model=config["model"], passage_ids=pids, gap_ids=gids,
                         claim_id=None, max_output_tokens=config["max_output_tokens"],
                         profile=PROFILE)


def can_checkpoint(state, rid):
    o = state.get("orchestration") or {}
    cfg = o.get("model_handoff")
    row = state["orchestration_rounds"].get(rid)
    calls = len(state["attempts"]) + len(state["discovery_searches"])
    return (cfg is not None and row is not None and row["status"] == "running"
            and "checkpoint" not in row and calls > row["start_actions"]
            and o["max_actions"] - calls >= 2
            and len(state["orchestration_rounds"]) < o["max_rounds"]
            and len(state["model_jobs"]) < cfg["max_jobs"]
            and not any(a["status"] == "pending" for a in state["attempts"].values())
            and not any(a["status"] == "pending" for a in state["discovery_searches"].values())
            and not any(j["status"] == "pending" for j in state["model_jobs"].values()))


def selected_valid(state, checkpoint, cid):
    if cid is None:
        return True
    job = state["model_jobs"].get(checkpoint["job_id"], {})
    seed = state["seed_candidates"].get(cid, {}) if isinstance(cid, str) else {}
    q = seed.get("question")
    return (job.get("status") == "completed" and cid in job["accepted_ids"]
            and seed.get("origin") == "ballm" and seed.get("producer") == "model-job:" + checkpoint["job_id"]
            and text_ok(q, 2000) and q == q.strip() and bool(re.search(r"\w", q))
            and q not in {r["query"] for r in state["orchestration_rounds"].values()})


def next_choice(state, row):
    """Use a selected model direction, otherwise the existing rule policy."""
    if row.get("selected_model_candidate") is not None:
        cid = row["selected_model_candidate"]
        return cid, state["seed_candidates"][cid]["question"], "caller_approved"
    for cid in row["candidate_ids"]:
        if productive.eligible(state, cid):
            return cid, state["seed_candidates"][cid]["query"], "public_gap_policy"
    return None


def status(state):
    rows = list(state["orchestration_rounds"].values())
    row = rows[-1] if rows else {}
    checkpoint = row.get("checkpoint")
    if checkpoint is None or row["status"] != "running":
        return {"status": "not_waiting"}
    job = state["model_jobs"][checkpoint["job_id"]]
    return {"status": "awaiting_receipt" if job["status"] == "pending" else "awaiting_selection",
            "round_id": row["id"], "job_id": checkpoint["job_id"], "job_status": job["status"],
            "request": {"request": job["request"], "request_sha256": job["request_sha256"]}
                if job["status"] == "pending" else None,
            "model_candidates": job["accepted_ids"],
            "rule_candidates": checkpoint["rule_candidates"]}
