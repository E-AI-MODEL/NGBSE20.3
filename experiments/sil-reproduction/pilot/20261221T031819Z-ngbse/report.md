# SIL run 20261221T031819Z-ngbse

**In short.** 6 new finding(s) with a completed downstream check, 2 candidate(s) with a check still missing, and 1 repeat(s) of findings reported by an earlier run. None is established information loss: each is a recorded difference between two dated versions of a public record. No decision, action or security outcome was observed. The pipeline reviewed its own output; nobody validated it independently.

| | |
|---|---|
| Arm | ngbse |
| Window | 21 Nov 2026 03:18 UTC to 21 Dec 2026 03:18 UTC (priority from 14 Dec 2026 03:18 UTC) |
| Stopped | round budget after 4 round(s); 92/160 actions, 112/260 requests, 268 s |
| Requests by host | api.first.org observed 2, api.github.com observed 44/rate_limited 1, api.osv.dev no_result 8/observed 1, cveawg.mitre.org observed 10, raw.githubusercontent.com observed 22, services.nvd.nist.gov observed 22 |
| Carried from | 20261220T223522Z-ngbse |

## How to verify this run

1. Integrity: `python experiments/sil-reproduction/sil_verify.py <run-dir>` replays the append-only journal, checks that its head equals `result.json`, re-hashes every capture and recomputes every finding below from the captured bytes. It also re-renders this report and compares it byte for byte.
2. Per finding: the commit link and the two raw file URLs show the same change on GitHub; the SHA-256 values identify the exact bytes this run read (files in `captures/`).
3. Provenance: `result.json` traces each observation to its attempt, gap, seed and discovering search (`provenance`).

## New findings

### 1. GHSA-23r2-6gqr-3m38 — record changed 21 Dec 2026 00:35 UTC

`SIL-20261221T031819Z-001` · GitHub Advisory Database · commit `bfa910f6e2` → `71fa0aee41` · published 15 Aug 2026 06:32 UTC

What changed (recomputed from the two captured file versions):

- **References**: added 1: `WEB https://git.kernel.org/stable/c/b13bc8de5d47591a16cfa0c100a7e7f6df638ab8`

Downstream check: 1 downstream copies already carry the new values.
Level: observed difference between two recorded versions (not established loss). Change type: linkage. Freshness: within the last 7 days.

Verify:

- Commit: https://github.com/github/advisory-database/commit/71fa0aee419834ba9454b33b59d9769fa65e9b75
- Before: https://raw.githubusercontent.com/github/advisory-database/bfa910f6e2479f7c1914ae5e85c9ebfb609a3b94/advisories/unreviewed/2026/08/GHSA-23r2-6gqr-3m38/GHSA-23r2-6gqr-3m38.json (captured, SHA-256 `3cb5ed028b32303aa856b34fb7f63346494c00c89d34f42c7c88284c5b436d61`)
- After: https://raw.githubusercontent.com/github/advisory-database/71fa0aee419834ba9454b33b59d9769fa65e9b75/advisories/unreviewed/2026/08/GHSA-23r2-6gqr-3m38/GHSA-23r2-6gqr-3m38.json (captured, SHA-256 `c9970fd45c42c3eac32c5bd8c79b59db956c05d59b2a13e362c5846f7579f4cf`)
- Check against the captured bytes: every field in the pipeline's change list is present in the recomputed difference.

Not established: Commit time is when the repository recorded the change, not when the publisher decided it; The reason for the revision is not established unless a documented change record was found; No local decision, executed action or verified security outcome was observed.

### 2. GHSA-28cj-v8rj-mq63 — record changed 21 Dec 2026 00:35 UTC

`SIL-20261221T031819Z-002` · GitHub Advisory Database · commit `0b8aacbdd9` → `71fa0aee41` · published 27 Aug 2026 06:31 UTC

What changed (recomputed from the two captured file versions):

- **References**: added 1: `WEB https://git.kernel.org/stable/c/a5bc3cb2266b546c30e1cb62bb07016024330cdf`

Downstream check: 1 downstream copies already carry the new values.
Level: observed difference between two recorded versions (not established loss). Change type: linkage. Freshness: within the last 7 days.

Verify:

- Commit: https://github.com/github/advisory-database/commit/71fa0aee419834ba9454b33b59d9769fa65e9b75
- Before: https://raw.githubusercontent.com/github/advisory-database/0b8aacbdd9d3b9b15b54257389a20f4607933033/advisories/unreviewed/2026/08/GHSA-28cj-v8rj-mq63/GHSA-28cj-v8rj-mq63.json (captured, SHA-256 `84d4bdcd6c7e1deb3f214d42ae8d8edcef2a48b335e33c18e618aef5c8965215`)
- After: https://raw.githubusercontent.com/github/advisory-database/71fa0aee419834ba9454b33b59d9769fa65e9b75/advisories/unreviewed/2026/08/GHSA-28cj-v8rj-mq63/GHSA-28cj-v8rj-mq63.json (captured, SHA-256 `da96839f21235c1168785c131892da824f90950ad98e5d219abb858d80f8868a`)
- Check against the captured bytes: every field in the pipeline's change list is present in the recomputed difference.

