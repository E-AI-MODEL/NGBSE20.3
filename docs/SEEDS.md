# Seed Engine and BALLM

The old BALLM implementation combined broad statistics, LLM questions, fallback questions and a first-ten truncation. This implementation keeps the idea of exploring a missing or unexpected possibility, but separates a recorded question, a proposed task, a selection decision and eventual execution. It does not import the old code or assign Shadowseed weights.

## Seed planning

    python -m ngbse.seeds out/run.sqlite --allow-source archive --calls 2

The journal must be active. Default scope and call allowance are empty/zero; there are no network calls. The planner harvests current deterministic gaps and stores every distinct rule candidate, including unsourced questions. Only a gap connected to an explicit field expectation and registered source becomes a structured field_lookup candidate. Its query is a canonical JSON pair [record, field], not a shell command, URL or model instruction. Other gaps (including source failure, temporal change and claim conflicts) remain review questions until an appropriate task is specified. No fake search query is manufactured for them.

The plan records a decision for every stored candidate. Explicit gap preference is first, then a documented deterministic rule order and stable tie-breaks. No confidence score or empirically measured information gain is implied. Selection requires an explicitly listed source, eligible declared source kind, a current open gap, remaining call budget and no exact prior attempt or pending source attempt. At most one candidate per topic is selected per plan. Unselected alternatives remain stored: budget_deferred, same_topic_deferred, no_source, needs_review, source_not_allowed, source_kind_ineligible, already_attempted, pending_source, historical or gap_inactive. A changed basis may yield a new candidate; this is not semantic deduplication. Repeated identical plans do not grow the journal. A later plan may supersede an earlier plan but cannot erase it.

A selected candidate is advisory. It does not grant permission, allocate a durable reservation, resolve a gap or call a collector. The existing legacy seed_proposed and attempt paths have not been replaced by the future executor. Before execution, a separate runtime must check the current journal head, approved source and task, capability/cost/egress policy, remaining budget and idempotency; plan selection alone is insufficient. No automatic retries of failed or empty field lookups.

## BALLM intake

    from ngbse.ballm import context, intake
    package = context(ledger)
    # A caller may use this local export to ask a model or a human for proposals.
    # Do not send sensitive material to a third party without authorization.
    result = intake(ledger, proposals, producer="chosen-proposer",
                    expected_head=package["head"])

Each proposal object contains exactly gap_id (nullable), basis (nonempty registered event IDs), question, expected, counter_observation, rationale and source_id (nullable registered source). It can introduce a new direction without an existing gap. The proposer label is a declaration, not proof of identity. Context export is explicit and local; this module never invokes a model. Well-formed unique proposals are retained without a ten-question limit. An input batch above 1000 is explicitly rejected, not truncated; callers can split it and refresh context. Invalid items are accounted for by index and rejection reason, not preserved verbatim (to avoid recording arbitrary untrusted or secret-bearing malformed input). Exact duplicates are accounted for. Different valid wording is retained; no semantic assessment or automated content sanitization is claimed. Valid free text must be handled under the same privacy policy as the ledger.

BALLM questions remain unverified, review-only candidates even with an allowed source and available budget. They cannot become evidence or selected field tasks simply by adding fields such as confidence, authorization or task. No fallback questions if nothing is supplied. Stale proposer context or concurrent planning changes are rejected using journal heads. The event schema additions are readable by the new reader; older readers cannot replay new event types.

## Validation scope

Synthetic regression tests check preservation of more than ten proposals, explicit source and call scope, caller preference, blocked repeats, missing sources, historical candidates, valid and malformed BALLM input, stale context, and attempts to select model-authored proposals directly. These tests establish mechanics, not semantic quality, live LLM integration or research payoff. The next step is a bounded executor with a real, explicitly permitted collector and evidence-dependent reassessment.

## Optional replay-bound cross-run carry

`ngbse.carry` exports a bounded, weight-zero question list from an anchored
native journal, preserves failed attempts and original event references, and
compares prior exact actions with rederived current field lookups. A carry
receipt binds the original checkpoint and current prepared head. It can only
prioritize or defer current candidates, never authorize new sources or close a
gap. A request that only failed may be asked again, after the questions never
put; an answer only with an explicit retry or a caller-set `recheck_before`.
All of this requires the native current scope and budget. A caller preference
in `seeds.plan` follows the topic when a new observation renews the gap ID. See [the versioned contract](research-integration/CONTRACT.md) and
[development comparison](research-integration/REPORT.md). Existing calls to
`seeds.plan` and `research.run` do not use carry unless requested.
