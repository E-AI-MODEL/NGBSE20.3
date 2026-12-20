# SIL research run 20261220T221542Z-notes (notes arm)

Window: 2026-11-20T22:15:42+00:00 to 2026-12-20T22:15:42+00:00 (priority from 2026-12-13T22:15:42+00:00).
Stop reason: round_budget. Rounds: 4. Budget use: {"actions_used": 88, "actions_max": 160, "searches_used": 6, "searches_max": 40, "requests_used": 116, "requests_max": 260, "model_calls_used": 0, "model_calls_max": 2, "runtime_seconds": 156.3, "runtime_max": 1500}.

Every item below is a recorded representation or an inference from recorded representations. None is an observed decision, action or security outcome. The review is a self-review, not independent validation.

## Counts

- new current findings: 5
- candidate findings: 7
- historical material: 0
- confirmed prior findings: 2
- nuanced or refuted prior findings: 0
- new parties and relations: 24
- model change candidates: 0
- open questions: 0
- negative results: 126
- rejected stale: 0
- limitations: 4

## New current findings

- **SIL-RUN--notes-001** GHSA-22cj-m4wf-fv2c revised: affected_db_specific: ["[\"praisonai\",{\"last_known_affected_version_range\":\"<= 4.6.58\"}]"] -> []; nvd_published_at: absent -> 2026-10-23T12:18:14+00:00; references: ["PACKAGE https://github.com/MervinPraison/PraisonAI","WEB https://github.com/MervinPraison/PraisonAI/security/advisories/GHSA-22cj-m4wf-fv2c"] -> ["ADVISORY https://nvd.nist.gov/vuln/detail/CVE-2026-56833","PACKAGE https://github.com/MervinPraison/PraisonAI","WEB https://github.com/MervinPraison/PraisonAI/security/advisories/GHSA-22cj-m4wf-fv2c","WEB https://github.com/pypa/advisory-database/tree/main/vulns/praisonai/PYSEC-2026-3499.yaml","WEB https://pypi.org/project/praisonai"]; references_count: 2 -> 5 — level `observed_information_difference`, freshness `current_priority`, event 2026-12-19T01:27:25+00:00. Positive controls: 5
- **SIL-RUN--notes-003** GHSA-5qw8-f2g9-ff29 revised: affected_db_specific: ["[\"praisonai\",{\"last_known_affected_version_range\":\"<= 4.6.58\"}]"] -> []; nvd_published_at: absent -> 2026-10-23T12:18:15+00:00; references: ["PACKAGE https://github.com/MervinPraison/PraisonAI","WEB https://github.com/MervinPraison/PraisonAI/security/advisories/GHSA-5qw8-f2g9-ff29"] -> ["ADVISORY https://nvd.nist.gov/vuln/detail/CVE-2026-56836","PACKAGE https://github.com/MervinPraison/PraisonAI","WEB https://github.com/MervinPraison/PraisonAI/security/advisories/GHSA-5qw8-f2g9-ff29","WEB https://github.com/pypa/advisory-database/tree/main/vulns/praisonai/PYSEC-2026-3502.yaml","WEB https://pypi.org/project/praisonai"]; references_count: 2 -> 5 — level `observed_information_difference`, freshness `current_priority`, event 2026-12-19T01:24:16+00:00. Positive controls: 5
- **SIL-RUN--notes-005** GHSA-8579-rgg5-ph2m revised: affected_db_specific: ["[\"praisonai\",{\"last_known_affected_version_range\":\"<= 4.6.58\"}]"] -> []; nvd_published_at: absent -> 2026-10-23T12:18:14+00:00; references: ["PACKAGE https://github.com/MervinPraison/PraisonAI","WEB https://github.com/MervinPraison/PraisonAI/security/advisories/GHSA-8579-rgg5-ph2m"] -> ["ADVISORY https://nvd.nist.gov/vuln/detail/CVE-2026-56832","PACKAGE https://github.com/MervinPraison/PraisonAI","WEB https://github.com/MervinPraison/PraisonAI/security/advisories/GHSA-8579-rgg5-ph2m","WEB https://github.com/pypa/advisory-database/tree/main/vulns/praisonai/PYSEC-2026-3506.yaml","WEB https://pypi.org/project/praisonai"]; references_count: 2 -> 5 — level `observed_information_difference`, freshness `current_priority`, event 2026-12-19T01:27:25+00:00. Positive controls: 5
- **SIL-RUN--notes-010** GHSA-q92j-grw3-h492 revised: references: sha256:76e13db3bf607b457f6caea2b385cc86ac0e7c51adf31a2026c12ee3e5cde41b -> sha256:76c5e82c54dc72503874e705891f7ff7900f1f4807fec1b2277cdea5fc3af143; references_count: 15 -> 16 — level `observed_information_difference`, freshness `current_priority`, event 2026-12-20T21:36:09+00:00. Positive controls: 5
- **SIL-RUN--notes-011** GHSA-vmf9-xx9w-86wx revised: affected_db_specific: ["[\"praisonai\",{\"last_known_affected_version_range\":\"<= 4.6.58\"}]","[\"praisonaiagents\",{\"last_known_affected_version_range\":\"<= 1.6.58\"}]"] -> []; nvd_published_at: absent -> 2026-09-15T11:17:10+00:00; references: ["PACKAGE https://github.com/MervinPraison/PraisonAI","WEB https://github.com/MervinPraison/PraisonAI/security/advisories/GHSA-vmf9-xx9w-86wx"] -> sha256:88a89331cdcbbd66b54fc8aa13d653b256e2a08acccb5cfc6c4fe813cc86da3b; references_count: 2 -> 9 — level `observed_information_difference`, freshness `current_priority`, event 2026-12-19T01:24:16+00:00. Positive controls: 5