Not established: Commit time is when the repository recorded the change, not when the publisher decided it; The reason for the revision is not established unless a documented change record was found; No local decision, executed action or verified security outcome was observed.

### 3. GHSA-3494-mfxc-798j — record changed 21 Dec 2026 00:35 UTC

`SIL-20261221T031819Z-003` · GitHub Advisory Database · commit `30dd725ed9` → `71fa0aee41` · published 27 Aug 2026 06:31 UTC

What changed (recomputed from the two captured file versions):

- **References**: added 1: `WEB https://git.kernel.org/stable/c/48cd9ebe7f02d34f59cd4189d3ff14f867526539`

Downstream check: 1 downstream copies already carry the new values.
Level: observed difference between two recorded versions (not established loss). Change type: linkage. Freshness: within the last 7 days.

Verify:

- Commit: https://github.com/github/advisory-database/commit/71fa0aee419834ba9454b33b59d9769fa65e9b75
- Before: https://raw.githubusercontent.com/github/advisory-database/30dd725ed991de0747ffadbe4f5585190ce56a34/advisories/unreviewed/2026/08/GHSA-3494-mfxc-798j/GHSA-3494-mfxc-798j.json (captured, SHA-256 `180194740e4c00ecefc1a48d7d10dee681f0f67245239f6de5b3e6138f87b0a8`)
- After: https://raw.githubusercontent.com/github/advisory-database/71fa0aee419834ba9454b33b59d9769fa65e9b75/advisories/unreviewed/2026/08/GHSA-3494-mfxc-798j/GHSA-3494-mfxc-798j.json (captured, SHA-256 `43c7aa4262688a7fc384c966406a053f9c0218e38129e417eaf79916577d3860`)
- Check against the captured bytes: every field in the pipeline's change list is present in the recomputed difference.

Not established: Commit time is when the repository recorded the change, not when the publisher decided it; The reason for the revision is not established unless a documented change record was found; No local decision, executed action or verified security outcome was observed.

### 4. GHSA-ppqm-p5h9-4x92 — record changed 21 Dec 2026 00:35 UTC

`SIL-20261221T031819Z-006` · GitHub Advisory Database · commit `0b8aacbdd9` → `71fa0aee41` · published 27 Aug 2026 06:31 UTC

What changed (recomputed from the two captured file versions):

- **References**: added 1: `WEB https://git.kernel.org/stable/c/1677734092f99011f0db424095c4920bfa3ecd9d`

Downstream check: 1 downstream copies already carry the new values.
Level: observed difference between two recorded versions (not established loss). Change type: linkage. Freshness: within the last 7 days.

Verify:

- Commit: https://github.com/github/advisory-database/commit/71fa0aee419834ba9454b33b59d9769fa65e9b75
- Before: https://raw.githubusercontent.com/github/advisory-database/0b8aacbdd9d3b9b15b54257389a20f4607933033/advisories/unreviewed/2026/08/GHSA-ppqm-p5h9-4x92/GHSA-ppqm-p5h9-4x92.json (captured, SHA-256 `16b44d7dc5b61089697a5e4dc72ee0de8d92cbd2281dacb191e9121854ab61f7`)
- After: https://raw.githubusercontent.com/github/advisory-database/71fa0aee419834ba9454b33b59d9769fa65e9b75/advisories/unreviewed/2026/08/GHSA-ppqm-p5h9-4x92/GHSA-ppqm-p5h9-4x92.json (captured, SHA-256 `dd5a0ac7470f17c0d1b2dbb9071a4b11c01cfc903d8a10fc59503ba9fd22aa2c`)
- Check against the captured bytes: every field in the pipeline's change list is present in the recomputed difference.

Not established: Commit time is when the repository recorded the change, not when the publisher decided it; The reason for the revision is not established unless a documented change record was found; No local decision, executed action or verified security outcome was observed.

### 5. GHSA-r6m9-5pwq-jfm2 — record changed 21 Dec 2026 00:35 UTC

`SIL-20261221T031819Z-008` · GitHub Advisory Database · commit `24c96a6664` → `71fa0aee41` · published 15 Aug 2026 06:32 UTC

What changed (recomputed from the two captured file versions):

- **References**: added 1: `WEB https://git.kernel.org/stable/c/c572c8b4191a276f5d5fe1ee04608ccf514634a0`

Downstream check: 1 downstream copies already carry the new values.
Level: observed difference between two recorded versions (not established loss). Change type: linkage. Freshness: within the last 7 days.

