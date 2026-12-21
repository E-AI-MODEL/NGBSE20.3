# Chain-wide discovery

KEV is a historical discovery case, not the default research target. Treat the 17 functions, six phenomena, actor inventory and edges as revisable hypotheses. Investigate both gaps within the model and gaps in the model itself.

Initial non-exhaustive candidate inventory (not findings, rankings, or verified integration paths):

| Area | Candidates |
|---|---|
| Scanning | Grype, Trivy, Snyk, Clair, OSV-Scanner |
| Enterprise vulnerability management | Tenable, Qualys, Rapid7, Greenbone |
| Endpoint | Wazuh, Microsoft Defender, CrowdStrike, SentinelOne |
| Software supply chain | Dependabot, Renovate, Dependency-Track, Mend, JFrog, Black Duck |
| Cloud | Wiz, Prisma Cloud, Aqua Security, Orca Security |
| Intelligence | NVD, CISA, FIRST, OSV, GitHub Advisory Database, VulnCheck |
| Vendors and distribution | Microsoft, Red Hat, Ubuntu, Debian, Cisco, VMware |
| National coordination | NCSC-NL, BSI, CERT-FR, CERT-In, CISA |
| Standards and exchange | CVE, CVSS, EPSS, CSAF, VEX, CycloneDX, SPDX, OVAL |

Discover actual roles, dependencies, interfaces and versions from primary documentation before asserting an edge. A product can occupy several functions. Include commercial and open-source systems, positive controls, successful correction and intentionally different semantics. Do not equate inaccessible proprietary internals with a defect.

Use matched vulnerability, asset, version, configuration, policy and observation time when comparing peers. Trace source lineage, normalization, enrichment, ingestion, persistence, alerting, decision, remediation and verified state where applicable. Compare refresh and correction behavior; preserve null results and alternative explanations. Avoid claiming operational impact from scanner output alone.

Use existing NGBSE ledger, gap detection, seed planning and authorized collectors. BALLM proposes missing actors, edges, counterexamples and new questions; it cannot validate or authorize them. Blindspot technical review checks the evidence boundary. Record unknowns and revisit them. Public search requires explicit scope and approved providers. No production testing or access to private systems without separate authorization.

Selection should be justified by documented role, comparable interface, source accessibility and relevance to an open gap, not brand prominence alone. Expand beyond this inventory whenever evidence suggests a missing function or relationship. This is a research agenda, not completed source collection or product testing.

## Implemented routes (pipeline, December 2026)

Executable read-only routes: GitHub Advisory Database (REST and git history), CISA KEV (mirror history in JSON, CSV, the cisa.gov feed), CVE Program records in git (`CVEProject/cvelistV5`), NVD CVE 2.0 (also by CNA source) and change history, GitHub issue/PR/commit search and issue reads, OSV.dev, CVE Services, FIRST EPSS (current and dated series), static-path web documents, and Exa/Firecrawl when keyed. Parties are not taken from this inventory. A repository becomes a party only when a dated issue or commit names a tracked advisory identifier; `in_initial_inventory` shows whether it was in the list above. Lineage edges used for comparisons are declared in `sil-config.json`, each with a documentation link. Mentions found at runtime remain relation hypotheses. Commercial products in the table have no public data route here; they appear only through public issues or documentation that a run discovers.