## Candidate findings (incomplete checks)

- **SIL-RUN--notes-002** GHSA-3mg7-wf33-wpf5 revised: references: sha256:a4731afe6ac800f0f651ef2cd23085c6918c267bb6e24ef5ee5ff43ac0c4fcc5 -> sha256:3999f8efa4ef5f68ead650c44695efb011724620de6f00d348281bb7926719c6; references_count: 12 -> 14 — level `observed_information_difference`, freshness `current_priority`, event 2026-12-20T21:36:09+00:00. Positive controls: 0
- **SIL-RUN--notes-004** GHSA-6wrv-26wj-mm4c revised: references: ["ADVISORY https://nvd.nist.gov/vuln/detail/CVE-2026-139194","WEB https://git.kernel.org/stable/c/8c6412fecad0c43a3852a23e82d8def28456974f","WEB https://git.kernel.org/stable/c/c0189e75d3b8355ed29fea33c184c3eb00dc273d"] -> ["ADVISORY https://nvd.nist.gov/vuln/detail/CVE-2026-139194","WEB https://git.kernel.org/stable/c/7df2462d0f0f137c49cc4fe7ec131cf2d23c0943","WEB https://git.kernel.org/stable/c/8c6412fecad0c43a3852a23e82d8def28456974f","WEB https://git.kernel.org/stable/c/c0189e75d3b8355ed29fea33c184c3eb00dc273d"]; references_count: 3 -> 4 — level `observed_information_difference`, freshness `current_priority`, event 2026-12-20T21:36:09+00:00. Positive controls: 0
- **SIL-RUN--notes-006** GHSA-f5p7-fm92-q7hr revised: references: sha256:637f7efcc237f5c1dcc8fef9b7256864f999616cf3d4893dcc18654c1edc1d4f -> sha256:fd4adbfd102dbcc12c9ce50a8cd41edf553aa9862eb14b8935883c81590f768a; references_count: 13 -> 14 — level `observed_information_difference`, freshness `current_priority`, event 2026-12-20T21:36:09+00:00. Positive controls: 0
- **SIL-RUN--notes-007** GHSA-jc8g-4mch-vjcv revised: references: ["ADVISORY https://nvd.nist.gov/vuln/detail/CVE-2025-39965","WEB https://git.kernel.org/stable/c/0baf92d0b1590b903c1f4ead75e61715e50e8146","WEB https://git.kernel.org/stable/c/9fcedabaae0096f712bbb4ccca6a8538af1cd1c8","WEB https://git.kernel.org/stable/c/a78e55776522373c446f18d5002a8de4b09e6bf7","WEB https://git.kernel.org/stable/c/cd8ae32e4e4652db55bce6b9c79267d8946765a9"] -> sha256:793fa23aeabdae9f758bffe7240883cd4b97098ffc32623b850c8d0caec4339e; references_count: 5 -> 6 — level `observed_information_difference`, freshness `current_priority`, event 2026-12-20T21:36:09+00:00. Positive controls: 0
- **SIL-RUN--notes-008** GHSA-pc2w-7g9p-pr43 revised: references: sha256:8779baf9be21144b29865f99d3acb107315d7a6159331880e0df4adbbff9a2eb -> sha256:82db51dddc2948b37c01fcc847379cc0d629d9172f89bbef54e06962c7e3d14d; references_count: 36 -> 37 — level `observed_information_difference`, freshness `current_priority`, event 2026-12-20T21:36:09+00:00. Positive controls: 0
- **SIL-RUN--notes-009** GHSA-q6gm-wm39-84ch revised: references: ["ADVISORY https://nvd.nist.gov/vuln/detail/CVE-2025-38039","WEB https://git.kernel.org/stable/c/090c0ba179eaf7b670e720aa054533756a43d565","WEB https://git.kernel.org/stable/c/689805dcc474c2accb5cffbbcea1c06ee4a54570","WEB https://git.kernel.org/stable/c/9e2bac6835f73895598df5a3a125a19497fad46b","WEB https://git.kernel.org/stable/c/b82e496531c571caf8a2ef247f51c160bab2162e"] -> sha256:5cdad5bf0434a35a4bb0a6c626001097866a0130c7a168b99f2b0000ec2c6cd6; references_count: 5 -> 6 — level `observed_information_difference`, freshness `current_priority`, event 2026-12-20T21:36:09+00:00. Positive controls: 0
- **SIL-RUN--notes-012** GHSA-xrf5-hv85-5f65 revised: references: ["ADVISORY https://nvd.nist.gov/vuln/detail/CVE-2024-56544","WEB https://git.kernel.org/stable/c/1c0844c6184e658064e14c4335885785ad3bf84b","WEB https://git.kernel.org/stable/c/2384a29db79bd2cfe0b7646ac0030cb355825e29","WEB https://git.kernel.org/stable/c/2acc6192aa8570661ed37868c02c03002b1dc290","WEB https://git.kernel.org/stable/c/85bb72397cb63649fe493c96e27e1d0e4ed2ff63"] -> sha256:60101772386c7b7f9b502261fad797a40c04ca6dc1d5393bb5e305c65811b052; references_count: 5 -> 6 — level `observed_information_difference`, freshness `current_priority`, event 2026-12-20T21:36:09+00:00. Positive controls: 0