Verify:

- Commit: https://github.com/github/advisory-database/commit/71fa0aee419834ba9454b33b59d9769fa65e9b75
- Before: https://raw.githubusercontent.com/github/advisory-database/24c96a666454e3795ad5958231a109328c0d1ae5/advisories/unreviewed/2026/08/GHSA-r6m9-5pwq-jfm2/GHSA-r6m9-5pwq-jfm2.json (captured, SHA-256 `dabe63114980116aa693c8505725bbc7ecc7d6bb2929363a94257088105ec6f9`)
- After: https://raw.githubusercontent.com/github/advisory-database/71fa0aee419834ba9454b33b59d9769fa65e9b75/advisories/unreviewed/2026/08/GHSA-r6m9-5pwq-jfm2/GHSA-r6m9-5pwq-jfm2.json (captured, SHA-256 `a0e9a22d3920b3f1f26a5ce4b9de6fa065e541900e302dc4bdc73b274352d9bf`)
- Check against the captured bytes: every field in the pipeline's change list is present in the recomputed difference.

Not established: Commit time is when the repository recorded the change, not when the publisher decided it; The reason for the revision is not established unless a documented change record was found; No local decision, executed action or verified security outcome was observed.

### 6. GHSA-xrxg-rjqm-5pr4 — record changed 21 Dec 2026 00:35 UTC

`SIL-20261221T031819Z-009` · GitHub Advisory Database · commit `baa7871390` → `71fa0aee41` · published 15 Aug 2026 06:32 UTC

What changed (recomputed from the two captured file versions):

- **References**: added 1: `WEB https://git.kernel.org/stable/c/08ff62321ff6a999cfb0ef22dfef91b1933790f5`

Downstream check: 1 downstream copies already carry the new values.
Level: observed difference between two recorded versions (not established loss). Change type: linkage. Freshness: within the last 7 days.

Verify:

- Commit: https://github.com/github/advisory-database/commit/71fa0aee419834ba9454b33b59d9769fa65e9b75
- Before: https://raw.githubusercontent.com/github/advisory-database/baa787139062dbc7395ef734e0fb297bd7204bb8/advisories/unreviewed/2026/08/GHSA-xrxg-rjqm-5pr4/GHSA-xrxg-rjqm-5pr4.json (captured, SHA-256 `325f70dc40f980d1d79f5830f42191ad0ebaf80046692776cca5f4752b5f255d`)
- After: https://raw.githubusercontent.com/github/advisory-database/71fa0aee419834ba9454b33b59d9769fa65e9b75/advisories/unreviewed/2026/08/GHSA-xrxg-rjqm-5pr4/GHSA-xrxg-rjqm-5pr4.json (captured, SHA-256 `94b2ba1584fae631109a87e6ecbec5c834cedf6e63c392bc24ec185b923cf753`)
- Check against the captured bytes: every field in the pipeline's change list is present in the recomputed difference.

Not established: Commit time is when the repository recorded the change, not when the publisher decided it; The reason for the revision is not established unless a documented change record was found; No local decision, executed action or verified security outcome was observed.

## Candidates (a check is missing)

### 1. GHSA-9v5w-7xmr-346p — record changed 21 Dec 2026 00:35 UTC

`SIL-20261221T031819Z-004` · GitHub Advisory Database · commit `938228bfd5` → `71fa0aee41` · published 22 Aug 2026 18:30 UTC

What changed (recomputed from the two captured file versions):

- **References**: added 1: `WEB https://git.kernel.org/stable/c/4a3f0b22d94748eab3e1b41a17e2c8bf4ae3079f`

Downstream check: none completed in this run.
Level: observed difference between two recorded versions (not established loss). Change type: linkage. Freshness: within the last 7 days.

Verify:

- Commit: https://github.com/github/advisory-database/commit/71fa0aee419834ba9454b33b59d9769fa65e9b75
- Before: https://raw.githubusercontent.com/github/advisory-database/938228bfd59dc20a19c8b500af972d47a529c8ce/advisories/unreviewed/2026/08/GHSA-9v5w-7xmr-346p/GHSA-9v5w-7xmr-346p.json (captured, SHA-256 `4c38f95faf9cb6374f700facb40fabae6bcb7fe32019b04f7973f108350a802a`)
- After: https://raw.githubusercontent.com/github/advisory-database/71fa0aee419834ba9454b33b59d9769fa65e9b75/advisories/unreviewed/2026/08/GHSA-9v5w-7xmr-346p/GHSA-9v5w-7xmr-346p.json (captured, SHA-256 `3228e01567d7c6fef1934ac857a742c33cb3ffcf85578be6f6dca95c1f055e87`)
- Check against the captured bytes: every field in the pipeline's change list is present in the recomputed difference.

