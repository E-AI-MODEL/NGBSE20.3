# Historical evidence archive: CISA KEV classification change

Case date: 2026-12-10. Archive assembled on 2026-12-11. Subject: CVE-2026-142748 (NemesIS). This is an evidence record, not a software benchmark or claim of first discovery.

## Chronology (CET, UTC+01:00)
| Time | Recorded event |
| --- | --- |
| 10 Dec 07:11:47 | Older CISA mirror commit contains Unknown. |
| 10 Dec 20:06:23 | Intermediate catalog release timestamp reported in original research artifact; Known. Raw response not recovered. |
| 10 Dec 20:49:06.108 | LinkedIn comment ID-derived timestamp; comment links to CISA and tags NCSC, without naming the CVE. |
| 10 Dec 21:00:10 | Original research JSON created, according to library metadata. Contains CVE and comparison. |
| 10 Dec 21:48:33 | Later official catalog release timestamp, not necessarily first publication. |
| 10 Dec 21:51:21 | Own development commit records status comparison and test fixtures. |
| 10 Dec 21:53:20–21:53:30 | GitHub Actions push run for that commit succeeds. |
| 11 Dec 00:46:16 | CISA mirror commit records Known; adds separate CVE-2026-105519. |

## Immutable references
- [Earlier official CISA catalog](https://github.com/cisagov/kev-data/blob/95d8a491b664e83433f42c1dbbec173a53182d21/known_exploited_vulnerabilities.json)
- [Later official CISA catalog](https://github.com/cisagov/kev-data/blob/ab3a5e4e686c3b4803f8cb8833f3a021fcae8c7c/known_exploited_vulnerabilities.json)
- [Own first identified commit containing case](https://github.com/E-AI-MODEL/NGBSE20.3/commit/65d4f682e3b9035d4abdcde0626e83b1f1a0a578)
- [GitHub Actions run 48645071004](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/48645071004)
- [LinkedIn comment](https://www.linkedin.com/feed/update/urn:li:activity:7536837646057148416/?dashCommentUrn=urn%3Ali%3Afsd_comment%3A%287536879688150028288%2Curn%3Ali%3Aactivity%3A7536837646057148416%29)

## What is established
The two pinned official catalog versions establish the change in recorded ransomware classification from Unknown to Known. Our original research artifact records this comparison; GitHub Actions independently timestamps the presence of the development commit before the later official mirror commit (approximately 2h53m). This is a lead over the later GitHub mirror synchronization, not over CISA's primary publication, NCSC's internal awareness or other observers. The original research JSON reports an earlier catalog release time of 19:06:23 UTC and has retrieved_at: null. No original intermediate CISA bytes or original Firecrawl response have been recovered. The tests used fixtures and were not live acquisition. No contemporaneous identification of CVE-2026-105519 is established.

## Archive rules
Keep originals unchanged. Append later recovered evidence with its actual recovery date, provenance and digest. Distinguish original evidence, extracts, reported values and reconstruction. Do not silently backdate files. Repository history alone is not an immutable timestamping authority.

## Contents
- [Original research JSON](original/ngbse21-nemesiis-test.json)
- [Provenance and source extracts](manifest.json)
- [Workflow log excerpt](github/job-149504799824-excerpt.log)

Related historical method ZIP and chat transcript require separate recovery/verification before being treated as original evidence. No claim is made about precise per-record mutation time or first detection.