## Historical comparison material

None in this run.

## Prior SIL findings re-checked: confirmed

- SIL-009 GHSA-2792-x8v5-77wp: GitHub unreviewed advisory carries a LOW label beside an older 9.8 CVSS vector — confirmed
- SIL-010 CVE-2026-48710: EPSS rose from 0.02099 to 0.70288; the PR #19 fixtures carry these values without original observation dates — confirmed

## Prior SIL findings re-checked: nuanced, refuted or not observed

None in this run.

## New parties and relations (mentions, not dependencies)

- AIFreedomTrustFederation/www.aifreedomtrust.com (round 1, via github-issues, in initial inventory: False)
- BerriAI/litellm (round 1, via github-issues, in initial inventory: False)
- ChematWalid/cod-commerce (round 1, via github-issues, in initial inventory: False)
- MervinPraison/PraisonAI (round 3, via reference added by a revision, in initial inventory: False)
- NetWatch-team/Telnet-AttackPod (round 1, via github-issues, in initial inventory: False)
- OWASP/cve-lite-cli (round 1, via github-issues, in initial inventory: False)
- Rick1330/ibex-harness (round 1, via github-issues, in initial inventory: False)
- Sarfia-786/adv-notebook (round 1, via github-issues, in initial inventory: False)
- Thmsnrtn/AcreOS (round 1, via github-issues, in initial inventory: False)
- access.redhat.com (round 1, via reference added by a revision, in initial inventory: True)
- bowoheru37-crypto/MungilEngine (round 1, via github-issues, in initial inventory: False)
- dejavoo21/Enterprise-GRC-Tool (round 1, via github-issues, in initial inventory: False)
- edlsh/guildmas-naughty-or-nice (round 1, via github-issues, in initial inventory: False)
- eitri-edd/AI-PDLC (round 1, via github-issues, in initial inventory: False)
- git.kernel.org (round 1, via reference added by a revision, in initial inventory: False)
- hkm665/ADGI-1.0 (round 1, via github-issues, in initial inventory: False)
- jo-duchan/tapflow (round 1, via github-issues, in initial inventory: False)
- ktogias/gnostoa (round 1, via github-issues, in initial inventory: False)
- lists.debian.org (round 1, via reference added by a revision, in initial inventory: True)
- nvd.nist.gov (round 2, via reference added by a revision, in initial inventory: True)
- pypa/advisory-database (round 2, via reference added by a revision, in initial inventory: True)
- pypi.org (round 2, via reference added by a revision, in initial inventory: False)
- swarm-routing/.github (round 1, via github-issues, in initial inventory: False)
- vonghiazzz/sports-session-platform (round 1, via github-issues, in initial inventory: False)

