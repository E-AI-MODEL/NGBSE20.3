# Evidence Ledger

The local journal records one research run per SQLite database, with no external packages or keys. It stores typed events, not a mutable "truth" table. Use a new file under the ignored `out/` directory. Create that directory before creating a ledger.

    from ngbse.ledger import Ledger
    ledger = Ledger.create("out/run.sqlite")
    # pass ledger=ledger to ngbse.engine.investigate(...)
    snapshot = ledger.read()

`run_started` establishes the question, declared scope and attempt budget. Sources identify a publisher, reference, declared origin and source kind. Attempt start is committed before the collector is called; observation and finish are one transaction. A process interruption can leave an explicitly pending attempt. Reopening does not silently re-run it. The current temporal experiment requires an empty journal. General resumption and reconciliation of interrupted calls are future work.

Claims, hypotheses, observations, claim relations, gaps, gap assessments and seed proposals are separate records. Generated and unverified observations cannot be linked as supporting or contradicting evidence. Fixture observations cannot do so in a non-fixture run. These rules restrict the recorded relation, not the epistemic accuracy of the input. A user or external source label is a declaration, not authentication. Relations are not automatically verified conclusions. A gap assessment is recorded with its stated reason and referenced observations. A seed proposes research but grants no Shadowseed authority or new permission. The temporal experiment records a comparison as an inference based on unverified supplied observations. It leaves the exact change time open.

Each event contains a sequence, UTC recording time, payload, preceding digest and SHA-256 digest. The separate observation fingerprint identifies a recorded field/locator/version, not original file bytes. Declared origin groups are exposed separately from unknown origins; they are not counts of independent evidence. Mirror aliases can be declared as the same origin. Actual source lineage verification and artifact hashing belong to future adapters. Repeated records and counterevidence remain inspectable.

SQLite serializes writers with BEGIN IMMEDIATE; each batch is transactional. Repeating an event ID and identical payload is idempotent, conflicting reuse is rejected. Optional expected_head rejects stale writers. Reading and writing replay and verify the whole chain. Ordinary SQL updates/deletes are blocked by triggers; an independently retained checkpoint can detect truncation or changed history. Keep checkpoints outside the journal's writable storage; a hash chain alone cannot authenticate a source or defend against a writer who can replace the whole history and its checkpoint. No external witness service, tamper-proof storage, crash-recovery proof, encrypted storage, multi-tenant authorization or scalable event indexing is claimed.

Do not store secrets, private logs, unnecessary personal data or raw provider errors in payloads. The ledger does not attempt to automatically sanitize arbitrary research content. Local databases should remain ignored and access restricted. Production deployment requires an explicit data retention and access policy.

Tests: replay after reopen, duplicate event retry, conflicting event ID, rollback, stale head, concurrent local writers, ordinary mutation rejection, corrupted events, checkpoint truncation, provenance grouping, counterevidence, source-kind boundaries, pending/failed attempts, budget and actual callback ordering. Tests use synthetic data and do not authenticate external evidence.
