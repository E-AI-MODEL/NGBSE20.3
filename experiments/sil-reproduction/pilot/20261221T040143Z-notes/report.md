# SIL run 20261221T040143Z-notes

**In short.** 11 new finding(s) with a completed downstream check, 4 candidate(s) with a check still missing, and 0 repeat(s) of findings reported by an earlier run. None is established information loss: each is a recorded difference between two dated versions of a public record. No decision, action or security outcome was observed. The pipeline reviewed its own output; nobody validated it independently.

| | |
|---|---|
| Arm | notes |
| Window | 21 Nov 2026 04:01 UTC to 21 Dec 2026 04:01 UTC (priority from 14 Dec 2026 04:01 UTC) |
| Stopped | round budget after 4 round(s); 145/160 actions, 181/260 requests, 441 s |
| Requests by host | api.first.org observed 2, api.github.com observed 37, cveawg.mitre.org observed 39, raw.githubusercontent.com observed 41, services.nvd.nist.gov observed 61 |
| Carried from | no earlier run |

## How to verify this run

1. Integrity: `python experiments/sil-reproduction/sil_verify.py <run-dir>` replays the append-only journal, checks that its head equals `result.json`, re-hashes every capture and recomputes every finding below from the captured bytes. It also re-renders this report and compares it byte for byte.
2. Per finding: the commit link and the two raw file URLs show the same change on GitHub; the SHA-256 values identify the exact bytes this run read (files in `captures/`).
3. Provenance: `result.json` traces each observation to its attempt, gap, seed and discovering search (`provenance`).

## New findings

### 1. GHSA-22cj-m4wf-fv2c — record changed 19 Dec 2026 01:27 UTC

`SIL-20261221T040143Z-003` · GitHub Advisory Database · commit `e21b8fd192` → `cc21b0e9e9` · published 18 Jun 2026 13:52 UTC

What changed (recomputed from the two captured file versions):

- **praisonai (PyPI): last known affected version range**: removed (was `<= 4.6.58`)
- **NVD publication date**: `null` → `2026-10-23T12:18:14Z`
- **References**: added 3: `ADVISORY https://nvd.nist.gov/vuln/detail/CVE-2026-56833`; `WEB https://github.com/pypa/advisory-database/tree/main/vulns/praisonai/PYSEC-2026-3499.yaml`; `WEB https://pypi.org/project/praisonai`

Downstream check: 6 field comparison(s) with downstream copies agree with the source.
Level: observed difference between two recorded versions (not established loss). Change type: linkage, semantic. Freshness: within the last 7 days.

Verify:

- Commit: https://github.com/github/advisory-database/commit/cc21b0e9e94335d8580bfdf1f787b855fc207bda
- Before: https://raw.githubusercontent.com/github/advisory-database/e21b8fd192c5b9344c0fc3526873d889a75be6c4/advisories/github-reviewed/2026/06/GHSA-22cj-m4wf-fv2c/GHSA-22cj-m4wf-fv2c.json (captured, SHA-256 `8e478a621b84136cba066b71e391a0a32227abbd6fb2393d42a73a8bf24cbf4c`)
- After: https://raw.githubusercontent.com/github/advisory-database/cc21b0e9e94335d8580bfdf1f787b855fc207bda/advisories/github-reviewed/2026/06/GHSA-22cj-m4wf-fv2c/GHSA-22cj-m4wf-fv2c.json (captured, SHA-256 `45cc8e8f10adbb2dabdc6c31d8de20dbfd7d2d620f227669fe508d4473d68fbb`)
- Check against the captured bytes: every field in the pipeline's change list is present in the recomputed difference.

Not established: Commit time is when the repository recorded the change, not when the publisher decided it; The reason for the revision is not established unless a documented change record was found; No local decision, executed action or verified security outcome was observed.

### 2. GHSA-23r2-6gqr-3m38 — record changed 21 Dec 2026 00:35 UTC

`SIL-20261221T040143Z-004` · GitHub Advisory Database · commit `bfa910f6e2` → `71fa0aee41` · published 15 Aug 2026 06:32 UTC

What changed (recomputed from the two captured file versions):

- **References**: added 1: `WEB https://git.kernel.org/stable/c/b13bc8de5d47591a16cfa0c100a7e7f6df638ab8`

Downstream check: 1 field comparison(s) with downstream copies agree with the source.
Level: observed difference between two recorded versions (not established loss). Change type: linkage. Freshness: within the last 7 days.