## SIL model change candidates

None in this run.

## Open questions

None in this run.

## Negative results and positive controls

- {"kind": "provider_not_configured", "provider": "exa", "detail": "EXA_API_KEY not set; web discovery beyond GitHub was not attempted"}
- {"kind": "provider_not_configured", "provider": "firecrawl", "detail": "FIRECRAWL_API_KEY not set; web discovery beyond GitHub was not attempted"}
- {"kind": "history_cap", "identifier": "GHSA-7g9v-wrq3-g54m", "detail": "Modified in the repository; not examined (cap)"}
- {"kind": "history_cap", "identifier": "GHSA-7hx8-5h4x-f43x", "detail": "Modified in the repository; not examined (cap)"}
- {"kind": "history_cap", "identifier": "GHSA-9686-4jg7-g9h3", "detail": "Modified in the repository; not examined (cap)"}
- {"kind": "history_cap", "identifier": "GHSA-c7w3-2hgr-3wfm", "detail": "Modified in the repository; not examined (cap)"}
- {"kind": "history_cap", "identifier": "GHSA-mf73-qwxj-gqq6", "detail": "Modified in the repository; not examined (cap)"}
- {"kind": "history_cap", "identifier": "GHSA-mpp7-7xvv-222q", "detail": "Modified in the repository; not examined (cap)"}
- {"kind": "history_cap", "identifier": "GHSA-22f4-jpcc-fp5x", "detail": "Modified in the repository; not examined (cap)"}
- {"kind": "history_cap", "identifier": "GHSA-22rw-xw28-hcx3", "detail": "Modified in the repository; not examined (cap)"}
- {"kind": "history_cap", "identifier": "GHSA-2479-j4pq-f6cp", "detail": "Modified in the repository; not examined (cap)"}
- {"kind": "history_cap", "identifier": "GHSA-2682-35jh-phvq", "detail": "Modified in the repository; not examined (cap)"}
- {"kind": "history_cap", "identifier": "GHSA-2fgq-m74w-h67m", "detail": "Modified in the repository; not examined (cap)"}
- {"kind": "history_cap", "identifier": "GHSA-2j38-r5fp-95qm", "detail": "Modified in the repository; not examined (cap)"}
- {"kind": "history_cap", "identifier": "GHSA-3r8f-wv9f-f7h7", "detail": "Modified in the repository; not examined (cap)"}
- {"kind": "history_cap", "identifier": "GHSA-3rq6-7c92-4x72", "detail": "Modified in the repository; not examined (cap)"}
- {"kind": "history_cap", "identifier": "GHSA-3v34-j829-h9vv", "detail": "Modified in the repository; not examined (cap)"}
- {"kind": "history_cap", "identifier": "GHSA-49jr-844h-x4j3", "detail": "Modified in the repository; not examined (cap)"}
- {"kind": "history_cap", "identifier": "GHSA-4cqc-g3x2-2hw8", "detail": "Modified in the repository; not examined (cap)"}
- {"kind": "history_cap", "identifier": "GHSA-4wmh-prvw-g5mr", "detail": "Modified in the repository; not examined (cap)"}
- {"kind": "history_cap", "identifier": "GHSA-576c-qj2x-wp2q", "detail": "Modified in the repository; not examined (cap)"}
- {"kind": "history_cap", "identifier": "GHSA-5cf6-v98m-43j7", "detail": "Modified in the repository; not examined (cap)"}
- {"kind": "history_cap", "identifier": "GHSA-5p33-66w7-2q49", "detail": "Modified in the repository; not examined (cap)"}
- {"kind": "history_cap", "identifier": "GHSA-5wh3-jp5p-37r9", "detail": "Modified in the repository; not examined (cap)"}
- {"kind": "history_cap", "identifier": "GHSA-69h5-r275-g87r", "detail": "Modified in the repository; not examined (cap)"}

