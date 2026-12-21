# SIL pilots

Newest first. Each section names the CI run, the commit, the reference time, the tarball hash and how the evidence was verified.

## Pilot of 21 December 2026: readable report and repeat detection

- CI run [50720195979](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/50720195979), job `sil-pilot` (156510405562), merge commit `bf76e1990dd68410a864560d51ae8c5b5e52863d` (PR #24 head `3035be5`, base `313ed46`).
- Frozen reference `2026-12-21T03:18:19+00:00`, window 30 days, priority 7 days. `--previous` was `20261220T223522Z-ngbse` (the second pilot below).
- Tarball SHA-256 `e087ee976a085324197e3af04641c36287e60b92ce9ea4453bcc2ee29103bbfd`, printed in the job log and rebuilt locally by `fetch_ci_pilot.py` (exit 0).
- Verified locally with `sil_verify.py` on the unpacked directories and again on the copies committed here: both journals replay (2,530 and 950 events) and match `result.json`; all 101 / 69 captures match their SHA-256; all 9 revision findings were recomputed from their two captured file versions and every claimed field was found; both `report.md` files equal a fresh rendering. `20261221T031819Z-verification.txt` is the CI job's own verification output.
- Directories: `20261221T031819Z-ngbse/`, `20261221T031819Z-notes/` (control arm), `20261221T031819Z-comparison.json`.

What the run recorded (read `20261221T031819Z-ngbse/report.md`):

1. Six new findings with a completed downstream check and two candidates without one. All eight are additions of one `git.kernel.org/stable` reference to an unreviewed GitHub advisory, and all eight come from the same commit (`71fa0aee41`, 21 December 00:35 UTC). Change type linkage only; level `observed_information_difference`. A bulk reference update is the first alternative explanation.
2. One repeat: GHSA-q92j-grw3-h492 is the same commit the previous run reported as `SIL-20261220T223522Z-010`. It is listed under "Seen in an earlier run", not counted as new.
3. All seven dossier re-checks (SIL-003, SIL-004 ×3, SIL-007, SIL-009, SIL-010) matched, each with the hash of the bytes read.
4. The control arm recorded one CVE record → NVD difference. The first two pilots below could not record such differences, because NVD records were dropped as undated before the UTC fix: for CVE-2026-138167 the CNA vector in the CVE record carries temporal metrics (`E:P/RL:X/RC:C`) that NVD's copy omits. Recorded as a difference, not as loss.

Limits: self-review only; no model key, no Exa/Firecrawl key; api.github.com rate-limited 1 request in the NGBSE arm and 2 in the control arm, and 14 lookups were skipped for that reason. The PraisonAI revisions of the earlier pilots were not re-encountered; the repository-change route reads only the two most recent commits of the advisory database.

## First pilot, 20 December 2026

A live, bounded run of `sil_pipeline.py` in GitHub Actions, where public network access is open. It used no model key and no Exa/Firecrawl key; the GitHub token was the workflow's own.

- CI run [50687273577](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/50687273577), job `sil-pilot`, merge commit `6aae47a327a046bc7a771d25aac472a61cf82828` (PR head `a04759e`).
- Frozen reference `2026-12-20T22:15:42+00:00`, window 30 days, priority 7 days.
- Tarball SHA-256 `96810b5f7a47f078d8cf96e83aed9338242f6799d6995a3b5d2d240e39d516d9`. It was printed in the job log, rebuilt locally and unpacked here unchanged.
- Verified locally: both journals replay (2,110 and 1,167 events), their heads match `result.json`, and all 113 / 115 captured response bodies match their SHA-256.

Directories: `20261220T221542Z-ngbse/` (NGBSE arm), `20261220T221542Z-notes/` (control arm, same reference time), `20261220T221542Z-comparison.json`. Each holds `journal.sqlite`, `captures/` (original bytes and `manifest.json`), `result.json`, `report.md`, `run-state.json`; the NGBSE arm also has `carry.json`.

## What the pipeline found by itself

No source, identifier or follow-up question was supplied.

1. **Revisions of existing records.** The repository-change route listed advisory files that were modified, not added, in the two most recent github/advisory-database commits. It then compared two dated versions of each: 19 history lookups, 12 advisories with two versions, and all 12 showed real changes.
   - Four PraisonAI advisories (GHSA-22cj-m4wf-fv2c, GHSA-5qw8-f2g9-ff29, GHSA-8579-rgg5-ph2m, GHSA-vmf9-xx9w-86wx) were revised on 19 December 2026. The per-package bound `last_known_affected_version_range` (`<= 4.6.58`, and `<= 1.6.58` for praisonaiagents) was removed. `nvd_published_at` was set to 23 October 2026, about 57 days after NVD published. References to NVD, PyPI and the PyPA advisory database (PYSEC) were added.
   - Ten downstream representations were consistent with the revised values (positive controls). Each of these four is reported as a **new current finding** at level `observed_information_difference`: a dated change, not loss. No consequence was observed.
2. **Reference-only revisions.** Eight advisories gained references, mostly kernel.org stable commits, Red Hat errata and a Debian list. One (GHSA-q92j-grw3-h492) has comparisons and is a current finding. Seven remain **candidates**, because budget ran out before their follow-ups.
3. **Relations discovered from the records themselves.** Parties such as `pypa/advisory-database`, `nvd.nist.gov`, `git.kernel.org` and `access.redhat.com` became visible because a revision added a reference to them. They are recorded as relations documented by the publisher's record, not as data dependencies.
4. **Reproduction track.** SIL-009 is confirmed: GHSA-2792-x8v5-77wp still carries a `low` label beside a 9.8 vector. SIL-010 is confirmed with nuance, from FIRST's dated series for CVE-2026-48710 (earlier CI run):
   - 0.02099 was served until 2 September 2026;
   - then 0.11042 (3 Sep), 0.36257 (4 Sep), 0.07056 (24 Sep);
   - 0.70288 from 25 October.

   The stale alias value was therefore at least about 58 days old and missed three intermediate values. The PR #19 EPSS fixtures now use these dates.
5. **Model challenge.** Twelve legitimate source-side revisions in one week do not fit any of the six SIL phenomena. The run records a candidate element "revision", a source event distinct from loss, for review.

## Arm comparison (countable events, one window, exploratory)

| | NGBSE arm | Notes arm |
|---|---|---|
| Ledger actions / searches / requests | 83 / 14 / 117 | 88 / 6 / 116 |
| Identifiers seen / parties with identifier evidence | 145 / 29 | 69 / 24 |
| Current / candidate findings | 5 / 7 | 5 / 7 |
| Open questions retained for later runs | 140 | 0 |
| Model-change candidates | 1 | 0 |

Revision detection is shared code, so both arms found the same revisions. In this single window, gap steering did not produce more findings than fixed iteration. It did retain questions and relations, and their later value is exactly what the longitudinal protocol must test. This is not evidence of superiority.

## Limits of this pilot

- Self-review only. No model call; no Exa/Firecrawl. Red Hat advisory IDs with a colon cannot be fetched through the static-path transport and were recorded, not followed.
- The relation-claim volume (102 open relation questions) was too high. Later code caps relation claims per run and does not create them for unaddressable records.
- Finding IDs in this pilot (`SIL-RUN--ngbse-…`) predate the readable-ID fix.

## Second pilot: cross-run seed carry on live data

- CI run [50689344106](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/50689344106), merge commit `b1302031d0b77652f143af498c491f6f68ea2eeb`.
- Reference `2026-12-20T22:35:22+00:00`; `--previous` set to the first pilot.
- Tarball SHA-256 `62287fa3c1d558bb9d1fcac548f281dd6a338b033fc971168abed060b9f4bdf5`.
- Only the NGBSE arm is stored (`20261220T223522Z-ngbse/`); the control arm is summarised in `20261220T223522Z-comparison.json`.
- Verified locally: the journal replays (2,236 events), its head matches `result.json`, and every capture hash matches.

What happened:

1. The run verified the first pilot's journal against the anchor in its `carry.json` (2,110 events) before using it.
2. It opened 136 weightless `carried_seed` gaps.
3. After round 1 it reassessed them. 129 were reopened (`gap_assessed` = open, citing the new observations that named one of their terms). 7 were recorded as dormant and not re-executed.
4. 26 executed tasks trace back to carried seeds. Through them the run reached 45 parties with identifier evidence, against 29 in the first pilot.

Limit: the two runs were 20 minutes apart, so almost every identifier recurred. This demonstrates the mechanism (verification, reopening, dormancy, traceable follow-ups), not its value. That requires runs days apart under the longitudinal protocol (docs/EXPERIMENT-LONGITUDINAL.md).