Not established: Commit time is when the repository recorded the change, not when the publisher decided it; The reason for the revision is not established unless a documented change record was found; No local decision, executed action or verified security outcome was observed.

### 2. GHSA-g887-j6m8-c6gc — record changed 21 Dec 2026 00:35 UTC

`SIL-20261221T031819Z-005` · GitHub Advisory Database · commit `938228bfd5` → `71fa0aee41` · published 22 Aug 2026 18:30 UTC

What changed (recomputed from the two captured file versions):

- **References**: added 1: `WEB https://git.kernel.org/stable/c/e7cdbfc54e56be4175ecc921c49f295faf8fb325`

Downstream check: none completed in this run.
Level: observed difference between two recorded versions (not established loss). Change type: linkage. Freshness: within the last 7 days.

Verify:

- Commit: https://github.com/github/advisory-database/commit/71fa0aee419834ba9454b33b59d9769fa65e9b75
- Before: https://raw.githubusercontent.com/github/advisory-database/938228bfd59dc20a19c8b500af972d47a529c8ce/advisories/unreviewed/2026/08/GHSA-g887-j6m8-c6gc/GHSA-g887-j6m8-c6gc.json (captured, SHA-256 `1107c2863b119e45b863c48736e4ef0c084b49eee632655efc5da1f1c58d5c0f`)
- After: https://raw.githubusercontent.com/github/advisory-database/71fa0aee419834ba9454b33b59d9769fa65e9b75/advisories/unreviewed/2026/08/GHSA-g887-j6m8-c6gc/GHSA-g887-j6m8-c6gc.json (captured, SHA-256 `358abba2356f56a3938da17b86b27b54225f39e05c8aeb2e686e9fd167b53fbf`)
- Check against the captured bytes: every field in the pipeline's change list is present in the recomputed difference.

Not established: Commit time is when the repository recorded the change, not when the publisher decided it; The reason for the revision is not established unless a documented change record was found; No local decision, executed action or verified security outcome was observed.

## Seen in an earlier run

- GHSA-q92j-grw3-h492: same change as `SIL-20261220T223522Z-010` in run 20261220T223522Z-ngbse (now new current findings)

## Dossier findings re-checked

| Case | Statement | Result | Captured bytes |
|---|---|---|---|
| SIL-004 | Apache's security page names 2.12.3 as the Java 7 fixed version for CVE-2021-45046 | confirmed | `a5d4c7d73df97da2` |
| SIL-009 | GitHub unreviewed advisory carries a LOW label beside an older 9.8 CVSS vector | confirmed | `b04c5ccbfedd2466` |
| SIL-004 | The reviewed GitHub advisory identifies 2.12.2 as the Java 7 fixed release for CVE-2021-45046 | confirmed | `2784ac1b4bc85b13` |
| SIL-010 | EPSS rose from 0.02099 to 0.70288; the PR #19 fixtures carry these values without original observation dates | confirmed | `46f6844a131ae4ad, b30d0aa92fd3b2de` |
| SIL-003 | NVD lists Armeria versions before 1.13.4 without a lower bound | confirmed | `0099a10ac51498b9` |
| SIL-004 | NVD identifies 2.12.2 as a fixed-release boundary for CVE-2021-45046 | confirmed | `ca029e335b831ca3` |
| SIL-007 | NVD recorded a CPE configuration change for CVE-2026-7210 on 27 July 2026 at 17:35:08.880 UTC | confirmed | `db7447c6563aec57` |

## What did not work or was not reached

- relation claim cap: 508 (e.g. benggri/cve-monitoring issue #33 (created 2026-12-19T02:54:15+00:00) names CVE-2026-57117. Whether benggri/cve-monitorin… (200 characters))
- history cap: 47 (e.g. Modified in the repository; not examined (cap))
- skipped rate limited: 14 (e.g. api.github.com rate limited earlier in this run; lookup not attempted)
- provider not configured: 2 (e.g. EXA_API_KEY not set; web discovery beyond GitHub was not attempted)

## Limitations

- Self-review only: the same pipeline proposed, gated and reviewed these items; no independent validation.
- Publisher representations are recorded as served; authenticity and correctness are not verified.
- No local decision, executed action or verified security outcome was observed for any item.
- Search results and model output are leads, not evidence; only retrieved original bytes are cited.
- api.github.com: {'observed': 44, 'rate_limited': 1}
- api.osv.dev: {'no_result': 8, 'observed': 1}
- BALLM: not_configured (ANTHROPIC_API_KEY not set; no proposals were generated and none were substituted)

## Also recorded (full lists in result.json)

- Open questions carried to the next run: 78
- Parties mentioned with an identifier (mentions, not dependencies): 40
- SIL model change candidates: 1
- Stale results rejected by the freshness rule: 0
- Executed tasks: 87

Recomputation from captured bytes: 8 of 8 revision findings confirmed.