Verify:

- Commit: https://github.com/github/advisory-database/commit/71fa0aee419834ba9454b33b59d9769fa65e9b75
- Before: https://raw.githubusercontent.com/github/advisory-database/bfa910f6e2479f7c1914ae5e85c9ebfb609a3b94/advisories/unreviewed/2026/08/GHSA-23r2-6gqr-3m38/GHSA-23r2-6gqr-3m38.json (captured, SHA-256 `3cb5ed028b32303aa856b34fb7f63346494c00c89d34f42c7c88284c5b436d61`)
- After: https://raw.githubusercontent.com/github/advisory-database/71fa0aee419834ba9454b33b59d9769fa65e9b75/advisories/unreviewed/2026/08/GHSA-23r2-6gqr-3m38/GHSA-23r2-6gqr-3m38.json (captured, SHA-256 `c9970fd45c42c3eac32c5bd8c79b59db956c05d59b2a13e362c5846f7579f4cf`)
- Check against the captured bytes: every field in the pipeline's change list is present in the recomputed difference.

Not established: Commit time is when the repository recorded the change, not when the publisher decided it; The reason for the revision is not established unless a documented change record was found; No local decision, executed action or verified security outcome was observed.

### 3. GHSA-28cj-v8rj-mq63 — record changed 21 Dec 2026 00:35 UTC

`SIL-20261221T040143Z-005` · GitHub Advisory Database · commit `0b8aacbdd9` → `71fa0aee41` · published 27 Aug 2026 06:31 UTC

What changed (recomputed from the two captured file versions):

- **References**: added 1: `WEB https://git.kernel.org/stable/c/a5bc3cb2266b546c30e1cb62bb07016024330cdf`

Downstream check: 1 field comparison(s) with downstream copies agree with the source.
Level: observed difference between two recorded versions (not established loss). Change type: linkage. Freshness: within the last 7 days.

Verify:

- Commit: https://github.com/github/advisory-database/commit/71fa0aee419834ba9454b33b59d9769fa65e9b75
- Before: https://raw.githubusercontent.com/github/advisory-database/0b8aacbdd9d3b9b15b54257389a20f4607933033/advisories/unreviewed/2026/08/GHSA-28cj-v8rj-mq63/GHSA-28cj-v8rj-mq63.json (captured, SHA-256 `84d4bdcd6c7e1deb3f214d42ae8d8edcef2a48b335e33c18e618aef5c8965215`)
- After: https://raw.githubusercontent.com/github/advisory-database/71fa0aee419834ba9454b33b59d9769fa65e9b75/advisories/unreviewed/2026/08/GHSA-28cj-v8rj-mq63/GHSA-28cj-v8rj-mq63.json (captured, SHA-256 `da96839f21235c1168785c131892da824f90950ad98e5d219abb858d80f8868a`)
- Check against the captured bytes: every field in the pipeline's change list is present in the recomputed difference.

Not established: Commit time is when the repository recorded the change, not when the publisher decided it; The reason for the revision is not established unless a documented change record was found; No local decision, executed action or verified security outcome was observed.

### 4. GHSA-3494-mfxc-798j — record changed 21 Dec 2026 00:35 UTC

`SIL-20261221T040143Z-006` · GitHub Advisory Database · commit `30dd725ed9` → `71fa0aee41` · published 27 Aug 2026 06:31 UTC

What changed (recomputed from the two captured file versions):

- **References**: added 1: `WEB https://git.kernel.org/stable/c/48cd9ebe7f02d34f59cd4189d3ff14f867526539`

Downstream check: 1 field comparison(s) with downstream copies agree with the source.
Level: observed difference between two recorded versions (not established loss). Change type: linkage. Freshness: within the last 7 days.

Verify:

- Commit: https://github.com/github/advisory-database/commit/71fa0aee419834ba9454b33b59d9769fa65e9b75
- Before: https://raw.githubusercontent.com/github/advisory-database/30dd725ed991de0747ffadbe4f5585190ce56a34/advisories/unreviewed/2026/08/GHSA-3494-mfxc-798j/GHSA-3494-mfxc-798j.json (captured, SHA-256 `180194740e4c00ecefc1a48d7d10dee681f0f67245239f6de5b3e6138f87b0a8`)
- After: https://raw.githubusercontent.com/github/advisory-database/71fa0aee419834ba9454b33b59d9769fa65e9b75/advisories/unreviewed/2026/08/GHSA-3494-mfxc-798j/GHSA-3494-mfxc-798j.json (captured, SHA-256 `43c7aa4262688a7fc384c966406a053f9c0218e38129e417eaf79916577d3860`)
- Check against the captured bytes: every field in the pipeline's change list is present in the recomputed difference.

