"""Frozen synthetic development corpus. Not a held-out evaluation.

The search adapter gets only index text, URL and response bytes. Oracle
labels are constructed separately and never passed to execute or search.
All named organizations/observations are fictional.
"""
import json
from hashlib import sha256

VERSION = "development-v1"


def canonical(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode()


def source(url, title, index, body, *, status="observed", mime="text/plain"):
    return {"url": url, "title": title, "index": index,
            "body": body if isinstance(body, str) else canonical(body).decode(),
            "status": status, "mime": mime}


def pair(case, question, field, before, after, *, guide_title, guide_index,
         guide_text, guide_relevant=True, ambiguous=False, blocked=False):
    base = "https://" + case + ".example.org/"
    latest, older, guide = base + "latest.json", base + "prior.json", base + "method.txt"
    old = [{"code": c, field: before, **({"serial": i + 1} if ambiguous else {})}
           for i, c in enumerate("ABC")]
    new = [{"code": c, field: after if i == 0 else before,
            **({"serial": (i + 1) % 3 + 1} if ambiguous else {})}
           for i, c in enumerate("ABC")]
    rows = [
        source(latest, question + " dataset release", question + " " + question,
               {"previousVersion": older, "records": new}, mime="application/json"),
        source(older, "Archive snapshot", "", {"nextVersion": latest, "records": old},
               mime="application/json", status="blocked" if blocked else "observed"),
        source(guide, guide_title, guide_index, guide_text),
    ]
    for i, label in enumerate(("overview", "annual report", "public summary", "background")):
        rows.append(source(base + "context-" + str(i) + ".txt",
                           question + " " + label, question + " general statistics",
                           "General context for " + question + ". No version-specific measurement or method evidence."))
    # Scoring items are exact source representations; accessibility is separate
    # from relevance. These labels do not change after running the benchmark.
    relevant = [latest, older] + ([guide] if guide_relevant else [])
    expected_changes = []
    if not ambiguous and before != after:
        expected_changes.append({"before": older, "after": latest,
                                 "before_locator": "/records/0/" + field,
                                 "after_locator": "/records/0/" + field,
                                 "field": "/" + field, "old": before, "new": after})
    return {"id": case, "question": question, "sources": rows,
            "oracle": {"relevant": relevant, "guide": guide if guide_relevant else None,
                       "changes": expected_changes, "ambiguous": ambiguous,
                       "unavailable": [older] if blocked else [],
                       "note": "Metadata link differences alone are not substantive record differences."}}


def cases():
    result = [
        pair("lake", "lake water quality", "turbidityFlag", "Unknown", "Verified",
             guide_title="TurbidityFlag release protocol", guide_index="turbidityFlag version change documentation lake.example.org",
             guide_text="The turbidityFlag was recoded after calibration verification. Unknown and Verified have different meanings."),
        pair("mobility", "bus punctuality", "arrivalOffset", 15, 25,
             guide_title="Bus punctuality measurement method and version history",
             guide_index="bus punctuality arrivalOffset schema method documentation",
             guide_text="Arrival offset is now measured from the revised scheduled stop time, not departure time."),
        pair("grants", "grant expenditure totals", "unitScale", 1, 1000,
             guide_title="Scale convention", guide_index="currency denomination reporting annex",
             guide_text="unitScale indicates whether values are reported in units or thousands. The underlying amount need not change."),
        pair("school", "assessment rubric records", "rubricCode", "A", "B",
             guide_title="Assessment rubric records schema record identifier documentation",
             guide_index="assessment rubric records serial code method",
             guide_text="The serial field was reassigned; the stable code identifies an assessment. Resolve keys before comparing scores.",
             ambiguous=True),
        pair("register", "permit register records", "permitState", "Active", "Active",
             guide_title="Permit register overview", guide_index="permit register records",
             guide_text="General public overview; no new substantive record change.", guide_relevant=False),
        pair("energy", "solar capacity inventory", "capacity", 10, 12,
             guide_title="Solar capacity inventory methodology", guide_index="solar capacity inventory version history documentation",
             guide_text="The capacity reporting method excludes inactive installations. The earlier capture is unavailable.",
             blocked=True),
    ]
    # No structured gap: reserving actions for a nonexistent follow-up may lose
    # relevant evidence. A genuine counterexample to always preferring gaps.
    case = "services"
    q = "municipal service hours"
    base = "https://services.example.org/"
    rows = [source(base + f"record-{i}.txt", q + " " + word, q + " " + q,
                   text)
            for i, (word, text) in enumerate((
                ("directory", "Service hours directory: Monday 08:00."),
                ("branch-a", "Branch A opens Tuesday 09:00."),
                ("branch-b", "Branch B opens Wednesday 10:00."),
                ("branch-c", "Branch C opens Thursday 11:00."),
                ("branch-d", "Branch D opens Friday 12:00.")))]
    result.append({"id": case, "question": q, "sources": rows,
                   "oracle": {"relevant": [r["url"] for r in rows], "guide": None,
                              "changes": [], "ambiguous": False, "unavailable": [],
                              "note": "No version link or structured gap; broad capture is the objective."}})
    return result


def frozen():
    return sha256(canonical({"version": VERSION, "cases": cases()})).hexdigest()
