"""Offline SIL research runner; explicitly bound snapshots only."""
import argparse
import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from ngbse.ledger import Ledger
from ngbse.collectors import LocalSnapshots, CollectionResult
from ngbse import research, seeds, ballm

def timestamp(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("Timezone required")
    return dt.astimezone(timezone.utc)

def fresh(value, now, days=30):
    return now - timedelta(days=days) <= timestamp(value) <= now

def run(config_path, journal, *, now, days=30, proposals=()):
    if not 1 <= days <= 30:
        raise ValueError("Discovery window must be 1–30 days")
    config_path = Path(config_path)
    config = json.loads(config_path.read_text())
    ledger = Ledger.create(journal)
    events = [("run", "run_started", {"question": config["question"],
        "scope": config["scope"] + " UTC window: " + now.isoformat() + " / " + str(days) + " days",
        "max_calls": config["policy"]["max_actions"], "mode": "unverified"})]
    bindings = {}
    manifest = {}
    for row in config["snapshots"]:
        sid = row["source_id"]
        path = config_path.parent / row["path"]
        raw = path.read_bytes()
        manifest[sid] = hashlib.sha256(raw).hexdigest()
        bindings[sid] = path
        events.append((sid, "source_registered", {k: row[k] for k in ("publisher","reference","origin")} | {"kind":"unverified"}))
    for row in config["expectations"]:
        events.append((row["id"], "expectation_registered", {k:v for k,v in row.items() if k != "id"}))
    ledger.append_many(events)
    local = LocalSnapshots(bindings)
    rejected = []
    def collect(sid, source, record, field):
        if hashlib.sha256(bindings[sid].read_bytes()).hexdigest() != manifest[sid]:
            return CollectionResult("error")
        result = local(sid, source, record, field)
        if result.observation and not fresh(result.observation.version_at, now, days):
            rejected.append({"source_id":sid,"reason":"outside_window","version_at":result.observation.version_at})
            return CollectionResult("no_result")
        return result
    result = research.run(ledger, collect, allowed_sources=tuple(bindings),
                          max_new_calls=config["policy"]["max_actions"])
    context = ballm.context(ledger)
    intake = ballm.intake(ledger, list(proposals), producer="caller-supplied proposals",
                          expected_head=context["head"])
    plan = seeds.plan(ledger, allowed_sources=tuple(bindings), max_new_calls=0)
    return {"manifest":manifest,"rejected":rejected,"research":result,"intake":intake,
            "plan":plan,"head":ledger.read()["head"],"scope":"Local declared snapshots; not live discovery or verified operational outcomes."}

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("config")
    p.add_argument("journal")
    p.add_argument("--days",type=int,default=30)
    a = p.parse_args()
    print(json.dumps(run(a.config,a.journal,now=datetime.now(timezone.utc),days=a.days),indent=2))