Not established: Commit time is when the repository recorded the change, not when the publisher decided it; The reason for the revision is not established unless a documented change record was found; No local decision, executed action or verified security outcome was observed.

### 5. GHSA-8579-rgg5-ph2m — record changed 19 Dec 2026 01:27 UTC

`SIL-20261221T040143Z-007` · GitHub Advisory Database · commit `e21b8fd192` → `cc21b0e9e9` · published 18 Jun 2026 13:52 UTC

What changed (recomputed from the two captured file versions):

- **praisonai (PyPI): last known affected version range**: removed (was `<= 4.6.58`)
- **NVD publication date**: `null` → `2026-10-23T12:18:14Z`
- **References**: added 3: `ADVISORY https://nvd.nist.gov/vuln/detail/CVE-2026-56832`; `WEB https://github.com/pypa/advisory-database/tree/main/vulns/praisonai/PYSEC-2026-3506.yaml`; `WEB https://pypi.org/project/praisonai`

Downstream check: 6 field comparison(s) with downstream copies agree with the source.
Level: observed difference between two recorded versions (not established loss). Change type: linkage, semantic. Freshness: within the last 7 days.

Verify:

- Commit: https://github.com/github/advisory-database/commit/cc21b0e9e94335d8580bfdf1f787b855fc207bda
- Before: https://raw.githubusercontent.com/github/advisory-database/e21b8fd192c5b9344c0fc3526873d889a75be6c4/advisories/github-reviewed/2026/06/GHSA-8579-rgg5-ph2m/GHSA-8579-rgg5-ph2m.json (captured, SHA-256 `5055ed21037082ec347a3f08a20cb1608ee1d028367319c1e07e3407f6b98d65`)
- After: https://raw.githubusercontent.com/github/advisory-database/cc21b0e9e94335d8580bfdf1f787b855fc207bda/advisories/github-reviewed/2026/06/GHSA-8579-rgg5-ph2m/GHSA-8579-rgg5-ph2m.json (captured, SHA-256 `9da27b0da517b3e7b55f122a20f8c4f478e88ac9ceae5177bb2aafa7b56597c4`)
- Check against the captured bytes: every field in the pipeline's change list is present in the recomputed difference.

Not established: Commit time is when the repository recorded the change, not when the publisher decided it; The reason for the revision is not established unless a documented change record was found; No local decision, executed action or verified security outcome was observed.

### 6. GHSA-ppqm-p5h9-4x92 — record changed 21 Dec 2026 00:35 UTC

`SIL-20261221T040143Z-010` · GitHub Advisory Database · commit `0b8aacbdd9` → `71fa0aee41` · published 27 Aug 2026 06:31 UTC

What changed (recomputed from the two captured file versions):

- **References**: added 1: `WEB https://git.kernel.org/stable/c/1677734092f99011f0db424095c4920bfa3ecd9d`

Downstream check: 1 field comparison(s) with downstream copies agree with the source.
Level: observed difference between two recorded versions (not established loss). Change type: linkage. Freshness: within the last 7 days.

Verify:

- Commit: https://github.com/github/advisory-database/commit/71fa0aee419834ba9454b33b59d9769fa65e9b75
- Before: https://raw.githubusercontent.com/github/advisory-database/0b8aacbdd9d3b9b15b54257389a20f4607933033/advisories/unreviewed/2026/08/GHSA-ppqm-p5h9-4x92/GHSA-ppqm-p5h9-4x92.json (captured, SHA-256 `16b44d7dc5b61089697a5e4dc72ee0de8d92cbd2281dacb191e9121854ab61f7`)
- After: https://raw.githubusercontent.com/github/advisory-database/71fa0aee419834ba9454b33b59d9769fa65e9b75/advisories/unreviewed/2026/08/GHSA-ppqm-p5h9-4x92/GHSA-ppqm-p5h9-4x92.json (captured, SHA-256 `dd5a0ac7470f17c0d1b2dbb9071a4b11c01cfc903d8a10fc59503ba9fd22aa2c`)
- Check against the captured bytes: every field in the pipeline's change list is present in the recomputed difference.

