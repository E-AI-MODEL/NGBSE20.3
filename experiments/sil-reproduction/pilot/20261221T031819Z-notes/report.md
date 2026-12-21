# SIL run 20261221T031819Z-notes

**In short.** 1 new finding(s) with a completed downstream check, 0 candidate(s) with a check still missing, and 0 repeat(s) of findings reported by an earlier run. None is established information loss: each is a recorded difference between two dated versions of a public record. No decision, action or security outcome was observed. The pipeline reviewed its own output; nobody validated it independently.

| | |
|---|---|
| Arm | notes |
| Window | 21 Nov 2026 03:18 UTC to 21 Dec 2026 03:18 UTC (priority from 14 Dec 2026 03:18 UTC) |
| Stopped | round budget after 4 round(s); 81/160 actions, 71/260 requests, 220 s |
| Requests by host | api.first.org observed 2, api.github.com rate_limited 2/observed 8, cveawg.mitre.org observed 32, services.nvd.nist.gov observed 27 |
| Carried from | no earlier run |

## How to verify this run

1. Integrity: `python experiments/sil-reproduction/sil_verify.py <run-dir>` replays the append-only journal, checks that its head equals `result.json`, re-hashes every capture and recomputes every finding below from the captured bytes. It also re-renders this report and compares it byte for byte.
2. Per finding: the commit link and the two raw file URLs show the same change on GitHub; the SHA-256 values identify the exact bytes this run read (files in `captures/`).
3. Provenance: `result.json` traces each observation to its attempt, gap, seed and discovering search (`provenance`).

## New findings

### 1. CVE-2026-138167 — cna_cvssv3_1_vector differs between cve-services and nvd-api

`SIL-20261221T031819Z-001` · cve-services → nvd-api differs_after_refresh

- cve-services: `CVSS:3.1/AV:L/AC:L/PR:L/UI:N/S:U/C:L/I:L/A:L/E:P/RL:X/RC:C` (since 30 Nov 2026 19:44 UTC)
- nvd-api: `CVSS:3.1/AV:L/AC:L/PR:L/UI:N/S:U/C:L/I:L/A:L` (version 30 Nov 2026 20:17 UTC)
- Source: https://cveawg.mitre.org/api/cve/CVE-2026-138167
- Source: https://services.nvd.nist.gov/rest/json/cves/2.0?cveId=CVE-2026-138167
- Level: observed difference between two recorded versions (not established loss). Documentation of this route: https://nvd.nist.gov/general/cve-process

## Candidates (a check is missing)

None in this run.

## Seen in an earlier run

No earlier run was given, so repeats cannot be detected.

## Dossier findings re-checked

| Case | Statement | Result | Captured bytes |
|---|---|---|---|
| SIL-004 | Apache's security page names 2.12.3 as the Java 7 fixed version for CVE-2021-45046 | confirmed | `a5d4c7d73df97da2` |
| SIL-010 | EPSS rose from 0.02099 to 0.70288; the PR #19 fixtures carry these values without original observation dates | confirmed | `46f6844a131ae4ad, b30d0aa92fd3b2de` |
| SIL-003 | NVD lists Armeria versions before 1.13.4 without a lower bound | confirmed | `7f7ed6b6fb7b2867` |
| SIL-004 | NVD identifies 2.12.2 as a fixed-release boundary for CVE-2021-45046 | confirmed | `f2572211d8f9c666` |
| SIL-007 | NVD recorded a CPE configuration change for CVE-2026-7210 on 27 July 2026 at 17:35:08.880 UTC | confirmed | `317922e08795c7f8` |
| SIL-009 (GHSA-2792-x8v5-77wp) | GitHub unreviewed advisory carries a LOW label beside an older 9.8 CVSS vector | not run: Representation not retrieved in this run | |
| SIL-004 (GHSA-7rjr-3q55-vv33) | The reviewed GitHub advisory identifies 2.12.2 as the Java 7 fixed release for CVE-2021-45046 | not run: No github-api representation retrieved in this run | |

## What did not work or was not reached

- relation claim cap: 82 (e.g. CVEProject/cvelistV5 recorded a commit on 2026-11-30T20:52:20+00:00 that names CVE-2026-136441 (https://github.com/CVEPr… (200 characters))
- skipped rate limited: 8 (e.g. GitHub core API rate limited for this run; issue not read)
- provider not configured: 2 (e.g. EXA_API_KEY not set; web discovery beyond GitHub was not attempted)

## Limitations

- Self-review only: the same pipeline proposed, gated and reviewed these items; no independent validation.
- Publisher representations are recorded as served; authenticity and correctness are not verified.
- No local decision, executed action or verified security outcome was observed for any item.
- Search results and model output are leads, not evidence; only retrieved original bytes are cited.
- api.github.com: {'rate_limited': 2, 'observed': 8}

## Also recorded (full lists in result.json)

- Open questions carried to the next run: 2
- Parties mentioned with an identifier (mentions, not dependencies): 28
- SIL model change candidates: 0
- Stale results rejected by the freshness rule: 0
- Executed tasks: 72
