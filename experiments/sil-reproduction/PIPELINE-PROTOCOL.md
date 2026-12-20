# SIL pipeline protocol — pre-execution

Authority: docs/CANON.md, docs/RESEARCH.md, docs/LEDGER.md, docs/SEEDS.md, docs/PRODUCTIVE.md. No second engine, invented scores or automatic model authority.

## Research design

Run three tracks: reproduce existing cases; discover previously unexamined actors/interfaces; challenge the chain model itself. KEV discovery is a retrospective example, not a selection bias or comparative result. Allocate an explicit caller-approved budget to each track before execution. Select candidates by documented role, interface comparability, open gap and available primary evidence. Include successful transfers, corrections, negative cases and legitimate semantic differences. Preserve inaccessible sources as unknown.

Unit: one identifiable information element or instruction, source version, transformation and receiving state at a specific boundary. Record actor, function, input/output, version and observation time separately; source origin, exact locator, artifact hash, method, configuration, policy, expected observation and disconfirming observation. Do not equate discrepancy with loss, missing observation with missing information, or scanner output with system state. Distinguish discovery, persistence, propagation, amplification, accumulation and recovery as hypotheses to test; no automatic causal promotion.

## Execution

1. Freeze starting register and input manifest; verify hashes. Register sources, claims and explicit field expectations in the native ledger. Historical summaries are not original source observations.
2. Collect through approved read-only adapters; record failures, nulls and counterevidence. Compare like-for-like inputs and distinguish source lineage from independent observations.
3. Recompute gaps using the existing engine. Preserve rule seeds and their selection/rejection reasons. BALLM proposes missing actors, edges, alternative explanations and questions anchored to registered IDs, with expected and counter-observations. Never grant tool authority or evidence status to proposals.
4. Gatekeeper checks current head, explicit source scope, task eligibility, remaining budget and prior attempts. Public discovery is opt-in and limited to supported provider routes; do not export private evidence. Unsupported semantic tasks remain review questions.
5. Execute eligible lookups, reassess exact expectations and preserve the journal. Separate evidence for information state, local decision, executed action and verified outcome. Revisit earlier claims and candidate model changes after new evidence. Stop on budget or lack of eligible tasks, not claimed completeness.
6. Independent evaluator receives raw inputs, scope and protocol, not the preferred conclusion. Compare against an equal-budget ordinary-notes control in a prospective longitudinal trial; record later useful questions, searches, decisions, false leads and review burden. Retain nulls and rejected seeds.

## Acceptance before broad pipeline execution

- Native ledger replay and source/expectation registration verified on current commit.
- Known fixture yields expected unresolved timing gap; no fabricated historical dates or production effects.
- Seed planner preserves candidate and rejection history; BALLM intake rejects invalid basis and cannot directly execute a proposal.
- At least one real pinned source adapter tested end-to-end, including correction and negative control; source identity and version verified separately.
- Chain-wide selection includes non-KEV routes and a model-challenge track; actual source edges documented, not inferred from brand names.
- Explicit source permissions, budgets, stop conditions, and privacy boundary recorded.
- Tests actually run with commit, command, output and failures retained. Review-only tasks remain visible; no automatic promotion.
- Independent comparative evaluation is a later research outcome, not a prerequisite for a bounded pilot.

## Status against acceptance (December 2026, PR #19)

| Criterion | Status | Evidence |
|---|---|---|
| Native ledger replay, source and expectation registration on current commit | Met | Every run journal replays; tests check the chain, the stopped state and the event counts |
| Known fixture yields expected timing behaviour, no fabricated dates | Met, revised | EPSS fixtures now carry the dates on which FIRST served each value (CI capture). The temporal expectation is met and a `temporal_change` gap appears. Replay keeps older versions as baselines |
| Seed planner keeps candidates and decisions; BALLM intake rejects invalid basis; no direct execution | Met | `seeds.plan` runs every round. BALLM proposals with an invalid basis are rejected. Accepted proposals reach a provider only through the term gatekeeper, with the candidate as basis |
| Real pinned source adapter end-to-end, with correction and negative control | Met | Live CI pilots: GitHub advisories and advisory-database history, OSV, NVD, CVE Services, FIRST. Positive controls and metadata-only updates are recorded as negatives |
| Non-KEV routes and a model-challenge track; edges documented, not inferred | Met | KEV is not a default route. Lineage edges carry a documentation link. Model-change candidates are created only from observed events |
| Permissions, budgets, stop conditions and privacy boundary recorded | Met | `sil-config.json` plus the frozen window and arm in the journal scope. Keys are never journaled |
| Tests run with commit, command and output retained | Met | `python -m unittest discover -s tests`; CI runs on every push to the PR (see PR description) |
| Independent comparative evaluation | Open | A notes control arm runs at the same reference time in CI and `compare` prints countable events. This is preparation, not an evaluation |
| Real model call | Not completed here | Implemented and contract-tested. No model key is configured in this environment or in the repository's CI secrets, so no live BALLM call has run |

