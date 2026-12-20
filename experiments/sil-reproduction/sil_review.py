"""Blindspot technical review for SIL candidate findings.

Deterministic checks only: which evidence level the recorded data reaches, which
alternative explanations apply, which counter-checks actually ran and where the
evidence stops. This is a self-review by the same pipeline that produced the
item; it is never presented as independent validation.
"""
from __future__ import annotations

LEVELS = [
    "observed_information_difference",
    "established_relevant_information_loss",
    "possible_operational_consequence",
    "observed_decision",
    "executed_action",
    "verified_security_outcome",
]

CHAIN = {  # route -> SIL function(s) the observation is taken at
    "github-api": ["N06"], "advisory-db-git": ["N06"], "osv-api": ["N07"], "nvd-api": ["N07", "N08"],
    "nvd-history": ["N07"], "cve-services": ["N05"], "epss-api": ["N08"],
    "github-issue": ["N09", "N10", "N16"], "github-commit": ["N09"], "web-document": ["N13"],
}

ALTERNATIVES = {
    "revision": [
        "Legitimate correction or reassessment by the publisher (expected behaviour, not loss)",
        "Format or schema migration that changes representation without changing meaning",
        "Bulk metadata refresh (e.g. EPSS or reference updates) rather than a substantive reassessment",
    ],
    "difference": [
        "Downstream copy not yet refreshed within its normal synchronisation interval",
        "Intentionally different semantics or an independent assessor (not a copy)",
        "Normalisation/mapping difference between schemas (e.g. severity labels, vector versions)",
        "Shared upstream origin: agreement or disagreement between copies is not independent evidence",
    ],
    "relation": [
        "Mention without data dependency (discussion, changelog, unrelated reuse of the identifier)",
        "Dependency runs through an intermediate source rather than directly",
    ],
    "report": [
        "User configuration, environment or version mismatch",
        "Expected behaviour misunderstood by the reporter",
        "Issue already fixed or duplicate of an earlier report",
    ],
    "reproduction": [
        "The register value was transcribed from a different representation or time",
        "The publisher changed the record after the register date (legitimate revision)",
    ],
}


def review(item, freshness):
    """Return a review record for one candidate item (dict produced by the pipeline)."""
    kind = item["kind"]
    level = 0
    reasons = []
    if kind == "difference" and item.get("timing") == "persistence_candidate" and item.get("lineage_documented"):
        level = 1
        reasons.append("Downstream copy older than the upstream change by more than the configured refresh interval "
                       "along a documented lineage edge: loss of currency at representation level.")
    elif kind == "difference":
        reasons.append("A difference between representations is not by itself information loss.")
    elif kind == "revision":
        reasons.append("A dated source-side change of an existing record; information change, not loss.")
    if item.get("reported_consequence"):
        reasons.append("A third-party report mentions an operational effect; not independently observed.")
    checks = list(item.get("counter_checks", []))
    if not checks:
        reasons.append("No counter-check executed for this item.")
    return {
        "level": LEVELS[level],
        "level_index": level,
        "not_reached": LEVELS[level + 1:],
        "level_reasons": reasons,
        "alternative_explanations": ALTERNATIVES.get(kind, []),
        "counter_checks": checks,
        "freshness": freshness,
        "chain_functions": sorted({f for route in item.get("routes", []) for f in CHAIN.get(route, [])}),
        "evidence_limits": item.get("limits", []) + [
            "No local decision, executed action or verified security outcome was observed.",
            "Publisher representations are recorded as served; authenticity is not verified.",
        ],
        "self_review": True,
        "independent_validation": False,
    }


def disposition(item, rev):
    """Map a reviewed item to an output category without upgrading weak evidence."""
    fresh = rev["freshness"]["status"]
    if fresh == "future_rejected":
        return "rejected_stale"
    if fresh in {"historical", "stale_republished"}:
        return "rejected_stale" if item.get("offered_as_current") else "historical_material"
    if fresh in {"undated_review", "modification_unverified"}:
        return "candidate_findings"
    complete = bool(rev["counter_checks"]) and item.get("compared", False)
    return "new_current_findings" if complete else "candidate_findings"