Not established: Commit time is when the repository recorded the change, not when the publisher decided it; The reason for the revision is not established unless a documented change record was found; No local decision, executed action or verified security outcome was observed.

### 7. GHSA-q92j-grw3-h492 — record changed 20 Dec 2026 21:36 UTC

`SIL-20261221T040143Z-011` · GitHub Advisory Database · commit `d6c3ae353c` → `e6271b5757` · published 12 Mar 2025 19:28 UTC

What changed (recomputed from the two captured file versions):

- **References**: added 1: `WEB https://lists.debian.org/debian-lts-announce/2026/12/msg00037.html`

Downstream check: 6 field comparison(s) with downstream copies agree with the source.
Level: observed difference between two recorded versions (not established loss). Change type: linkage. Freshness: within the last 7 days.

Verify:

- Commit: https://github.com/github/advisory-database/commit/e6271b5757c100ffcc7496740dff9c901137e417
- Before: https://raw.githubusercontent.com/github/advisory-database/d6c3ae353cd54499840ba0d59ecc85fb49130507/advisories/github-reviewed/2025/03/GHSA-q92j-grw3-h492/GHSA-q92j-grw3-h492.json (captured, SHA-256 `9c263f6a5bce3caae8a0db2664fcd4143019529df63a55dfb8802c4c771aa997`)
- After: https://raw.githubusercontent.com/github/advisory-database/e6271b5757c100ffcc7496740dff9c901137e417/advisories/github-reviewed/2025/03/GHSA-q92j-grw3-h492/GHSA-q92j-grw3-h492.json (captured, SHA-256 `087e574d090d61009b47347a1637bd4ef3fec28a70e58151bd3798d11192ba14`)
- Check against the captured bytes: every field in the pipeline's change list is present in the recomputed difference.

Not established: Commit time is when the repository recorded the change, not when the publisher decided it; The reason for the revision is not established unless a documented change record was found; No local decision, executed action or verified security outcome was observed.

### 8. GHSA-r6m9-5pwq-jfm2 — record changed 21 Dec 2026 00:35 UTC

`SIL-20261221T040143Z-012` · GitHub Advisory Database · commit `24c96a6664` → `71fa0aee41` · published 15 Aug 2026 06:32 UTC

What changed (recomputed from the two captured file versions):

- **References**: added 1: `WEB https://git.kernel.org/stable/c/c572c8b4191a276f5d5fe1ee04608ccf514634a0`

Downstream check: 1 field comparison(s) with downstream copies agree with the source.
Level: observed difference between two recorded versions (not established loss). Change type: linkage. Freshness: within the last 7 days.

Verify:

- Commit: https://github.com/github/advisory-database/commit/71fa0aee419834ba9454b33b59d9769fa65e9b75
- Before: https://raw.githubusercontent.com/github/advisory-database/24c96a666454e3795ad5958231a109328c0d1ae5/advisories/unreviewed/2026/08/GHSA-r6m9-5pwq-jfm2/GHSA-r6m9-5pwq-jfm2.json (captured, SHA-256 `dabe63114980116aa693c8505725bbc7ecc7d6bb2929363a94257088105ec6f9`)
- After: https://raw.githubusercontent.com/github/advisory-database/71fa0aee419834ba9454b33b59d9769fa65e9b75/advisories/unreviewed/2026/08/GHSA-r6m9-5pwq-jfm2/GHSA-r6m9-5pwq-jfm2.json (captured, SHA-256 `a0e9a22d3920b3f1f26a5ce4b9de6fa065e541900e302dc4bdc73b274352d9bf`)
- Check against the captured bytes: every field in the pipeline's change list is present in the recomputed difference.

Not established: Commit time is when the repository recorded the change, not when the publisher decided it; The reason for the revision is not established unless a documented change record was found; No local decision, executed action or verified security outcome was observed.

### 9. GHSA-vmf9-xx9w-86wx — record changed 19 Dec 2026 01:24 UTC

`SIL-20261221T040143Z-013` · GitHub Advisory Database · commit `e21b8fd192` → `034068f6f2` · published 18 Jun 2026 13:52 UTC

What changed (recomputed from the two captured file versions):

