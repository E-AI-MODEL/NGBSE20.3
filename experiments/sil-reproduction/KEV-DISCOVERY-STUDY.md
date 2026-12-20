# CISA KEV discovery trajectory

Source: immutable SIL evidence register, discovery_history DH01–DH06, SIL-001 provenance and gap_note. This is a retrospective reconstruction, not a preregistered comparative trial.

| Step | Recorded development | Evidence boundary |
|---|---|---|
| DH01 | Original NGBSE comparison surfaced a changed ransomware classification for NemesIIS | Prior conversation account; exact original retrieval trail missing |
| DH02 | Expanded from new IDs to edits of existing records and adjacent snapshots | Prior account; original manifest unavailable |
| DH03 | Seven pinned snapshots; same-count field change | Modeled consumer delay, not actual decision |
| DH04 | 42 JSON snapshots, 44 CSV/JSON pairs, five importer policies | Retrospective mirror reconstruction; overlapping seven-snapshot subset |
| DH05 | Public archives, dashboards, refresh logs and deployments | Shared source, no measured decision effect |
| DH06 | VulnRadar data refreshed while existing issues retained earlier due date | No demonstrated human reliance or missed deadline |

Do not conflate DH01 with the December 8 example. Preserve catalog, mirror, import and decision times separately. Recover original conversation/tool traces and exact inputs before attributing discovery to a specific NGBSE mechanism.

## Research question

Did retaining and revisiting an unexpected observation produce later-relevant questions that ordinary research notes would not have produced under the same budget?

Reconstruct each transition with prior question, unexpected observation, candidate gap, next question, source selection, actual result, rejected alternatives and cost. Mark unavailable fields unknown. Retain the successful trajectory as a positive historical case, not as proof of method superiority.

## Prospective test

Freeze a new KEV snapshot window and an equal-budget ordinary-notes control before either arm sees results. Separate proposer, deterministic gatekeeper and evaluator. Both arms receive identical starting data and access. Record later-relevant questions, executed searches, changed decisions, false leads, review effort and nulls. Use the existing ledger and seed planner; BALLM suggestions remain review-only. Assess whether the method discovers new classes of discrepancy rather than merely repeating the known ransomware or due-date examples.

Counterexamples: unchanged fields, legitimate source revisions, consumers that refresh correctly, historical alerts intentionally immutable, shared-origin copies, and discrepancies without operational consequences. No invented aggregate score. No claim of independent replication or comparative advantage from the retrospective case alone.

## Reproducibility status (checked 20 December 2026)

| Part | Status | Evidence |
|---|---|---|
| DH01 NemesIIS reclassification | Retrospective account only | No original retrieval trail; whether an NGBSE gap mechanism caused the observation is not established |
| DH02 expansion to existing-record edits | Retrospective account only | Original manifest missing |
| DH03 seven pinned snapshots, same-count field change | Reproduced author-side | `kev-reproduce.py` runs in the regular test suite (`test_sil_kev_reproduction.py`): live pinned mirror commits, exact transitions (8→11, 11→15 December reclassifications, 17→18 December removals) |
| DH04–DH06 mirror reconstruction, archives, VulnRadar | Reconstruction recorded in the register | Not re-executed here |

What the discovery taught the method: the decisive observation was a change in an existing record that count-based and new-identifier-only reading cannot see. The pipeline turns this into a general route that does not depend on CISA. For any record with a version history (currently GitHub advisories via the advisory-database git history), a native two-version expectation forces retrieval of the previous version, and the gap engine flags changed fields. The change then drives lookups in downstream representations and searches for downstream mentions. KEV is not among the default routes.
