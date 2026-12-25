# Second reading of the exports

- A reading of exports, not new evidence. It says nothing about sources that were not in them.
- No loss, decision or action is established here.

## shown (4)

- **conclusion_against_values** CVE-2026-143945: The export says that the sources agree on the severity, while its own values are GitHub Advisory: critical, OSV.dev: critical, Red Hat: Important, Ubuntu: medium. No task: The values are in the export already; the summary has to read them.
- **conclusion_against_values** CVE-2026-143945: The trace says that no agent is named, while its own values name Claude (Credit, reporter). A name in a credit is an attribution by the source; which action it took is not established. No task: The value is in the export already. What was done can only come from the party that gives the credit.
- **security_signal_missed** CVE-2026-143945: A program at YusukeIt0/dot-link (GitHub issue #651) kept security=false for node v26.15.1, while CVE Program, GitHub Advisory, OSV.dev give v26.15.1 as the first version without CVE-2026-143945. What anyone did with that is not established. Next: task 9a582c7d46bf7708.
- **statement_against_status** CVE-2026-143945: Red Hat calls these release lines not affected in its text, while its product table says otherwise: nodejs20 in Red Hat Hardened Images is “Will not fix”; nodejs20-lts in Red Hat Hardened Images is “Affected”. No task: Only the publisher can say which one holds. The API gives no history of this table.

## candidate (10)

- **advisories_missing** CVE-2026-134923: Red Hat lists 4 of the 14 vendor advisories that the copies together name. Missing: RHSA-2026:122884, RHSA-2026:122885, RHSA-2026:122888, RHSA-2026:122889, RHSA-2026:122892, RHSA-2026:122893, RHSA-2026:122894, RHSA-2026:122895, RHSA-2026:122896, RHSA-2026:122897. It can still be waiting for a refresh. No task: No known route reads the vendor's own record again; run the same question later.
- **primary_text_not_read** CVE-2026-134923: The records point to https://access.redhat.com/security/vulnerabilities/RHSB-2026-022. No run read it, so whether its release lines and mitigations all reached the structured copies is unknown. No task: The engine reads documents of reviewed hosts only; the owner decides whether this host may be added.
- **primary_text_not_read** CVE-2026-143945: The records point to https://nodejs.org/en/blog/vulnerability/december-2026-json-parse-vulnerability. No run read it, so whether its release lines and mitigations all reached the structured copies is unknown. No task: The engine reads documents of reviewed hosts only; the owner decides whether this host may be added.
- **question_without_step** : Round 2 of CVE-2026-143945: 9 questions of the kind claim_evidence got no step. No task: The export does not name the issue behind each question, so the step belongs to the engine itself.
- **question_without_step** : Round 2 of CVE-2026-143945: 4 questions of the kind claim_evidence got no step. No task: The export does not name the issue behind each question, so the step belongs to the engine itself.
- **question_without_step** : Round 3 of GHSA-67vr-v53m-26h2: 2 questions of the kind claim_evidence got no step. No task: The export does not name the issue behind each question, so the step belongs to the engine itself.
- **question_without_step** : Round 3 of CVE-2026-143945: 20 questions of the kind claim_evidence got no step. No task: The export does not name the issue behind each question, so the step belongs to the engine itself.
- **severity_without_reason** CVE-2026-143945: Ubuntu gives “medium” without a score or a reason. It can be a first estimate or an own scale. No task: The publisher's page gives no reason that a known route can read; ask again when it changes.
- **status_outside_text** CVE-2026-143945: Red Hat keeps an open status for a line that its text does not mention: nodejs25 in Red Hat Hardened Images is “Will not fix”. An earlier version of the CVE range can explain it. Next: task 1fc11cb3eb01233f.
- **versions_not_compared** CVE-2026-143945: The list of this CVE record holds 6 versions; the exports hold the affected range of 1. An earlier correction of the range would not show. Next: task 1fc11cb3eb01233f.

## explained (1)

- **own_assessment** CVE-2026-143945: Red Hat scores AC:H where EUVD, GitHub Advisory, OSV.dev, SUSE give AC:L. Its own statement gives the reason.

## agrees (2)

- **range_carried** CVE-2026-143945: CVE Program, EUVD, GitHub Advisory, OSV.dev give the same affected range, each in its own format.
- **severity_carried** CVE-2026-134923: EUVD, GitHub Advisory, Red Hat give the same CVSS base metrics.

## Tasks

- 9a582c7d46bf7708 open: thread  YusukeIt0/dot-link#651, who read this state, and what was done with it
- 1fc11cb3eb01233f open: lookup cve-history CVE-2026-143945, did an earlier CVE range include this line
