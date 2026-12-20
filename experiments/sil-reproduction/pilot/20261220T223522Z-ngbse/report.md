# SIL research run 20261220T223522Z-ngbse (ngbse arm)

Window: 2026-11-20T22:35:22+00:00 to 2026-12-20T22:35:22+00:00 (priority from 2026-12-13T22:35:22+00:00).
Stop reason: round_budget. Rounds: 4. Budget use: {"actions_used": 92, "actions_max": 160, "searches_used": 29, "searches_max": 40, "requests_used": 141, "requests_max": 260, "model_calls_used": 0, "model_calls_max": 2, "runtime_seconds": 318.0, "runtime_max": 1500}.

Every item below is a recorded representation or an inference from recorded representations. None is an observed decision, action or security outcome. The review is a self-review, not independent validation.

## Counts

- new current findings: 5
- candidate findings: 7
- historical material: 0
- confirmed prior findings: 2
- nuanced or refuted prior findings: 0
- new parties and relations: 45
- model change candidates: 1
- open questions: 74
- negative results: 262
- rejected stale: 0
- limitations: 7

## New current findings

- **SIL-20261220T223522Z-001** GHSA-22cj-m4wf-fv2c revised: affected_db_specific: ["[\"praisonai\",{\"last_known_affected_version_range\":\"<= 4.6.58\"}]"] -> []; nvd_published_at: absent -> 2026-10-23T12:18:14+00:00; references: ["PACKAGE https://github.com/MervinPraison/PraisonAI","WEB https://github.com/MervinPraison/PraisonAI/security/advisories/GHSA-22cj-m4wf-fv2c"] -> ["ADVISORY https://nvd.nist.gov/vuln/detail/CVE-2026-56833","PACKAGE https://github.com/MervinPraison/PraisonAI","WEB https://github.com/MervinPraison/PraisonAI/security/advisories/GHSA-22cj-m4wf-fv2c","WEB https://github.com/pypa/advisory-database/tree/main/vulns/praisonai/PYSEC-2026-3499.yaml","WEB https://pypi.org/project/praisonai"]; references_count: 2 -> 5 — level `observed_information_difference`, freshness `current_priority`, event 2026-12-19T01:27:25+00:00. Positive controls: 10
- **SIL-20261220T223522Z-003** GHSA-5qw8-f2g9-ff29 revised: affected_db_specific: ["[\"praisonai\",{\"last_known_affected_version_range\":\"<= 4.6.58\"}]"] -> []; nvd_published_at: absent -> 2026-10-23T12:18:15+00:00; references: ["PACKAGE https://github.com/MervinPraison/PraisonAI","WEB https://github.com/MervinPraison/PraisonAI/security/advisories/GHSA-5qw8-f2g9-ff29"] -> ["ADVISORY https://nvd.nist.gov/vuln/detail/CVE-2026-56836","PACKAGE https://github.com/MervinPraison/PraisonAI","WEB https://github.com/MervinPraison/PraisonAI/security/advisories/GHSA-5qw8-f2g9-ff29","WEB https://github.com/pypa/advisory-database/tree/main/vulns/praisonai/PYSEC-2026-3502.yaml","WEB https://pypi.org/project/praisonai"]; references_count: 2 -> 5 — level `observed_information_difference`, freshness `current_priority`, event 2026-12-19T01:24:16+00:00. Positive controls: 10
- **SIL-20261220T223522Z-005** GHSA-8579-rgg5-ph2m revised: affected_db_specific: ["[\"praisonai\",{\"last_known_affected_version_range\":\"<= 4.6.58\"}]"] -> []; nvd_published_at: absent -> 2026-10-23T12:18:14+00:00; references: ["PACKAGE https://github.com/MervinPraison/PraisonAI","WEB https://github.com/MervinPraison/PraisonAI/security/advisories/GHSA-8579-rgg5-ph2m"] -> ["ADVISORY https://nvd.nist.gov/vuln/detail/CVE-2026-56832","PACKAGE https://github.com/MervinPraison/PraisonAI","WEB https://github.com/MervinPraison/PraisonAI/security/advisories/GHSA-8579-rgg5-ph2m","WEB https://github.com/pypa/advisory-database/tree/main/vulns/praisonai/PYSEC-2026-3506.yaml","WEB https://pypi.org/project/praisonai"]; references_count: 2 -> 5 — level `observed_information_difference`, freshness `current_priority`, event 2026-12-19T01:27:25+00:00. Positive controls: 10
- **SIL-20261220T223522Z-010** GHSA-q92j-grw3-h492 revised: references: sha256:76e13db3bf607b457f6caea2b385cc86ac0e7c51adf31a2026c12ee3e5cde41b -> sha256:76c5e82c54dc72503874e705891f7ff7900f1f4807fec1b2277cdea5fc3af143; references_count: 15 -> 16 — level `observed_information_difference`, freshness `current_priority`, event 2026-12-20T21:36:09+00:00. Positive controls: 5
- **SIL-20261220T223522Z-011** GHSA-vmf9-xx9w-86wx revised: affected_db_specific: ["[\"praisonai\",{\"last_known_affected_version_range\":\"<= 4.6.58\"}]","[\"praisonaiagents\",{\"last_known_affected_version_range\":\"<= 1.6.58\"}]"] -> []; nvd_published_at: absent -> 2026-09-15T11:17:10+00:00; references: ["PACKAGE https://github.com/MervinPraison/PraisonAI","WEB https://github.com/MervinPraison/PraisonAI/security/advisories/GHSA-vmf9-xx9w-86wx"] -> sha256:88a89331cdcbbd66b54fc8aa13d653b256e2a08acccb5cfc6c4fe813cc86da3b; references_count: 2 -> 9 — level `observed_information_difference`, freshness `current_priority`, event 2026-12-19T01:24:16+00:00. Positive controls: 10

