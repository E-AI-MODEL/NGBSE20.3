# SIL run 20261221T040143Z-ngbse

**In short.** 3 new finding(s) with a completed downstream check, 0 candidate(s) with a check still missing, and 12 repeat(s) of findings reported by an earlier run. None is established information loss: each is a recorded difference between two dated versions of a public record. No decision, action or security outcome was observed. The pipeline reviewed its own output; nobody validated it independently.

| | |
|---|---|
| Arm | ngbse |
| Window | 21 Nov 2026 04:01 UTC to 21 Dec 2026 04:01 UTC (priority from 14 Dec 2026 04:01 UTC) |
| Stopped | round budget after 4 round(s); 160/160 actions, 231/260 requests, 618 s |
| Requests by host | api.first.org observed 2, api.github.com observed 111, api.osv.dev observed 7, cveawg.mitre.org observed 19, raw.githubusercontent.com observed 50, services.nvd.nist.gov observed 40, www.cisa.gov observed 1 |
| Carried from | 20261221T031819Z-ngbse |

## How to verify this run

1. Integrity: `python experiments/sil-reproduction/sil_verify.py <run-dir>` replays the append-only journal, checks that its head equals `result.json`, re-hashes every capture and recomputes every finding below from the captured bytes. It also re-renders this report and compares it byte for byte.
2. Per finding: the commit link and the two raw file URLs show the same change on GitHub; the SHA-256 values identify the exact bytes this run read (files in `captures/`).
3. Provenance: `result.json` traces each observation to its attempt, gap, seed and discovering search (`provenance`).

## New findings

### 1. CVE-2026-147483 — record changed 16 Dec 2026 00:37 UTC

`SIL-20261221T040143Z-003` · CVE Program record (CVEProject/cvelistV5) · commit `90c6ab10e6` → `dca80cb2da` · published 11 Dec 2026 14:47 UTC

What changed (recomputed from the two captured file versions):

- **CPython (Python Software Foundation): affected**: added 1: `lessThan 3.16.0a3 status affected version 0 versionType python`; removed 1: `lessThan 3.16.0 status affected version 0 versionType python`
- **CNA update time**: `2026-12-12T00:28:20.808Z` → `2026-12-16T00:26:55.189Z`
- **References**: added 2: `https://github.com/python/cpython/commit/03cc8bb1ea4d62d069124cebba437e2c7145021c`; `https://github.com/python/cpython/commit/095a8c223edea836e093e11c96bbc324a8e73ad8`

Downstream check: NVD: no NVD CPE change recorded after the CNA revision as of 2026-12-21T04:01:43+00:00.
- Issue Gelio/dotfiles#149 (open, opened 20 Dec 2026 10:58 UTC) names this record. https://github.com/Gelio/dotfiles/issues/149
- Issue StevenMcGann/NewsDesk-RSS-Dashboard#35 (open, opened 18 Dec 2026 13:45 UTC) names this record. https://github.com/StevenMcGann/NewsDesk-RSS-Dashboard/issues/35
- Issue bunasys/bunix#7 (open, opened 13 Nov 2026 08:44 UTC) names this record. https://github.com/bunasys/bunix/issues/7
- Issue conn3xorg/conn3x#2044 (closed, opened 12 Dec 2026 10:06 UTC) names this record. https://github.com/conn3xorg/conn3x/issues/2044
- Issue lukepoo101/wakewright#45 (open, opened 18 Nov 2026 13:58 UTC) names this record. https://github.com/lukepoo101/wakewright/issues/45
- Issue shoji9x9/skills#1229 (open, opened 7 Dec 2026 00:50 UTC) names this record. https://github.com/shoji9x9/skills/issues/1229
- Issue wolfi-dev/os#78809 (open, opened 20 Dec 2026 04:03 UTC) names this record. https://github.com/wolfi-dev/os/issues/78809
Level: observed difference between two recorded versions (not established loss). Change type: semantic. Freshness: within the last 7 days.

Verify:

- Commit: https://github.com/CVEProject/cvelistV5/commit/dca80cb2da71c2db47249e8e295a5daf0607c2ae
- NVD change history: https://services.nvd.nist.gov/rest/json/cvehistory/2.0?cveId=CVE-2026-147483 (captured, SHA-256 `f1c39bd27e0617cc6824eb413b1b6ae23ce9c4ad485a72b179341af885b64ed7`)
- Before: https://raw.githubusercontent.com/CVEProject/cvelistV5/90c6ab10e692a1727132fefc7fdc94a28a58d61e/cves/2026/147xxx/CVE-2026-147483.json (captured, SHA-256 `4de9777f1dee379658df73fdb56a1cba857914239e6a3b4955eac7024f883a95`)
- After: https://raw.githubusercontent.com/CVEProject/cvelistV5/dca80cb2da71c2db47249e8e295a5daf0607c2ae/cves/2026/147xxx/CVE-2026-147483.json (captured, SHA-256 `93f7fe3cac19e184ee5c484c1cb36ed0313fcf675a5b5055ef5588ee0dbbc2e6`)
- Check against the captured bytes: every field in the pipeline's change list is present in the recomputed difference; also changed, not normalized by the pipeline: CNA update time, References.

