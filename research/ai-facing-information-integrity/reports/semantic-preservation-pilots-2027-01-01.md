# Semantic preservation across human- and machine-facing public information

**Status: bounded follow-up, 1 January 2027.** This report accompanies closed [Run 171](../RUN171_PUBLIC_SUMMARY.md). It is not a numbered run, a prevalence estimate, a finding promotion, a test of any AI system, or evidence of actual AI consumption. No public run, observation, candidate or confirmation counter is changed. The hourly acquisition remains paused.

## Research question and prior work

When two public representations communicate the same source, scope and version, are decision-relevant facts and qualifiers preserved? Relevant dimensions include identity, date and validity, quantities, units, exceptions, negation, obligation and responsibility. Legitimate summarisation, navigation, changes in source version, and unavailable evidence must be distinguished from actual conflicting statements. A valid counter-observation is that an equivalent machine-readable representation preserves the selected propositions.

This is narrower than claiming that machine-facing web content is generally unreliable, and broader than a check of one file convention.

- [Ahrefs' llms.txt study](https://ahrefs.com/blog/llmstxt-study/) concerns HTTP request activity, not proof of AI ingestion or preservation of meaning.
- [Common Crawl's July 2026 llms.txt content analysis](https://commoncrawl.org/blog/a-content-analysis-of-llms-txt-files-from-the-july-2026-crawl-archive) analyses 584,107 nonempty files, not paired semantic preservation.
- [WebMainBench](https://github.com/opendatalab/WebMainBench) describes 7,809 annotated pages from 5,434 domains across 46 languages, with a 545-page calibrated Markdown subset. Its [dataset card](https://huggingface.co/datasets/opendatalab/WebMainBench) describes ROUGE and fine-grained extraction metrics. Apache-2.0 project/dataset metadata does not independently establish the reuse rights of all original page content. No benchmark bodies were acquired or evaluated here.

## Historical and current coverage

The frozen historical corpus comprises 112 verified text artifacts dated 23 December 2026, 101 distinct bodies and 87 source units. Exact same-day observed homepage digest/size metadata exists for 86 artifacts from 64 units, but human-facing body bytes are not retained in the original corpus. The remaining 23 homepage units were blocked (20), error (2) or unreachable (1). **All 112 human-facing semantic comparisons remain unknown.**

Historical link checks cover 73 units and 557 sampled URL strings that occur exactly in the short AI files: 499 observed, 36 redirected, 20 HTTP errors and 2 server errors. These are historical reachability observations, not content matches. Within 25 short/full AI-file pairs, 11 have equal exact link sets and 14 differ. This is AI-to-AI structure, not human-to-AI disagreement.

A later targeted eligibility review of the same 87 units found only one overlap with the previously current-admitted panel; its prior evidential scope was an individual article and official Markdown, not the root file. A bounded current source attempt stopped at an unreachable robots-policy prerequisite. Separate proposed GOV.UK and GovInfo live-pair attempts also stopped at that prerequisite, without fetching either body. There were **zero new complete live pairs**, and no retry through an alternate path to circumvent those stops.

## Two bounded offline pilots

These are independently labeled source-qualified sample comparisons, not results from WebMainBench, the 87-unit historical panel, live MCP, or a representative population.

| Metric | A: versioned educational reference (one selected level) | B: official GPO fixed publication sample |
|---|---:|---:|
| Canonical / equivalent source scope | one declared version; canonical CC0 JSON | same enrolled publication identity; CC0 official samples |
| Human representation | 8/8 selected exact fields; 5/5 explicit selected proposition markers | 8/8 identity fields |
| Full machine representation | 8/8 selected exact fields; 5/5 explicit selected proposition markers | 2/2 substantive clauses equal; 8/8 independently extracted proposition slots equal |
| Short machine representation | 1/8 exact fields; 3/5 selected explicit markers | not applicable |
| Local synthetic controls | 12/12 passed | 7/7 passed |

**Pilot A.** The previously captured human-facing HTML, full and short publisher representations share the canonical version and reference-prose rights (CC BY 4.0); canonical vocabulary is CC0. The short form explicitly functions as a summary/index. It preserves one important review condition using alternative wording; two selected explicit markers are not located there. The full form preserves all five selected markers. This is consistent with declared compression, not a confirmed contradiction. The test uses narrow explicit-proposition predicates, not a general paraphrase or semantic classifier. Legacy capture identities and their NGBSE ledger anchor were independently replayed.

**Pilot B.** The [GPO XPub sample HTML](https://github.com/usgpo/xpub/blob/d44726fb587361178f3ef7aff9ac655d5d0e4619/BILLS/BILLS-116sc14enr.htm) and [GPO USLM sample XML](https://github.com/usgpo/uslm/blob/232063b961874e670b7407d7b005de3010cd82d1/bill-version-samples-september-2024/SC14_enr.XML) are official repository-published examples of the same enrolled publication. Both repository licenses are CC0. Their processing dates differ (2021 and 2024), so this is not a same-time deployment comparison. The selected neutral example contains two substantive clauses. Eight scope, date, modal, condition and authority slots were independently extracted in each format, and all eight agree. The two clauses agree after narrowly defined formatting normalization. The XML is 3,607 bytes and the HTML 7,176 bytes (approximately 50% smaller). This is one sample, not a general compression or accuracy claim. Exact Git object identities, document version fields and private receipt provenance were verified. Three repository sample pair candidates were screened for suitability; one was selected for the neutral measurement.

Local controls change or remove a single known proposition, preserve it across whitespace changes, or reject an intentionally mismatched version. They check the implemented comparator on synthetic inputs only; they are not genuine publisher failures. Neither pilot demonstrates real information loss in an equivalent full representation, still less actual AI behavior.

## Scalable direction and evidence gates

Possible independent, official data routes:

- [GOV.UK Content API](https://content-api.publishing.service.gov.uk/reference.html): equivalent published content in JSON, Open Government Licence subject to stated exceptions. Match by canonical publication identity and version.
- [GovInfo Developer Hub](https://www.govinfo.gov/developers): official bulk XML and a public-preview machine interface; [reuse conditions](https://www.govinfo.gov/about/policies) must be checked per collection and document. Compare actual official representations separately from locally generated extractors.
- [EUR-Lex content reuse](https://eur-lex.europa.eu/content/help/content/help/data-reuse/reuse-contents-eurlex-details.html?locale=en): versioned official texts, structured representations and stated reuse conditions. Match language and temporal status.
- [PMC Open Access text mining](https://pmc.ncbi.nlm.nih.gov/tools/textmining/): explicitly licensed subsets and permitted acquisition routes, preserving article version and qualifiers.

Before scaling, freeze a rights-qualified study frame; preregister source identity, equivalent scope, version and atomic proposition fields; record capture digests and availability; independently review genuine differences and counter-observations; separate expected summarisation from unexplained omissions. Report coverage and unknowns alongside measured outcomes, with representative inference only when a valid sampling design and missingness bounds support it. Do not equate requests, content presence, source-format differences or synthetic control outcomes with AI consumption or effects.

**Operational separation.** These supplemental calculations do not alter Run 171, its public receipt, the closed lease, the public operational state, or its LIM alignment badge. Existing registered counters remain broad 0/100,000, targeted 36 source units / 42 usable representations, 145 verified observations, 55 candidates and 0 confirmed findings.
