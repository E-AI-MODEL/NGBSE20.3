# SIL pilot, 20 December 2026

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
   - Ten downstream representations were consistent with the revised values (positive controls). These were GitHub API, git and OSV representations only; NVD representations were retrieved but not recorded (see "Correction" below). Each of these four is reported as a **new current finding** at level `observed_information_difference`: a dated change, not loss. No consequence was observed.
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

## Correction: NVD representations in the first two pilots

NVD returns timestamps without a UTC offset. The pipeline treated every offset-less time as undated, so in both pilots above all NVD representations were dropped as `undated_representation` after they had been retrieved and captured, and NVD change-history events were dropped too. No CVE → NVD (E4) comparison ran. The captures are in `captures/`; the journals record the drops as negative results.

NVD's API documentation states that all its times are UTC (https://nvd.nist.gov/developers/start-here). From commit 6aaeae5 the NVD routes, and only those, read offset-less times as UTC and record that basis on each representation. The findings above stand as stated, but their counter-checks did not include NVD.

CI run 50692925698 (commit 6aaeae5) completed and verified, and all seven register re-checks matched. Its Apache security page check only tested that "CVE-2021-45046" and "2.12.3" both occur on the page; 2.12.3 is also the Java 7 fix for CVE-2021-45105, so that match did not test the register statement. It is superseded by the section-bounded predicate (commit 66b7bf0). The page bytes are the same in both runs (raw SHA-256 a5d4c7d73df97da272dbace268f7602fbda2c6960256126f558d07789fa8e3f6), and in run 50695253679 the section-bounded predicate matched "2.12.3 (for Java 7)" inside the CVE-2021-45046 section. Dossier 3.1 cites both runs; the claim rests on the second check.

CI run 50693990344 (commit 66b7bf0) crashed in `finalize` when a standalone lineage difference reached the report formatter. Its output is incomplete and is not used as evidence; the fix is commit 006da2b.