Not established: Commit time is when the repository recorded the change, not when the publisher decided it; The reason for the revision is not established unless a documented change record was found; No local decision, executed action or verified security outcome was observed.

### 2. CVE-2026-80325 — record changed 18 Dec 2026 23:23 UTC

`SIL-20261221T040143Z-004` · CISA KEV catalog (cisagov/kev-data mirror) · commit `abd6ec49e5` → `b1ef00331a` · published unknown time

What changed (recomputed from the two captured file versions):

- **Listed in the catalog**: `true` → `false`: the entry was removed; its previous values are in the before file.

Downstream check: 2 field comparison(s) with downstream copies agree with the source.
- Issue abhay-avagama/security-inspector#55 (closed, opened 7 Dec 2026 08:48 UTC): shows the neither value. https://github.com/abhay-avagama/security-inspector/issues/55
- Issue alanmesri/centinela#1 (open, opened 20 Dec 2026 21:39 UTC): shows the former value 2026-12-07. https://github.com/alanmesri/centinela/issues/1
- Issue ashrafiucse/security-audit-skills#188 (closed, opened 5 Dec 2026 15:24 UTC): shows the former value 2026-12-07. https://github.com/ashrafiucse/security-audit-skills/issues/188
- Issue cisagov/vulnrichment#359 (open, opened 20 Dec 2026 03:17 UTC): shows the neither value. https://github.com/cisagov/vulnrichment/issues/359
Level: observed difference between two recorded versions (not established loss). Change type: content, semantic. Freshness: within the last 7 days.

Verify:

- Commit: https://github.com/cisagov/kev-data/commit/b1ef00331a9d0310564b42d15796615e02b73a28
- Before: https://raw.githubusercontent.com/cisagov/kev-data/abd6ec49e5b0d3685a0a54ecca02c8dc8731c9d2/known_exploited_vulnerabilities.json (captured, SHA-256 `22aede28b1f50d9777764f26cae388f66c6c788e043e532932716de414e3e46c`)
- After: https://raw.githubusercontent.com/cisagov/kev-data/b1ef00331a9d0310564b42d15796615e02b73a28/known_exploited_vulnerabilities.json (captured, SHA-256 `995789d1d2691cf7b98643f2a1bf927ad3aeb4bc507d8ffbdd6b7907c1268bd1`)
- Check against the captured bytes: every field in the pipeline's change list is present in the recomputed difference; 4 issue value check(s) recomputed from the captured issue text; also changed, not normalized by the pipeline: forensicTriage.

Not established: Commit time is when the repository recorded the change, not when the publisher decided it; The reason for the revision is not established unless a documented change record was found; No local decision, executed action or verified security outcome was observed.

### 3. CVE-2026-80326 — record changed 18 Dec 2026 23:23 UTC

`SIL-20261221T040143Z-005` · CISA KEV catalog (cisagov/kev-data mirror) · commit `abd6ec49e5` → `b1ef00331a` · published unknown time

What changed (recomputed from the two captured file versions):

- **Listed in the catalog**: `true` → `false`: the entry was removed; its previous values are in the before file.

Downstream check: 2 field comparison(s) with downstream copies agree with the source.
- Issue abhay-avagama/security-inspector#55 (closed, opened 7 Dec 2026 08:48 UTC): shows the neither value. https://github.com/abhay-avagama/security-inspector/issues/55
- Issue ashrafiucse/security-audit-skills#188 (closed, opened 5 Dec 2026 15:24 UTC): shows the former value 2026-12-07. https://github.com/ashrafiucse/security-audit-skills/issues/188
- Issue cisagov/vulnrichment#359 (open, opened 20 Dec 2026 03:17 UTC): shows the neither value. https://github.com/cisagov/vulnrichment/issues/359
Level: observed difference between two recorded versions (not established loss). Change type: content, semantic. Freshness: within the last 7 days.

Verify:

- Commit: https://github.com/cisagov/kev-data/commit/b1ef00331a9d0310564b42d15796615e02b73a28
- Before: https://raw.githubusercontent.com/cisagov/kev-data/abd6ec49e5b0d3685a0a54ecca02c8dc8731c9d2/known_exploited_vulnerabilities.json (captured, SHA-256 `22aede28b1f50d9777764f26cae388f66c6c788e043e532932716de414e3e46c`)
- After: https://raw.githubusercontent.com/cisagov/kev-data/b1ef00331a9d0310564b42d15796615e02b73a28/known_exploited_vulnerabilities.json (captured, SHA-256 `995789d1d2691cf7b98643f2a1bf927ad3aeb4bc507d8ffbdd6b7907c1268bd1`)
- Check against the captured bytes: every field in the pipeline's change list is present in the recomputed difference; 3 issue value check(s) recomputed from the captured issue text; also changed, not normalized by the pipeline: forensicTriage.

Not established: Commit time is when the repository recorded the change, not when the publisher decided it; The reason for the revision is not established unless a documented change record was found; No local decision, executed action or verified security outcome was observed.

## Candidates (a check is missing)

None in this run.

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

- GHSA-22cj-m4wf-fv2c: same change as `SIL-20261220T223522Z-001` in run 20261220T223522Z-ngbse (now new current findings)
- GHSA-23r2-6gqr-3m38: same change as `SIL-20261221T031819Z-001` in run 20261221T031819Z-ngbse (now new current findings)
- GHSA-28cj-v8rj-mq63: same change as `SIL-20261221T031819Z-002` in run 20261221T031819Z-ngbse (now new current findings)
- GHSA-3494-mfxc-798j: same change as `SIL-20261221T031819Z-003` in run 20261221T031819Z-ngbse (now new current findings)
- GHSA-8579-rgg5-ph2m: same change as `SIL-20261220T223522Z-005` in run 20261220T223522Z-ngbse (now new current findings)
- GHSA-ppqm-p5h9-4x92: same change as `SIL-20261221T031819Z-006` in run 20261221T031819Z-ngbse (now new current findings)
- GHSA-q92j-grw3-h492: same change as `SIL-20261220T223522Z-010` in run 20261220T223522Z-ngbse (now new current findings)
- GHSA-r6m9-5pwq-jfm2: same change as `SIL-20261221T031819Z-008` in run 20261221T031819Z-ngbse (now new current findings)
- GHSA-vmf9-xx9w-86wx: same change as `SIL-20261220T223522Z-011` in run 20261220T223522Z-ngbse (now new current findings)
- GHSA-xrxg-rjqm-5pr4: same change as `SIL-20261221T031819Z-009` in run 20261221T031819Z-ngbse (now new current findings)
- GHSA-9v5w-7xmr-346p: same change as `SIL-20261221T031819Z-004` in run 20261221T031819Z-ngbse (now candidate findings)
- GHSA-g887-j6m8-c6gc: same change as `SIL-20261221T031819Z-005` in run 20261221T031819Z-ngbse (now candidate findings)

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
| SIL-003 | NVD lists Armeria versions before 1.13.4 without a lower bound | confirmed | `93c3b004bdc1d42b` |
| SIL-004 | NVD identifies 2.12.2 as a fixed-release boundary for CVE-2021-45046 | confirmed | `774ff44e2ac236eb` |
| SIL-007 | NVD recorded a CPE configuration change for CVE-2026-7210 on 27 July 2026 at 17:35:08.880 UTC | confirmed | `b75d7d189e22d6d1` |

## What did not work or was not reached

- relation claim cap: 1595 (e.g. benggri/cve-monitoring issue #33 (created 2026-12-19T02:54:15+00:00) names CVE-2026-57117. Whether benggri/cve-monitorin… (200 characters))
- history cap: 47 (e.g. Modified in the repository; not examined (cap))
- empty search: 11 (e.g. GHSA-23r2-6gqr-3m38)
- provider not configured: 2 (e.g. EXA_API_KEY not set; web discovery beyond GitHub was not attempted)
- metadata only update: 1 (e.g. Two dated versions differ only in non-substantive metadata)

## Limitations

- Self-review only: the same pipeline proposed, gated and reviewed these items; no independent validation.
- Publisher representations are recorded as served; authenticity and correctness are not verified.
- No local decision, executed action or verified security outcome was observed for any item.
- Search results and model output are leads, not evidence; only retrieved original bytes are cited.
- BALLM: not_configured (ANTHROPIC_API_KEY not set; no proposals were generated and none were substituted)

## Also recorded (full lists in result.json)

- Open questions carried to the next run: 94
- Parties mentioned with an identifier (mentions, not dependencies): 64
- SIL model change candidates: 1
- Stale results rejected by the freshness rule: 2
- Executed tasks: 181

Recomputation from captured bytes: 3 of 3 revision findings confirmed.