## Candidate findings (incomplete checks)

- **SIL-20261220T223522Z-002** GHSA-3mg7-wf33-wpf5 revised: references: sha256:a4731afe6ac800f0f651ef2cd23085c6918c267bb6e24ef5ee5ff43ac0c4fcc5 -> sha256:3999f8efa4ef5f68ead650c44695efb011724620de6f00d348281bb7926719c6; references_count: 12 -> 14 — level `observed_information_difference`, freshness `current_priority`, event 2026-12-20T21:36:09+00:00. Positive controls: 0
- **SIL-20261220T223522Z-004** GHSA-6wrv-26wj-mm4c revised: references: ["ADVISORY https://nvd.nist.gov/vuln/detail/CVE-2026-139194","WEB https://git.kernel.org/stable/c/8c6412fecad0c43a3852a23e82d8def28456974f","WEB https://git.kernel.org/stable/c/c0189e75d3b8355ed29fea33c184c3eb00dc273d"] -> ["ADVISORY https://nvd.nist.gov/vuln/detail/CVE-2026-139194","WEB https://git.kernel.org/stable/c/7df2462d0f0f137c49cc4fe7ec131cf2d23c0943","WEB https://git.kernel.org/stable/c/8c6412fecad0c43a3852a23e82d8def28456974f","WEB https://git.kernel.org/stable/c/c0189e75d3b8355ed29fea33c184c3eb00dc273d"]; references_count: 3 -> 4 — level `observed_information_difference`, freshness `current_priority`, event 2026-12-20T21:36:09+00:00. Positive controls: 0
- **SIL-20261220T223522Z-006** GHSA-f5p7-fm92-q7hr revised: references: sha256:637f7efcc237f5c1dcc8fef9b7256864f999616cf3d4893dcc18654c1edc1d4f -> sha256:fd4adbfd102dbcc12c9ce50a8cd41edf553aa9862eb14b8935883c81590f768a; references_count: 13 -> 14 — level `observed_information_difference`, freshness `current_priority`, event 2026-12-20T21:36:09+00:00. Positive controls: 0
- **SIL-20261220T223522Z-007** GHSA-jc8g-4mch-vjcv revised: references: ["ADVISORY https://nvd.nist.gov/vuln/detail/CVE-2025-39965","WEB https://git.kernel.org/stable/c/0baf92d0b1590b903c1f4ead75e61715e50e8146","WEB https://git.kernel.org/stable/c/9fcedabaae0096f712bbb4ccca6a8538af1cd1c8","WEB https://git.kernel.org/stable/c/a78e55776522373c446f18d5002a8de4b09e6bf7","WEB https://git.kernel.org/stable/c/cd8ae32e4e4652db55bce6b9c79267d8946765a9"] -> sha256:793fa23aeabdae9f758bffe7240883cd4b97098ffc32623b850c8d0caec4339e; references_count: 5 -> 6 — level `observed_information_difference`, freshness `current_priority`, event 2026-12-20T21:36:09+00:00. Positive controls: 0
- **SIL-20261220T223522Z-008** GHSA-pc2w-7g9p-pr43 revised: references: sha256:8779baf9be21144b29865f99d3acb107315d7a6159331880e0df4adbbff9a2eb -> sha256:82db51dddc2948b37c01fcc847379cc0d629d9172f89bbef54e06962c7e3d14d; references_count: 36 -> 37 — level `observed_information_difference`, freshness `current_priority`, event 2026-12-20T21:36:09+00:00. Positive controls: 0
- **SIL-20261220T223522Z-009** GHSA-q6gm-wm39-84ch revised: references: ["ADVISORY https://nvd.nist.gov/vuln/detail/CVE-2025-38039","WEB https://git.kernel.org/stable/c/090c0ba179eaf7b670e720aa054533756a43d565","WEB https://git.kernel.org/stable/c/689805dcc474c2accb5cffbbcea1c06ee4a54570","WEB https://git.kernel.org/stable/c/9e2bac6835f73895598df5a3a125a19497fad46b","WEB https://git.kernel.org/stable/c/b82e496531c571caf8a2ef247f51c160bab2162e"] -> sha256:5cdad5bf0434a35a4bb0a6c626001097866a0130c7a168b99f2b0000ec2c6cd6; references_count: 5 -> 6 — level `observed_information_difference`, freshness `current_priority`, event 2026-12-20T21:36:09+00:00. Positive controls: 0
- **SIL-20261220T223522Z-012** GHSA-xrf5-hv85-5f65 revised: references: ["ADVISORY https://nvd.nist.gov/vuln/detail/CVE-2024-56544","WEB https://git.kernel.org/stable/c/1c0844c6184e658064e14c4335885785ad3bf84b","WEB https://git.kernel.org/stable/c/2384a29db79bd2cfe0b7646ac0030cb355825e29","WEB https://git.kernel.org/stable/c/2acc6192aa8570661ed37868c02c03002b1dc290","WEB https://git.kernel.org/stable/c/85bb72397cb63649fe493c96e27e1d0e4ed2ff63"] -> sha256:60101772386c7b7f9b502261fad797a40c04ca6dc1d5393bb5e305c65811b052; references_count: 5 -> 6 — level `observed_information_difference`, freshness `current_priority`, event 2026-12-20T21:36:09+00:00. Positive controls: 0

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
- CBIIT/nci-sip-mcp (round 1, via github-issues, in initial inventory: False)
- ChematWalid/cod-commerce (round 1, via github-issues, in initial inventory: False)
- GenerativeFinance/gefi (round 1, via github-issues, in initial inventory: False)
- HuggerHustle/ai-radar (round 3, via github-issues, in initial inventory: False)
- Jybbs/scotch (round 1, via github-issues, in initial inventory: False)
- MervinPraison/PraisonAI (round 3, via reference added by a revision, in initial inventory: False)
- OWASP/cve-lite-cli (round 1, via github-issues, in initial inventory: False)
- Popoboxxo/agent-meta (round 1, via github-issues, in initial inventory: False)
- RegistrumUK/n8n-nodes-registrum (round 1, via github-issues, in initial inventory: False)
- Rick1330/ibex-harness (round 1, via github-issues, in initial inventory: False)
- Soa4P/soapbot (round 4, via github-commits, in initial inventory: False)
- Thmsnrtn/AcreOS (round 1, via github-issues, in initial inventory: False)
- access.redhat.com (round 1, via reference added by a revision, in initial inventory: True)
- app-sciences/notedude_mcp (round 1, via github-issues, in initial inventory: False)
- benggri/cve-monitoring (round 1, via github-issues, in initial inventory: False)
- bowoheru37-crypto/MungilEngine (round 1, via github-issues, in initial inventory: False)
- dejavoo21/Enterprise-GRC-Tool (round 1, via github-issues, in initial inventory: False)
- dennislee928/AgentForge-Guard (round 1, via github-issues, in initial inventory: False)
- djsy01/obedworship (round 1, via github-issues, in initial inventory: False)
- dovel-ai/darwin-test-lossless-claw (round 1, via github-issues, in initial inventory: False)
- edlsh/guildmas-naughty-or-nice (round 1, via github-issues, in initial inventory: False)
- eitri-edd/AI-PDLC (round 1, via github-issues, in initial inventory: False)
- evigauge-org/community (round 1, via github-issues, in initial inventory: False)