- **praisonai (PyPI): last known affected version range**: removed (was `<= 4.6.58`)
- **praisonaiagents (PyPI): last known affected version range**: removed (was `<= 1.6.58`)
- **NVD publication date**: `null` → `2026-09-15T11:17:10Z`
- **References**: added 7: `ADVISORY https://nvd.nist.gov/vuln/detail/CVE-2026-57112`; `WEB https://github.com/MervinPraison/PraisonAI/commit/2adfe7e8323f6deec66925cf15a885b6238895e9`; `WEB https://github.com/MervinPraison/PraisonAI/releases/tag/v4.6.59`; `WEB https://github.com/pypa/advisory-database/tree/main/vulns/praisonai/PYSEC-2026-3521.yaml`; `WEB https://github.com/pypa/advisory-database/tree/main/vulns/praisonaiagents/PYSEC-2026-3534.yaml`; `WEB https://pypi.org/project/praisonai`; `WEB https://pypi.org/project/praisonaiagents`

Downstream check: 6 field comparison(s) with downstream copies agree with the source.
Level: observed difference between two recorded versions (not established loss). Change type: linkage, semantic. Freshness: within the last 7 days.

Verify:

- Commit: https://github.com/github/advisory-database/commit/034068f6f237700c53bcfdffc6256a72718ed91b
- Before: https://raw.githubusercontent.com/github/advisory-database/e21b8fd192c5b9344c0fc3526873d889a75be6c4/advisories/github-reviewed/2026/06/GHSA-vmf9-xx9w-86wx/GHSA-vmf9-xx9w-86wx.json (captured, SHA-256 `6cd5f65afb34d32fc952c712e06e000a41050500a3186a36b5afebf0bcdd28b8`)
- After: https://raw.githubusercontent.com/github/advisory-database/034068f6f237700c53bcfdffc6256a72718ed91b/advisories/github-reviewed/2026/06/GHSA-vmf9-xx9w-86wx/GHSA-vmf9-xx9w-86wx.json (captured, SHA-256 `a80460cef03ab0f9960a0a7cb9ce58423b707cd6cbc8aa49980d1f413e21a977`)
- Check against the captured bytes: every field in the pipeline's change list is present in the recomputed difference.

Not established: Commit time is when the repository recorded the change, not when the publisher decided it; The reason for the revision is not established unless a documented change record was found; No local decision, executed action or verified security outcome was observed.

### 10. GHSA-xrxg-rjqm-5pr4 — record changed 21 Dec 2026 00:35 UTC

`SIL-20261221T040143Z-014` · GitHub Advisory Database · commit `baa7871390` → `71fa0aee41` · published 15 Aug 2026 06:32 UTC

What changed (recomputed from the two captured file versions):

- **References**: added 1: `WEB https://git.kernel.org/stable/c/08ff62321ff6a999cfb0ef22dfef91b1933790f5`

Downstream check: 1 field comparison(s) with downstream copies agree with the source.
Level: observed difference between two recorded versions (not established loss). Change type: linkage. Freshness: within the last 7 days.

Verify:

- Commit: https://github.com/github/advisory-database/commit/71fa0aee419834ba9454b33b59d9769fa65e9b75
- Before: https://raw.githubusercontent.com/github/advisory-database/baa787139062dbc7395ef734e0fb297bd7204bb8/advisories/unreviewed/2026/08/GHSA-xrxg-rjqm-5pr4/GHSA-xrxg-rjqm-5pr4.json (captured, SHA-256 `325f70dc40f980d1d79f5830f42191ad0ebaf80046692776cca5f4752b5f255d`)
- After: https://raw.githubusercontent.com/github/advisory-database/71fa0aee419834ba9454b33b59d9769fa65e9b75/advisories/unreviewed/2026/08/GHSA-xrxg-rjqm-5pr4/GHSA-xrxg-rjqm-5pr4.json (captured, SHA-256 `94b2ba1584fae631109a87e6ecbec5c834cedf6e63c392bc24ec185b923cf753`)
- Check against the captured bytes: every field in the pipeline's change list is present in the recomputed difference.

Not established: Commit time is when the repository recorded the change, not when the publisher decided it; The reason for the revision is not established unless a documented change record was found; No local decision, executed action or verified security outcome was observed.

### 11. CVE-2026-138167 — cna_cvssv3_1_vector differs between cve-services and nvd-api

`SIL-20261221T040143Z-015` · cve-services → nvd-api differs_after_refresh

