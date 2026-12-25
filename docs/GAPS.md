# Gap Engine

This first deterministic detector inspects a replayed local Evidence Ledger. It does not call an LLM or the network. The output is a set of scoped research questions, not a finding of hidden truth. Every candidate has a deterministic ID, a topic key, exact event references, a reason, a testable expected observation and registered source suggestions. Source suggestions are not action permissions, executed seeds, or independent confirmations.

## Detectable signals

| Rule | Concrete trigger | Interpretation limit |
| --- | --- | --- |
| source_access | Latest attempt for the same source and query is incomplete, blocked or failed | Missing access is not missing real-world information |
| expected_coverage / evidence / method / observability / temporal | Explicit expectation is not met by recorded versions of the required field | No assumption about an arbitrary field or unregistered source |
| version_conflict | Same declared origin, record, field and normalized version timestamp, different recorded values | No selection of the correct value |
| temporal_change | Adjacent unambiguous versions in that exact declared series differ | No exact event time, causal explanation or guarantee about changes between snapshots |
| claim_evidence | No supporting field link and no currently accepted supporting passage assessment | Not a falsehood verdict; counterevidence and context remain visible |
| document_support_unverified | Accepted supporting passage assessment exists, without a supporting field link | Recorded document judgment, not verified evidence or automatic closure |
| claim_conflict | Explicit opposing field relations, or opposing relations across field links and accepted passage assessments | Relations are declarations, not semantic verification |
| document_review_conflict / document_review_insufficient | Opposing or explicitly insufficient currently accepted passage assessments | Review judgments do not establish truth |
| provenance_unknown | Linked evidence has no declared origin | Unknown is not independent |
| shared_origin | Multiple supporting source references share one declared origin | A source count is not corroboration |

The latest review status determines whether a passage assessment contributes. Missing support and reviewed but unverified support are distinct current signals. Counterevidence, unknown provenance and shared source lineage remain visible across both tracks; the historical journal is not rewritten. Document judgments never become field-observation links or permission to execute a task.

A successful later attempt for the same query removes the current access signal; the earlier failure is still stored. A no-result search does not create an automatic absence claim or gap. Explicit expectations can surface a missing observation even after no-result or partial searches. Generated observations and out-of-mode fixtures are not used in structured comparison; unverified records may yield a question about their recorded values, never proof of authenticity. Equal snapshots produce no detected change, not proof of no intermediate changes.

## Use

    python -m ngbse.gaps out/run.sqlite

Inspection works on stopped runs without writing. Add `--persist` for an active run. The detector stores new candidates via typed gap_detected events in one transaction at the analyzed head. Repeated identical candidates do not append events. A changed basis can produce a new candidate under the same topic key; earlier candidates remain available. prior_only_ids reports stored detector candidates no longer emitted by this scan, not automatically closed gaps. Manual or historical gap IDs may still overlap semantically; no semantic deduplication is claimed.

An explicit expectation can be registered before collecting:

    ledger.append("expected-method", "expectation_registered", {
        "type": "method", "source_ids": ["report"],
        "record": "study", "field": "measurement_method",
        "min_versions": 1, "purpose": "Document how the outcome was measured"
    })

The source IDs must already exist. For multiple required versions, sources must share one declared origin. Field/record matching is exact; comparable semantics, actual source identity and data authenticity are not validated by these rules. Timestamp aliases are normalized to UTC. The existing journal format remains readable; new event types require the new reader.

The detector never resolves a gap by itself and never starts a collector. The legacy resolved_for_observed_versions assessment is blocked for detected gaps; a future rule-specific resolver must establish the correct evidence conditions. A user or model may still record an assessment with its reason; this is not an authoritative proof mechanism. Model-based semantic gap discovery, selection and authorized execution are separate subsequent work. Test coverage is deterministic and synthetic; no measured superiority over ordinary research is claimed.

## Trace projections (opt-in contract v2)

A native run explicitly using `ngbse-trace/v2` scope can derive review-only
trace coverage, alignment and difference candidates from exact recorded
projection hashes and declared connections. These are not evidence of relevant
information loss or of a missing hidden event. Older trace journals are not
reclassified. See [the research contract](research-integration/CONTRACT.md).