## SIL model change candidates

- [model] 12 legitimate source-side revision(s) of existing records were observed in the window (e.g. GHSA-q92j-grw3-h492 changed references, references_count at 2026-12-20T21:36:09+00:00). The six SIL phenomena describe loss and its fate, not a correct upstream change that consumers must follow; candidate model element: 'revision' as a source event distinct from loss.

## Open questions

- [missing_explanation] What explains the recorded change in GHSA-5qw8-f2g9-ff29 / affected_db_specific between 2026-07-20T21:23:33+00:00 and 2026-12-19T01:20:37+00:00?
- [missing_explanation] What explains the recorded change in GHSA-8579-rgg5-ph2m / references_count between 2026-07-20T21:23:11+00:00 and 2026-12-19T01:23:10+00:00?
- [missing_explanation] What explains the recorded change in GHSA-q92j-grw3-h492 / references between 2025-11-03T21:33:11+00:00 and 2026-12-20T21:30:25+00:00?
- [missing_explanation] What explains the recorded change in GHSA-8579-rgg5-ph2m / references between 2026-07-20T21:23:11+00:00 and 2026-12-19T01:23:10+00:00?
- [missing_explanation] What explains the recorded change in GHSA-vmf9-xx9w-86wx / references between 2026-07-20T21:23:59+00:00 and 2026-12-19T01:21:47+00:00?
- [missing_explanation] What explains the recorded change in GHSA-xrf5-hv85-5f65 / references_count between 2026-10-21T15:39:56+00:00 and 2026-12-20T21:30:23+00:00?
- [missing_explanation] What explains the recorded change in GHSA-f5p7-fm92-q7hr / references_count between 2026-12-11T12:30:32+00:00 and 2026-12-20T21:30:26+00:00?
- [missing_explanation] What explains the recorded change in GHSA-pc2w-7g9p-pr43 / references_count between 2026-12-18T06:30:43+00:00 and 2026-12-20T21:30:28+00:00?
- [expected_variation] What explains the recorded change in CVE-2026-48710 / epss_percentile between 2026-08-29T00:00:00+00:00 and 2026-09-29T00:00:00+00:00?
- [missing_explanation] What explains the recorded change in GHSA-3mg7-wf33-wpf5 / references between 2026-12-18T06:30:49+00:00 and 2026-12-20T21:30:29+00:00?
- [missing_explanation] What explains the recorded change in GHSA-5qw8-f2g9-ff29 / references between 2026-07-20T21:23:33+00:00 and 2026-12-19T01:20:37+00:00?
- [expected_variation] What explains the recorded change in CVE-2026-48710 / epss_percentile between 2026-09-30T00:00:00+00:00 and 2026-10-30T00:00:00+00:00?
- [missing_explanation] What explains the recorded change in GHSA-8579-rgg5-ph2m / affected_db_specific between 2026-07-20T21:23:11+00:00 and 2026-12-19T01:23:10+00:00?
- [missing_explanation] What explains the recorded change in GHSA-jc8g-4mch-vjcv / references_count between 2026-02-03T15:30:20+00:00 and 2026-12-20T21:30:23+00:00?
- [missing_explanation] What explains the recorded change in GHSA-22cj-m4wf-fv2c / references_count between 2026-07-20T21:23:20+00:00 and 2026-12-19T01:22:23+00:00?
- [expected_variation] What explains the recorded change in CVE-2026-48710 / epss_percentile between 2026-09-29T00:00:00+00:00 and 2026-09-30T00:00:00+00:00?
- [missing_explanation] What explains the recorded change in GHSA-22cj-m4wf-fv2c / affected_db_specific between 2026-07-20T21:23:20+00:00 and 2026-12-19T01:22:23+00:00?
- [missing_explanation] What explains the recorded change in GHSA-vmf9-xx9w-86wx / affected_db_specific between 2026-07-20T21:23:59+00:00 and 2026-12-19T01:21:47+00:00?
- [missing_explanation] What explains the recorded change in GHSA-f5p7-fm92-q7hr / references between 2026-12-11T12:30:32+00:00 and 2026-12-20T21:30:26+00:00?
- [missing_explanation] What explains the recorded change in GHSA-q6gm-wm39-84ch / references_count between 2025-11-14T18:31:21+00:00 and 2026-12-20T21:30:23+00:00?
- [missing_explanation] What explains the recorded change in GHSA-6wrv-26wj-mm4c / references between 2026-11-30T15:32:21+00:00 and 2026-12-20T21:30:30+00:00?
- [missing_explanation] What explains the recorded change in GHSA-vmf9-xx9w-86wx / references_count between 2026-07-20T21:23:59+00:00 and 2026-12-19T01:21:47+00:00?
- [missing_explanation] What explains the recorded change in GHSA-jc8g-4mch-vjcv / references between 2026-02-03T15:30:20+00:00 and 2026-12-20T21:30:23+00:00?
- [missing_explanation] What explains the recorded change in GHSA-6wrv-26wj-mm4c / references_count between 2026-11-30T15:32:21+00:00 and 2026-12-20T21:30:30+00:00?
- [missing_explanation] What explains the recorded change in GHSA-22cj-m4wf-fv2c / references between 2026-07-20T21:23:20+00:00 and 2026-12-19T01:22:23+00:00?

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
- BALLM: not_configured (ANTHROPIC_API_KEY not set; no proposals were generated and none were substituted)
- BALLM: not_configured (ANTHROPIC_API_KEY not set; no proposals were generated and none were substituted)
- BALLM: not_configured (ANTHROPIC_API_KEY not set; no proposals were generated and none were substituted)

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
- r1 search github-issues `"severity mismatch" CVE` → observed
- r1 read_issue None `https://github.com/edlsh/guildmas-naughty-or-nice/issues/12` → observed
- r1 search github-issues `"wrong version range" GHSA` → observed
- r1 read_issue None `https://github.com/ChematWalid/cod-commerce/issues/614` → observed
- r1 read_issue None `https://github.com/OWASP/cve-lite-cli/issues/1838` → observed
- r1 lookup advisory `GHSA-2792-x8v5-77wp` → observed
- r1 lookup epss-date `CVE-2026-48710@2026-10-30` → observed
- r1 lookup epss-date `CVE-2026-48710@2026-09-29` → observed
- r1 search github-issues `CVE-2026-47378` → observed (gap carried:e8bdd7b8cb…)
- r1 search github-issues `GHSA-22cj-m4wf-fv2c` → observed (gap carried:069c9a2e59…)
- r1 read_issue None `https://github.com/benggri/cve-monitoring/issues/33` → observed (gap carried:069c9a2e59…)
- r1 read_issue None `https://github.com/evigauge-org/community/issues/192` → observed (gap carried:069c9a2e59…)
- r1 search github-issues `GHSA-3924-r96c-gp9w` → observed (gap carried:16157b0cff…)
- r1 read_issue None `https://github.com/Jybbs/scotch/issues/231` → observed (gap carried:16157b0cff…)
- r1 read_issue None `https://github.com/dennislee928/AgentForge-Guard/issues/34` → observed (gap carried:16157b0cff…)
- r1 search github-issues `GHSA-3mg7-wf33-wpf5` → no_result (gap carried:6ee7259f16…)
- r1 search github-issues `GHSA-5qw8-f2g9-ff29` → observed (gap carried:c752e9fcea…)
- r1 read_issue None `https://github.com/evigauge-org/community/issues/60` → observed (gap carried:c752e9fcea…)
- r1 search github-issues `GHSA-6wrv-26wj-mm4c` → no_result (gap carried:4ca42fadf5…)
- r1 search github-issues `GHSA-8579-rgg5-ph2m` → observed (gap carried:e54119d476…)
- r1 search github-issues `GHSA-f5p7-fm92-q7hr` → no_result (gap carried:a252cf4d09…)
- r1 search github-issues `GHSA-jc8g-4mch-vjcv` → no_result (gap carried:11fdef684f…)
- r1 search github-issues `GHSA-mrhx-c7xc-m3w5` → observed (gap carried:9f38c9519f…)
- r1 read_issue None `https://github.com/RegistrumUK/n8n-nodes-registrum/issues/6` → observed (gap carried:9f38c9519f…)
- r1 read_issue None `https://github.com/rahmed12/socialMediaHarvester/issues/169` → observed (gap carried:9f38c9519f…)
- r1 search github-issues `GHSA-pc2w-7g9p-pr43` → no_result (gap carried:9768c4eab7…)
- r1 search github-issues `GHSA-q6gm-wm39-84ch` → no_result (gap carried:946f8e8a1b…)
- r1 search github-issues `GHSA-q92j-grw3-h492` → no_result (gap carried:a5b207ac98…)
- r1 search github-issues `GHSA-rfgr-cjwv-66j6` → observed (gap carried:db7c4c67fe…)
- r1 read_issue None `https://github.com/hunorbalint14-jpg/AI-Garage/issues/711` → observed (gap carried:db7c4c67fe…)
- r1 read_issue None `https://github.com/app-sciences/notedude_mcp/issues/66` → observed (gap carried:db7c4c67fe…)
- r1 search github-issues `GHSA-vmf9-xx9w-86wx` → observed (gap carried:6282b39574…)
- r1 read_issue None `https://github.com/mahmoudhajripm/repo-guard/issues/12` → observed (gap carried:6282b39574…)
- r1 search github-issues `GHSA-xrf5-hv85-5f65` → no_result (gap carried:e0aafdf7cb…)
- r2 lookup history `GHSA-vv34-hm2r-7h59` → observed (gap gap:fcee7f7a296a28…)
- r2 lookup history `GHSA-q84f-53jg-9ppm` → observed (gap gap:6d4a639e09b473…)
- r2 lookup history `GHSA-3pfc-79r8-p8r7` → observed (gap gap:20c7b6e360c56f…)
- r2 lookup history `GHSA-37mm-jp7f-64jp` → observed (gap gap:46dddc242ada90…)
- r2 lookup history `GHSA-8qpj-27x8-pwpq` → observed (gap gap:fd71d8fc8e6042…)
- r2 lookup history `GHSA-9j5h-q8xc-hppq` → observed (gap gap:32d63218357be5…)
- r2 lookup history `GHSA-8579-rgg5-ph2m` → observed (gap gap:074f050dc37356…)
- r2 lookup history `GHSA-8w5h-q76f-7mc7` → observed (gap gap:ffc8cebcce691d…)
- r2 lookup cve `CVE-2024-56544` → observed (gap gap:c016d2a0bf3de9…)
- r2 lookup cve `CVE-2025-27407` → observed (gap gap:8fafada1908c65…)
- r2 lookup cve `CVE-2025-38039` → observed (gap gap:d4055a8e50215d…)
- r2 lookup cve `CVE-2025-39965` → observed (gap gap:d4296aeaad27d1…)
- r2 lookup cve `CVE-2026-107176` → observed (gap gap:04fab659edd2f2…)
- r2 lookup cve `CVE-2026-120194` → observed (gap gap:7137d819232774…)
- r2 lookup cve `CVE-2026-133879` → observed (gap gap:25cc08c7eb1310…)
- r2 lookup cve `CVE-2026-139194` → observed (gap gap:399bd7121f9cb6…)
- r2 lookup nvd `CVE-2024-56544` → no_result (gap gap:c016d2a0bf3de9…)
- r2 lookup nvd `CVE-2025-27407` → no_result (gap gap:8fafada1908c65…)
- r2 lookup nvd `CVE-2025-38039` → no_result (gap gap:d4055a8e50215d…)
- r2 lookup nvd `CVE-2025-39965` → no_result (gap gap:d4296aeaad27d1…)
- r3 lookup history `GHSA-22cj-m4wf-fv2c` → observed (gap gap:fd6247933b9922…)
- r3 lookup history `GHSA-vmf9-xx9w-86wx` → observed (gap gap:ae302dd5acda38…)
- r3 lookup history `GHSA-5qw8-f2g9-ff29` → observed (gap gap:fca58163d1fe4f…)
- r3 lookup cve `CVE-2026-56832` → observed (gap gap:ad782a13c3e7ed…)
- r3 lookup nvd `CVE-2026-56832` → no_result (gap gap:ad782a13c3e7ed…)
- r3 lookup nvd-history `CVE-2026-56832` → no_result (gap gap:ad782a13c3e7ed…)
- r3 lookup osv `GHSA-8579-rgg5-ph2m` → observed (gap gap:ad782a13c3e7ed…)
- r3 lookup osv `PYSEC-2026-3506` → observed
- r3 search github-commits `CVE-2026-56832` → no_result (gap gap:ad782a13c3e7ed…)
- r3 search github-commits `GHSA-8579-rgg5-ph2m` → observed (gap gap:ad782a13c3e7ed…)
- r3 search github-issues `CVE-2026-56832` → observed (gap gap:ad782a13c3e7ed…)
- r3 read_issue None `https://github.com/HuggerHustle/ai-radar/issues/466` → observed (gap gap:ad782a13c3e7ed…)
- r3 lookup nvd `CVE-2026-107176` → no_result (gap gap:04fab659edd2f2…)
- r3 lookup nvd `CVE-2026-120194` → no_result (gap gap:7137d819232774…)
- r3 lookup nvd `CVE-2026-133879` → no_result (gap gap:25cc08c7eb1310…)
- r3 lookup nvd `CVE-2026-139194` → no_result (gap gap:399bd7121f9cb6…)
- r3 lookup nvd-history `CVE-2024-56544` → no_result (gap gap:c016d2a0bf3de9…)
- r3 lookup nvd-history `CVE-2025-27407` → no_result (gap gap:8fafada1908c65…)
- r3 lookup nvd-history `CVE-2025-38039` → no_result (gap gap:d4055a8e50215d…)
- r3 lookup nvd-history `CVE-2025-39965` → no_result (gap gap:d4296aeaad27d1…)
- r3 lookup nvd-history `CVE-2026-107176` → no_result (gap gap:04fab659edd2f2…)
- r4 lookup cve `CVE-2026-56833` → observed (gap gap:ec85e291d909cd…)
- r4 lookup cve `CVE-2026-56836` → observed (gap gap:2d8b66b04a7632…)
- r4 lookup cve `CVE-2026-57112` → observed (gap gap:bccae6cb603f5b…)
- r4 lookup nvd `CVE-2026-56833` → no_result (gap gap:ec85e291d909cd…)
- r4 lookup nvd `CVE-2026-56836` → no_result (gap gap:2d8b66b04a7632…)
- r4 lookup nvd `CVE-2026-57112` → no_result (gap gap:bccae6cb603f5b…)
- r4 lookup nvd-history `CVE-2026-56833` → no_result (gap gap:ec85e291d909cd…)
- r4 lookup nvd-history `CVE-2026-56836` → no_result (gap gap:2d8b66b04a7632…)
- r4 lookup nvd-history `CVE-2026-57112` → no_result (gap gap:bccae6cb603f5b…)
- r4 lookup osv `GHSA-22cj-m4wf-fv2c` → observed (gap gap:ec85e291d909cd…)
- r4 lookup osv `GHSA-5qw8-f2g9-ff29` → observed (gap gap:2d8b66b04a7632…)
- r4 lookup osv `GHSA-vmf9-xx9w-86wx` → observed (gap gap:bccae6cb603f5b…)
- r4 lookup osv `PYSEC-2026-3499` → observed
- r4 lookup osv `PYSEC-2026-3502` → observed
- r4 lookup osv `PYSEC-2026-3521` → observed
- r4 lookup osv `PYSEC-2026-3534` → observed
- r4 search github-commits `CVE-2026-56833` → no_result (gap gap:ec85e291d909cd…)
- r4 search github-commits `CVE-2026-56836` → no_result (gap gap:2d8b66b04a7632…)
- r4 search github-commits `CVE-2026-57112` → observed (gap gap:bccae6cb603f5b…)
- r4 search github-commits `GHSA-22cj-m4wf-fv2c` → observed (gap gap:ec85e291d909cd…)