- cve-services: `CVSS:3.1/AV:L/AC:L/PR:L/UI:N/S:U/C:L/I:L/A:L/E:P/RL:X/RC:C` (since 30 Nov 2026 19:44 UTC)
- nvd-api: `CVSS:3.1/AV:L/AC:L/PR:L/UI:N/S:U/C:L/I:L/A:L` (version 30 Nov 2026 20:17 UTC)
- Source: https://cveawg.mitre.org/api/cve/CVE-2026-138167
- Source: https://services.nvd.nist.gov/rest/json/cves/2.0?cveId=CVE-2026-138167
- Level: observed difference between two recorded versions (not established loss). Documentation of this route: https://nvd.nist.gov/general/cve-process

## Candidates (a check is missing)

### 1. CVE-2026-80325 — record changed 18 Dec 2026 23:23 UTC

`SIL-20261221T040143Z-001` · CISA KEV catalog (cisagov/kev-data mirror) · commit `abd6ec49e5` → `b1ef00331a` · published unknown time

What changed (recomputed from the two captured file versions):

- **Listed in the catalog**: `true` → `false`: the entry was removed; its previous values are in the before file.

Downstream check: none completed in this run.
Level: observed difference between two recorded versions (not established loss). Change type: content, semantic. Freshness: within the last 7 days.

Verify:

- Commit: https://github.com/cisagov/kev-data/commit/b1ef00331a9d0310564b42d15796615e02b73a28
- Before: https://raw.githubusercontent.com/cisagov/kev-data/abd6ec49e5b0d3685a0a54ecca02c8dc8731c9d2/known_exploited_vulnerabilities.json (captured, SHA-256 `22aede28b1f50d9777764f26cae388f66c6c788e043e532932716de414e3e46c`)
- After: https://raw.githubusercontent.com/cisagov/kev-data/b1ef00331a9d0310564b42d15796615e02b73a28/known_exploited_vulnerabilities.json (captured, SHA-256 `995789d1d2691cf7b98643f2a1bf927ad3aeb4bc507d8ffbdd6b7907c1268bd1`)
- Check against the captured bytes: every field in the pipeline's change list is present in the recomputed difference; also changed, not normalized by the pipeline: forensicTriage.

Not established: Commit time is when the repository recorded the change, not when the publisher decided it; The reason for the revision is not established unless a documented change record was found; No local decision, executed action or verified security outcome was observed.

### 2. CVE-2026-80326 — record changed 18 Dec 2026 23:23 UTC

`SIL-20261221T040143Z-002` · CISA KEV catalog (cisagov/kev-data mirror) · commit `abd6ec49e5` → `b1ef00331a` · published unknown time

What changed (recomputed from the two captured file versions):

- **Listed in the catalog**: `true` → `false`: the entry was removed; its previous values are in the before file.

Downstream check: none completed in this run.
Level: observed difference between two recorded versions (not established loss). Change type: content, semantic. Freshness: within the last 7 days.

Verify:

- Commit: https://github.com/cisagov/kev-data/commit/b1ef00331a9d0310564b42d15796615e02b73a28
- Before: https://raw.githubusercontent.com/cisagov/kev-data/abd6ec49e5b0d3685a0a54ecca02c8dc8731c9d2/known_exploited_vulnerabilities.json (captured, SHA-256 `22aede28b1f50d9777764f26cae388f66c6c788e043e532932716de414e3e46c`)
- After: https://raw.githubusercontent.com/cisagov/kev-data/b1ef00331a9d0310564b42d15796615e02b73a28/known_exploited_vulnerabilities.json (captured, SHA-256 `995789d1d2691cf7b98643f2a1bf927ad3aeb4bc507d8ffbdd6b7907c1268bd1`)
- Check against the captured bytes: every field in the pipeline's change list is present in the recomputed difference; also changed, not normalized by the pipeline: forensicTriage.

Not established: Commit time is when the repository recorded the change, not when the publisher decided it; The reason for the revision is not established unless a documented change record was found; No local decision, executed action or verified security outcome was observed.

### 3. GHSA-9v5w-7xmr-346p — record changed 21 Dec 2026 00:35 UTC

`SIL-20261221T040143Z-008` · GitHub Advisory Database · commit `938228bfd5` → `71fa0aee41` · published 22 Aug 2026 18:30 UTC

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

