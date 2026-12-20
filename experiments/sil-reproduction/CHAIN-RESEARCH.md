# Chain-wide replication programme

Run chain-reproduce.py for an offline integrity and coverage inventory. This is not a new source reproduction. Preserve the evidence register unchanged; new observations belong in separately dated records with source identity, hashes, method, result and limitations.

| Case | Next experiment | Required evidence |
|---|---|---|
| SIL-001 | Replay all preserved snapshots and five importer policies | Full pinned inputs and per-snapshot state |
| SIL-002 | Compare original instructions and test applicability and recovery in an isolated authorized lab | Original documents, update prerequisites, restart and verification logs |
| SIL-003/004 | Reconcile affected and fixed versions | Tagged code, advisory revisions, boundary tests |
| SIL-005/006 | Trace fix and release delivery | Upstream and downstream commits, release logs, package availability |
| SIL-007/008 | Replay scanner revisions separately | Pinned scanner and database versions, matching asset fixture, results |
| SIL-009/STUDY-001 | Recompute severity and compare revision histories | Original vectors, provider versions, inclusion criteria |
| SIL-010 | Re-run original parser and all three consumer variants | Historical fixtures, pinned code, policy outcomes |
| SIL-011 | Reproduce feeder failure and recovery | Database freshness, feed versions, ingestion logs |
| SIL-012/013 | Reproduce suppression and finding lifecycle | Pinned applications, fixture identities, before/after state |
| TRACE-001 | Compare shared-origin routes without multiplying independent evidence | Source lineage and distinct consumer outcomes |

For every experiment record observed source change, transformation, consumer state, policy decision, executed action and verified system state separately. Unknown stages remain unknown. Compare full refresh and correction paths, retain negative results and distinguish synthetic tests from production observations. No stage-wide validation follows from a single case. Independent replication requires an independent operator and documented inputs.

Discovery, reporting, local risk assessment, decision and execution are explicit coverage gaps in the current chain register. Prioritize direct evidence for these functions, including feedback and reassessment after correction. Do not execute historical remediation commands on production systems.

The current offline script checks the register hash, inventories 15 entries and 17 nodes, and recalculates the recorded EPSS threshold crossing. It does not rerun the original parser or validate the IIS originals. CI and source reproduction remain pending.
