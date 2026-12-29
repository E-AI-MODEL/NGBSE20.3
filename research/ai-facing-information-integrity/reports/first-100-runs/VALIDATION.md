# Evidence reconciliation and report validation

**Cutoff:** `13116a92947bf4338a8fb15acf9de194746b3052` (run 100 closed, no active lease at that snapshot). This document records checks on the retrospective report, not a new experiment, a new broad sample or an independent formal finding review.

## 1. Input identity and reconciliation

- The owner-restricted authoritative run-100 checkpoint was read back; its manifest, declared run number and all member byte lengths and SHA-256 values matched. No private identifier or raw content is exported.
- It contains 101 sequential record IDs 0–100; there are no duplicated or missing run IDs. Run 0 is setup and excluded from the count of 100 completed runs.
- The frozen historical `RUN_LOG.jsonl` contains 34 records (0–33); each exactly matches the corresponding private cumulative record. The minimized `PUBLIC_RUN_LOG.jsonl` has 67 records (34–100). Shared numeric fields in the public and private records agree where reported.
- The historical `OBSERVATIONS.jsonl` contains 65 records through run 34. In runs 5, 6 and 7 one observation each was registered before the incremental log field became consistent; these three are recovered using the actual registry. Continuation contributes 31. This gives 96, not the 93 obtained by blindly summing the incremental log field.
- The 54 historical hypotheses plus one new continuation candidate reconcile to 55. Setup accounts for three candidates; the main interval adds 52.
- Targeted increments reconcile to 25 host units and 30 representations. Controlled model run increments reconcile to 84 (40 initial registered factorial plus 44 source-based). Calibration and deterministic controls remain separate. Broad domain and formal promotion increments are zero.
- Nineteen recorded complete repeat panels reconcile to one in run 29 and 18 in runs 35–100. The full-series maturation target is not met.

The exact public evidence filenames and SHA-256 values are in [metrics.json](metrics.json). [Run-index CSV](run-index.csv) contains only allowlisted aggregate fields. Null operation fields in the JSON/blank CSV entries indicate that the corresponding metric was not explicitly logged, not a measured zero. The public continuation's 166 recorded requests and 142 logged successful receipts are restricted to 65 records with those explicit fields; they are not a full-period request total.

## 2. Figure provenance

| Figure | Data/protocol | Reproduction / check |
|---|---|---|
| 1 — Progress | Public historic registry and continuation, cutoff state | Cumulative run-index rows; separate scales and endpoints |
| 2 — Evidence chain | Research plan, experiment protocol, trace adapter | Conceptual diagram, no measured durations or unobserved effect |
| 3 — Archive integrity | Run 4 unit audit, run 8 paired comparison | Verify 87/87, 26/37, 26/36; paired categories sum to 26 |
| 4 — Neutral markers | Run 26 aggregate | 87 short and 25 full text denominators; file category overlap explicit |
| 5 — Retrieval and citations | Run 16 source-based comparison | 0/2, 1/2, 2/2; citation support separately reported |
| 6 — Controlled context | Run 4 registered factorial results | 16 and 24 partition 40; 12+4 and 22+2 within conditions |
| 7 — Heading normalization | Runs 69, 70, 72 public aggregate summaries | Same six pairs, 64/65 heading totals, 10→63 exact matches |
| 8 — External metadata | Runs 34 and 47 | Two distinctly dated cohorts, each partition reconciles to 239 or 500 |
| 9 — Repeat/receipt coverage | Public continuation | 18+6=24 attempts; 142+24=166 logged receipt outcomes |

Vector graphics are generated locally using only the minimized data and reviewed fixed numeric annotations. No simulated data, decorative AI-generated images or raw publisher content are used. The figures contain accessible titles, descriptions, labels and differing fills; counts shown as proportions have their own denominators. All nine were rendered as raster previews via Inkscape and visually inspected at report scale; a collision in the initial progress plot was corrected and the revised plot rendered again. Source SVGs remain the canonical illustration files.

## 3. Reproduce independently

From the full checkout, run:

```bash
python research/ai-facing-information-integrity/reports/first-100-runs/generate_figures.py
python research/ai-facing-information-integrity/reports/first-100-runs/verify_report.py .
```

The second command checks the 101 sequential CSV records, all numeric totals, period sums, missing-operation-field coverage, SVG reproducibility and XML safety, the run-guide row population and relative links. With a checkout it reads the six immutable source files directly from Git at the report cutoff, verifies their SHA-256 values and reconciles every public run row and state totals. It requires no network and no private source files.

The previous full-engine validation recorded 477 passed, six skipped out of 483 cases. Run 100's targeted suite recorded 95 passed and five skipped out of 100 cases. These are historical validation statuses, not independent evidence of correctness for every claim in this report. Report-local checks are additional to them, and no engine code is modified by this report.

## 4. Limits of this audit

This is a reconciliation of the published aggregate research record against the authoritative checkpoint and selected source-specific evidence already registered. It is not a fresh reproduction of every original capture or 84 model responses, independent blinded review, renewed web crawl, or verification of third-party production outcomes. The prose preserves the denoted populations and negative evidence rather than treating missingness or unpromoted candidates as confirmed findings. Formal promotion remains governed by the existing research protocol. No changes were made to historical logs, scope, state counters or formal finding register.