### 4. GHSA-g887-j6m8-c6gc — record changed 21 Dec 2026 00:35 UTC

`SIL-20261221T040143Z-009` · GitHub Advisory Database · commit `938228bfd5` → `71fa0aee41` · published 22 Aug 2026 18:30 UTC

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

## CISA KEV versions compared

Consecutive versions of the catalog in the `cisagov/kev-data` mirror, compared entry by entry.

| From → to (commit) | Date | Entries | Added | Removed | Revised | Whitespace only |
|---|---|---|---|---|---|---|
| `f7557c4f3e` → `05bddeb99d` | 16 Dec 2026 18:40 UTC | 1828 → 1849 | 21 | 0 | 0 | 0 |
| `05bddeb99d` → `3234e71c4b` | 17 Dec 2026 00:44 UTC | 1849 → 1850 | 1 | 0 | 0 | 0 |
| `3234e71c4b` → `a586a94972` | 17 Dec 2026 18:55 UTC | 1850 → 1852 | 2 | 0 | 0 | 0 |
| `a586a94972` → `abd6ec49e5` | 17 Dec 2026 22:40 UTC | 1852 → 1853 | 1 | 0 | 0 | 0 |
| `abd6ec49e5` → `b1ef00331a` | 18 Dec 2026 23:23 UTC | 1853 → 1861 | 10 | 2 | 0 | 0 |

## Seen in an earlier run

No earlier run was given, so repeats cannot be detected.

## Dossier findings re-checked

| Case | Statement | Result | Captured bytes |
|---|---|---|---|
| SIL-004 | Apache's security page names 2.12.3 as the Java 7 fixed version for CVE-2021-45046 | confirmed | `a5d4c7d73df97da2` |
| SIL-001 | CISA's KEV catalog changed the remediation due date of CVE-2026-86950 from 2026-10-02 to 2026-10-13 (mirror commit be330da6) | confirmed | `b49fc5422131cfd0, fb1621beec7db19d` |
| SIL-001 | The earlier VulnRadar issue for CVE-2026-86950 is open and still shows the former due date 2026-10-02 | confirmed | `f090e0776d40e75d` |
| SIL-001 | The second VulnRadar issue for CVE-2026-86950 is open and still shows the former due date 2026-10-02 | confirmed | `80129795129746cc` |
| SIL-007 | The PSF CNA revised the CVE-2026-7210 record on 10 June 2026 at 18:57:50.682 UTC (cvelistV5 commit 0677d934) | confirmed | `5cf42845602da7cb` |
| SIL-009 | GitHub unreviewed advisory carries a LOW label beside an older 9.8 CVSS vector | confirmed | `b04c5ccbfedd2466` |
| SIL-004 | The reviewed GitHub advisory identifies 2.12.2 as the Java 7 fixed release for CVE-2021-45046 | confirmed | `2784ac1b4bc85b13` |
| SIL-010 | EPSS rose from 0.02099 to 0.70288; the PR #19 fixtures carry these values without original observation dates | confirmed | `46f6844a131ae4ad, b30d0aa92fd3b2de` |
| SIL-003 | NVD lists Armeria versions before 1.13.4 without a lower bound | confirmed | `b5a29ace68c38eeb` |
| SIL-004 | NVD identifies 2.12.2 as a fixed-release boundary for CVE-2021-45046 | confirmed | `985807ef58398ad6` |
| SIL-007 | NVD recorded a CPE configuration change for CVE-2026-7210 on 27 July 2026 at 17:35:08.880 UTC | confirmed | `2ced62f6d691f309` |

## What did not work or was not reached

- history cap: 47 (e.g. Modified in the repository; not examined (cap))
- provider not configured: 2 (e.g. EXA_API_KEY not set; web discovery beyond GitHub was not attempted)

## Limitations

- Self-review only: the same pipeline proposed, gated and reviewed these items; no independent validation.
- Publisher representations are recorded as served; authenticity and correctness are not verified.
- No local decision, executed action or verified security outcome was observed for any item.
- Search results and model output are leads, not evidence; only retrieved original bytes are cited.

## Also recorded (full lists in result.json)

- Open questions carried to the next run: 0
- Parties mentioned with an identifier (mentions, not dependencies): 23
- SIL model change candidates: 0
- Stale results rejected by the freshness rule: 0
- Executed tasks: 139

Recomputation from captured bytes: 14 of 14 revision findings confirmed.
