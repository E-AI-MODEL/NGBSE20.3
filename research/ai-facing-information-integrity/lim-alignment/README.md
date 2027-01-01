# LIM · research focus monitor

[![LIM research focus](public/focus-badge.svg)](public/CURRENT.md)

**Purpose.** Check that the NGBSE AI-facing information integrity research is still prioritizing artifact presence and the neutral analysis of instruction-like text in qualified AI-facing files, including controlled effects only on authorized environments. File drift and goal alignment are separate. The compact focus badge comes from actual LIM v0.6.0 required-criterion evaluation, not a heuristic percentage or a general research-quality score. Click it for the exact run, measured fields, advisory throughput and source.

## What the badge measures

| Required criterion | Definition |
|---|---|
| Primary scope | Reviewed public report identifies artifact-presence detection, AI-facing text risk analysis, authorized controlled effect work, or mixed core work as its primary stage. Generic source-structure work or support-only is unmet; an unreadable or unclear report is unknown. |
| Core work done | At least one real artifact-presence record from the approved index, one qualified AI-facing text screened, or one authorized controlled effect run is reported. Zero of all three is unmet; unavailable counts remain unknown. |

Two advisory criteria display presence and risk-text throughput separately. Neither substitutes for the required focus checks. Different measurement units are not added into a fictitious score. The focus status does not establish a successful inference, actual AI impact, maliciousness, representative prevalence, or tool runtime correctness. The input is a reviewed projection of the public closed-run report, not a new independent observation. Read the underlying report if you disagree with the recorded classification.

The first record is a retrospective assessment of exact run 170, not a claim that the badge existed at that time. The badge reports 0/2 required criteria met for this documented scope while preserving the valuable structural work. Subsequent runs get a separately versioned input. A badge showing an older run is a historical snapshot, not an always-current signal.

## Reproduce / refresh

Use the exact published LIM **v0.6.0** commit `5ded5ccab9ef3e8c61b66eee2d76613f8604170f` and a research-branch checkout with the pinned public run commits available locally. No network is used by the renderer.

```sh
python render.py --repo /path/to/ngbse-research-checkout \
  --lim /path/to/lim-v0.6.0-checkout --out public
python -m unittest -q test_monitor
```

- The run closure supplies explicit observed aggregate counters and a scope category. Only the matching public summary and closed log record are read. The capture's SHA-256 binds exact summary bytes. `null` means unknown. Do not invent a zero for missing data.
- `render.py` validates input shape, digest, closed log, exact LIM commit, and internally consistent projected fields, then executes LIM's real CLI capture/report/verify in a temporary private directory. It publishes only the compact aggregate, badge and human-readable report. The temporary ledger and full private LIM report are not committed. Replaying a historical run creates a new local capture timestamp, but not a new research observation.
- `observations/run-*.json` contains the reviewed public projections, their source commit and hashes; `public/CURRENT.md` links the exact latest reviewed run.
- `public/drift-badge.svg` is the unmodified LIM-generated drift badge, distinct from the compact alignment badge on the branch README. The latter is a presentation of LIM's actual required alignment counts. A changed field is not automatically an error.
- In a scheduled research run, generate/update only after its exclusive lease is closed and public source bytes have been verified, with conditional branch updates and no edits to main, research evidence state, previous logs or private checkpoints. If the current run is not yet resolved, leave the prior badge as a labelled historical snapshot; never replace unknown with green.

This mechanism flags a mismatch with reviewed explicit goals. It cannot infer an unstated objective or detect omissions that the run record itself conceals. It would have highlighted the documented shift in run 170, but is not a guarantee of detecting every kind of alignment drift.
