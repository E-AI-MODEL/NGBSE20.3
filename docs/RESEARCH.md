# Research Loop

The new synchronous local executor closes the deterministic field-lookup loop:

    detect current gaps -> plan one eligible lookup -> commit reservation
    -> collect -> commit result -> reassess the exact expectation -> repeat

Only rule-derived field lookups tied to registered expectations can execute. A BALLM question, model suggestion, or a previous advisory selection does not grant permission. The caller supplies allowed source IDs, a trusted read-only collector and an explicit call limit. The run-wide limit includes previous attempts. Each iteration re-plans against current state, re-detects the gap and atomically reserves the attempt with the expected journal head. Replay checks source scope, plan selection, matching expectation, available budget and no exact prior attempt. One local loop at a time; ordinary legacy attempt starts are blocked during a loop. The journal is a trusted local API, not an authenticated multi-tenant access boundary.

## Local snapshots

Bind an explicitly authorized file to a registered source ID. Its content must be UTF-8 JSON, at most 1 MiB, with exactly these top-level fields:

    {"source_reference":"fixture:archive","version_at":"2026-12-10T06:11:47Z","records":{"record-id":{"field":"Unknown"}}}

Record and field keys are exact strings, values must be nonempty strings. A missing record/field yields no_result; an invalid document, duplicate JSON key or malformed value yields error. A mismatched source reference yields rejected_scope. The file hash and escaped JSON pointer are included in the observation locator. The supplied version timestamp and source identity remain declarations. The file is not accessed via a model-generated path or URL. No external API or network request is required.

    python -m ngbse.research out/run.sqlite --bind archive=archive.json --calls 2

The journal must be active and have registered sources and explicit expectations. Bindings are the only allowed sources in the CLI. The Python API also accepts a trusted collector callback; arbitrary callback code is NOT sandboxed, has no enforced wall-clock timeout or network policy, and must not be supplied by a model or untrusted source. Production adapters need separate capability, cost, timeout and egress controls.

## Reassessment and stopping

Each completed planned attempt is followed by a typed expectation_checked event. Replay calculates the matching completed observations and distinct normalized version times, and rejects a fabricated assessment. met_in_records means only the specified field/version requirement was observed; it is not proof of truth, independence, absence of intermediate changes or exact event timing. Conflicting recorded values may satisfy a structural availability expectation while producing a separate conflict gap. The next scan can stop emitting the fulfilled expectation and discover new gaps; earlier candidates and assessments remain in the journal.

One logical collector attempt consumes a call from the budget, even for an unavailable source. Different eligible sources can be tried after an empty or failed attempt. No exact automatic retry. Stops: no eligible candidates, invocation budget, run budget. A final zero-call plan harvests newly visible gaps. Finishing an invocation does not close the whole research run; a later explicit invocation can continue within remaining budget. A stop does not establish that all knowledge gaps were resolved.

On process interruption, the reservation remains pending and the loop running. Starting another loop is blocked. After verifying the original worker has stopped, a trusted local operator may call abandon_interrupted(ledger, loop_id, worker_stopped=True) to record interrupted completion, preserve any partial observations, and allow a new explicitly scoped invocation. This is not automatic crash recovery or exactly-once execution. An exception while saving or planning can also leave a running loop; no silent re-execution.

## Test evidence

Integration tests write and read actual local snapshot files, persist a multi-round research run in SQLite, show an unresolved two-version expectation becoming met_in_records and a new temporal_change gap appearing. They also cover missing, malformed and unapproved sources, wrong-field output, empty searches, budgets, continued invocation, interruption and explicit recovery, forged assessments, stale reservation, and model-proposal isolation. These are local/synthetic cases, not a live web collector test or a comparative research benchmark.