## Rejected stale results

None in this run.

## Limitations

- Self-review only: the same pipeline proposed, gated and reviewed these items; no independent validation.
- Publisher representations are recorded as served; authenticity and correctness are not verified.
- No local decision, executed action or verified security outcome was observed for any item.
- Search results and model output are leads, not evidence; only retrieved original bytes are cited.

## Trace

Executed tasks in order, with the gap or seed that motivated them:

- r1 search github-advisories `type:reviewed updated>=2026-11-20 sort:updated` → observed
- r1 search github-advisory-repo `repo:github/advisory-database modified advisory files since 2026-12-13` → observed
- r1 lookup history `GHSA-q92j-grw3-h492` → observed
- r1 lookup history `GHSA-xrf5-hv85-5f65` → observed
- r1 lookup history `GHSA-q6gm-wm39-84ch` → observed
- r1 lookup history `GHSA-jc8g-4mch-vjcv` → observed
- r1 lookup history `GHSA-f5p7-fm92-q7hr` → observed
- r1 lookup history `GHSA-pc2w-7g9p-pr43` → observed
- r1 lookup history `GHSA-3mg7-wf33-wpf5` → observed
- r1 lookup history `GHSA-6wrv-26wj-mm4c` → observed
- r1 search github-issues `"database not updated" GHSA` → observed
- r1 search github-issues `"false positive" CVE` → observed
- r1 read_issue None `https://github.com/bowoheru37-crypto/MungilEngine/issues/183` → observed
- r1 read_issue None `https://github.com/NetWatch-team/Telnet-AttackPod/issues/28` → observed
- r1 search github-issues `"severity mismatch" CVE` → observed
- r1 read_issue None `https://github.com/edlsh/guildmas-naughty-or-nice/issues/12` → observed
- r1 search github-issues `"wrong version range" GHSA` → observed
- r1 read_issue None `https://github.com/ChematWalid/cod-commerce/issues/614` → observed
- r1 read_issue None `https://github.com/OWASP/cve-lite-cli/issues/1838` → observed
- r1 lookup advisory `GHSA-2792-x8v5-77wp` → observed
- r1 lookup epss-date `CVE-2026-48710@2026-10-30` → observed
- r1 lookup epss-date `CVE-2026-48710@2026-09-29` → observed
- r2 lookup history `GHSA-22cj-m4wf-fv2c` → observed
- r2 lookup history `GHSA-37mm-jp7f-64jp` → observed
- r2 lookup history `GHSA-3pfc-79r8-p8r7` → observed
- r2 lookup history `GHSA-5qw8-f2g9-ff29` → observed
- r2 lookup history `GHSA-8579-rgg5-ph2m` → observed
- r2 lookup history `GHSA-8qpj-27x8-pwpq` → observed
- r2 lookup history `GHSA-8w5h-q76f-7mc7` → observed
- r2 lookup history `GHSA-9j5h-q8xc-hppq` → observed
- r2 lookup cve `CVE-2020-19909` → observed
- r2 lookup cve `CVE-2024-56544` → observed
- r2 lookup cve `CVE-2025-27407` → observed
- r2 lookup cve `CVE-2025-38039` → observed
- r2 lookup cve `CVE-2025-39965` → observed
- r2 lookup cve `CVE-2026-10561` → observed
- r2 lookup cve `CVE-2026-107176` → observed
- r2 lookup cve `CVE-2026-120194` → observed
- r2 lookup cve `CVE-2026-120702` → observed
- r2 lookup cve `CVE-2026-120703` → observed
- r2 lookup cve `CVE-2026-120707` → observed
- r2 lookup cve `CVE-2026-120708` → observed
- r3 lookup history `GHSA-q84f-53jg-9ppm` → observed
- r3 lookup history `GHSA-vmf9-xx9w-86wx` → observed
- r3 lookup history `GHSA-vv34-hm2r-7h59` → observed
- r3 lookup cve `CVE-2026-123885` → observed
- r3 lookup cve `CVE-2026-126195` → observed
- r3 lookup cve `CVE-2026-13341` → observed
- r3 lookup cve `CVE-2026-133879` → observed
- r3 lookup cve `CVE-2026-136270` → observed
- r3 lookup cve `CVE-2026-136535` → observed
- r3 lookup cve `CVE-2026-138167` → observed
- r3 lookup cve `CVE-2026-139194` → observed
- r3 lookup cve `CVE-2026-140425` → observed
- r3 lookup cve `CVE-2026-144411` → observed
- r3 lookup cve `CVE-2026-144435` → observed
- r3 lookup cve `CVE-2026-145077` → observed
- r3 lookup cve `CVE-2026-145672` → observed
- r3 lookup cve `CVE-2026-145717` → observed
- r3 lookup cve `CVE-2026-150246` → observed
- r3 lookup cve `CVE-2026-43284` → observed
- r3 lookup cve `CVE-2026-47378` → observed
- r4 lookup cve `CVE-2026-56832` → observed
- r4 lookup cve `CVE-2026-56833` → observed
- r4 lookup cve `CVE-2026-56836` → observed
- r4 lookup cve `CVE-2026-57112` → observed
- r4 lookup nvd `CVE-2020-19909` → no_result
- r4 lookup nvd `CVE-2024-56544` → no_result
- r4 lookup nvd `CVE-2025-27407` → no_result
- r4 lookup nvd `CVE-2025-38039` → no_result
- r4 lookup nvd `CVE-2025-39965` → no_result
- r4 lookup nvd `CVE-2026-10561` → no_result
- r4 lookup nvd `CVE-2026-107176` → no_result
- r4 lookup nvd `CVE-2026-120194` → no_result
- r4 lookup nvd `CVE-2026-120702` → no_result
- r4 lookup nvd `CVE-2026-120703` → no_result
- r4 lookup nvd `CVE-2026-120707` → no_result
- r4 lookup nvd `CVE-2026-120708` → no_result
- r4 lookup nvd `CVE-2026-123885` → no_result
- r4 lookup nvd `CVE-2026-126195` → no_result
- r4 lookup nvd `CVE-2026-13341` → no_result
- r4 lookup nvd `CVE-2026-133879` → no_result
