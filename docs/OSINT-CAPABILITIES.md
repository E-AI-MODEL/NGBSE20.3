# Public source discovery: an OSINT capability experiment

## Scope and pinned inputs

This experiment extends native domain-independent discovery and the specialised SIL pipeline, without changing Studio or the 4.1 dossier. The reviewed NGBSE baseline is `abe9474f46ad8dbd976ba674055d6fdd9c93deb5` (main, no open pull requests at initial inspection). The reference catalogue is [Awesome OSINT at a31c2c688f855732e59edd3e5ba6a7f89ee1898f](https://github.com/jivoi/awesome-osint/tree/a31c2c688f855732e59edd3e5ba6a7f89ee1898f). The entire README was inventoried structurally: 1,779 lines, 75 category headings, 1,405 bullet rows with standard HTTP(S) Markdown links, 1,409 link occurrences and 1,377 exact distinct URLs. These are counts of the pinned document, not independently verified sources. Different URLs can identify the same service. Not all 1,377 links were visited; this is a targeted capability experiment, not an exhaustive service-by-service verification.

The catalogue is licensed CC BY-SA 4.0, stated in its README and in `LICENSE.txt` at this revision (an earlier edition of this document wrongly said there was no licence file). No list, wording, code, collection, submodule or dependency is copied. The upstream link documents discovery provenance; individual provider terms govern use of provider results. Source metadata below is independently authored. No run retrieves or depends on the catalogue.

## What the baseline implements

The inspected tree has 1,118 tracked paths, with 39 Python root modules, architecture, canonical theory and previous experiment documentation, scripts, schemas, tests and a separate SIL experiment. The following distinctions are grounded in the actual components, not feature labels:

| Capability | Actual baseline route | State and boundary |
|---|---|---|
| Immutable evidence trail | ledger.py, core.py, engine.py, LEDGER.md, CORE.md | Implemented, replay checks; recorded assertions and model proposals do not establish facts. |
| Gap-driven research and seeds | gaps.py, seeds.py, research.py, semantic.py, GAPS.md, SEEDS.md, RESEARCH.md | Implemented deterministic transitions and evaluation; not unlimited model-led discovery. |
| Native metadata search | discovery.py, discovery_adapters.py, explore.py | Existing DataCite DOI/content leads and English Wikipedia. Source registration unverified; exact URL deduplication retains sightings. |
| Search imports | discovery_adapters.py | Exa/Firecrawl observed response receipts imported explicitly; not native account-backed search. |
| Public collectors | collectors.py, public_catalogs.py, public_transport.py | Explicit configured JSON, public DNS and HTTPS, bounded workers, no ambient credentials/proxies or redirects. |
| Open document research | documents.py, open_contract.py, orchestrator.py | Actual discovery-to-retrieval, source admission and budget journal; HTML/plaintext/JSON extraction, explicit capture status. |
| Structured/historical comparison | structured.py, productive.py, STRUCTURED.md, PRODUCTIVE.md | DataCite DOI and supported URN version relations, structured captures, gap-derived queries. Declared relationships alone do not prove identity or causality. |
| Model participation | ballm.py, handoff.py, model_exchange.py, providers.py | Explicit bounded model checkpoint; provider health is not a research source registry; model output never evidence. |
| Application | experiments/sil-reproduction, SIL tests/dossiers | Independent specialised implementation of security records, history and cross-source comparison; no new SIL-specific source search in this patch. |
| Interface | studio.py, hosted.py, SITES.md | Existing interfaces retained; no new hosted permissions or product features. |
| Evaluation | benchmarks/, tests/, EVALUATION.md, EXPERIMENT-LONGITUDINAL.md | Existing fixtures, replay and opt-in live tests; not comprehensive coverage of external public sources. |

Existing source registrations, admissions and ledger provenance are retained. The local CLI provider registry is extended and described by an offline inventory, rather than introducing a second runtime source registry. Source accessibility and evidence verification remain distinct. Existing historical material, especially CANON.md, KERNEL.md, THEORY7-URN-REGRESSION.md and PRODUCTIVE.md, motivates preserving strict claim/evidence separation and not broadening version interpretation.

## Catalogue triage

Every category was counted; the following category-level triage does not classify each individual URL.

| Structural disposition | Headings | Linked bullet rows |
|---|---:|---:|
| Research reference | 25 | 342 |
| Requires further validation | 17 | 520 |
| Excluded from automatic expansion (scope/privacy/security) | 31 | 533 |
| Historical Web History and Website Capture candidate | 1 | 10 |
| Agentic and LLM OSINT Tools (empty placeholder) | 1 | 0 |
| Total | 75 | 1,405 |

Further-validation categories: Speciality Search (41), Document/Slides (7), File Search (6), Code Search (9), GitHub (6), Academic/Grey (36), Company (53), Geospatial (74), Data/Statistics (72), News (29), News Digest (9), Web Monitoring (38), Other Tools (56), Threat Intelligence (18), Image Search (23), Image Analysis (19), Video Search (24).
Research references span general/national/metasearch/privacy-focused search, clustering, similar sites, blogs/forums, experts/jobs/Q&A, language, fact checking, browsers/offline, infographics, privacy/encryption, OSINT media, related lists, games/music. The excluded categories are not suitable for automatic expansion on this brief: personal identity/contact/profile enrichment, social tracking, breaches and dark-web sources, infrastructure reconnaissance and live threat maps, VPN and search-dork lists. No endpoint-level activation or assertion about all individual resources in those categories was made.

### Individual capability decisions (documented candidate subset)

| Candidate | Disposition | Gain, overlap and constraint |
|---|---|---|
| DataCite DOI/search | Already supported | Existing structured and source discovery; dataset/depositor source family. |
| Wikipedia | Already supported | English secondary index; not independent of cited references. |
| GitHub platform | Already supported (specialised SIL / account health) | GitHub does not become a general code-search capability; no new general repository discovery route. |
| PubMed ESearch | New capability; search observed, capture unconfirmed | PubMed IDs from biomedical/health and related scholarship. Adds candidate coverage outside DataCite and encyclopaedia. ESearch returns IDs, not evidence or complete metadata. |
| Crossref Works | New capability; search and metadata capture observed | Independently identified complement, not listed in this catalogue. Publisher/depositor DOI metadata candidate discovery, different coverage from DataCite. Shared DOI/origin is not independent confirmation. |
| Wayback Machine index and copies | New capability, optional and off by default; live results unstable | Listing of distinct archived contents and exact copies of pages that were unreachable. See [Archived copies](#archived-copies-of-unreachable-pages). [First-party documentation](https://github.com/internetarchive/wayback/blob/master/wayback-cdx-server/README.md). |
| Arquivo.pt | Rejected for now | Not in the catalogue. In [run 51424878730](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/51424878730) its index answered 503 and one of two copy requests timed out. |
| UK data.gov.uk CKAN | Requires further validation | Official dataset catalogue with organisations and dataset licences. Package search and query-based record retrieval need a typed route; not an arbitrary URL. [Official API documentation](https://guidance.data.gov.uk/get_data/api_documentation/). |
| World Bank Indicators | Requires further validation | Structured time series and source organisation; historical values are not archived versions. [API](https://datahelpdesk.worldbank.org/knowledgebase/articles/889392-about-the-indicators-api), [dataset-specific licences](https://datacatalog.worldbank.org/public-licenses). |
| Eurostat API | Requires further validation | Current-version dataset API; periodic local snapshots could provide revision evidence, not retrospective versions. [Official API scope](https://ec.europa.eu/eurostat/web/user-guides/data-browser/api-data-access/api-introduction). |
| SEC EDGAR | Requires further validation | First-party indexed filings, issuer statements not independently corroborated; 10 req/s fair-access and identifiable agent. [Official API](https://www.sec.gov/search-filings/edgar-application-programming-interfaces). |
| Exa and Firecrawl | Optional external integration | Existing receipt imports retained; paid/access-limited live backend integration not necessary here. |
| Search and historical research techniques | Research reference only | Inform gap hypotheses and controlled source selection, not automatic executable instructions. |
| Automatic personal enrichment, private credential/breach lookup and infrastructure probing | Rejected from this expansion | Neither needed for the non-personal public-research experiment nor compatible with bounded, rights-respecting source selection. |

Provider docs were independently reviewed on 2026-12-23. These are 2 implemented new adapters, **0 newly proven live integrations locally**, with both native search routes observed on GitHub Actions and one resulting DOI metadata document captured. No assertion that all listed contributions are independently corroborating or automatically relevant.

## Implemented experiment and boundaries

`python -m ngbse.explore sources` lists the five explicitly selectable native adapter IDs without the network. The existing `PROVIDERS` map remains the dispatch authority. The additional route metadata includes provenance, documentation, authentication, rate, source-family caveats and validation status. Existing ledger sources, candidates, attempts and capture schemas are unchanged. No automatic source promotion.

* [NCBI ESearch](https://www.ncbi.nlm.nih.gov/books/NBK25499/) keyless, up to three requests/s for anonymous use. This adapter makes one bounded search call and spaces calls at least 0.35 seconds in its process. The official [usage policies](https://www.ncbi.nlm.nih.gov/home/about/policies/) and content rights apply; production/shared-IP deployments need additional centrally coordinated limits and the recommended provider identification/contact configuration. The result is a PMID record reference, not an invented title or a publication claim.
* [Crossref REST API](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) keyless list requests spaced at least 1.05 seconds per process, concurrency one; [public rate policies](https://www.crossref.org/blog/announcing-changes-to-rest-api-rate-limits). Request only DOI and title. Record references are built from strict static-safe DOI syntax, not provider-supplied links. [Metadata terms](https://www.crossref.org/documentation/retrieve-metadata/) distinguish abstracts and other copyrighted content; do not redistribute retrieved raw records without rights review. [Index date semantics](https://www.crossref.org/documentation/retrieve-metadata/rest-api/tips-for-using-the-crossref-rest-api/) differ from original publication or content revision dates.
* Existing public transport remains authoritative: no redirects, no ambient keys, approved public DNS/TLS origin, bounded response and query sizes. Malformed pages fail; malformed rows and duplicates are accounted for by existing discovery. No retries on rate limit or unavailable endpoints. One run cannot coordinate other processes or other clients sharing an IP; do not parallelise against provider limits.
* Search and retrieved content are untrusted metadata/data; no interpreter or model follows instructions in text. Existing document retrieval is explicit, bounded and separate from search. Generic public document capture may contain public author attribution; do not use sensitive personal queries or republish raw captures. Identifiers and titles are leads, not verified claims. URLs are deduplicated exactly, not semantically across providers or identifiers.

Examples:

    python -m ngbse.explore run "urban tree canopy heat mortality" urban.sqlite --scope "Public scholarly metadata" --public --provider datacite-metadata --provider pubmed --actions 4 --hits 1
    python -m ngbse.explore run "software vulnerability advisory disclosure communication" advisory.sqlite --scope "Public scholarly metadata" --public --provider datacite-metadata --provider crossref --actions 4 --hits 1

These are source-discovery queries for public scholarship, not vulnerability searches or analyses of an individual service. No new historical reconstruction, automatic source selection, automatic catalogue scanner, semantic independence classifier or comprehensive catalogue registry is claimed. They require a separate measured improvement to the gap pipeline. The existing engine can use alternative providers when one fails, but a failed or empty search is not proof of absence. The original formal gap detector did not count failed index searches: all four native runs had zero formal gaps even though both indexes were unavailable. The patch now adds a replay-derived `discovery_coverage` report alongside, not inside, formal gap classification. It records per-provider status counts, explicit unsearched providers and the IDs/statuses of incomplete searches. A second native run under identical conditions detected two incomplete searches in every arm (eight total); formal gap count stayed zero and all four replays matched. A successful empty page, partial page, inaccessible endpoint and unattempted provider stay distinct; exhaustive coverage is never asserted.

## Falsifiable comparison

The controlled test runs the same synthetic question and same action budget of four, with the same shared baseline provider. Replacing an index returning no results with the PubMed adapter (including a duplicate ID) yields two retrieved fixture documents versus one; duplicate is recorded partial, both sources remain unverified, journal replay agrees. This proves an additional route participates in the existing evidence pipeline under controlled conditions, not real-world relevance or improved false positive rate.

The opt-in live comparison runs exactly two predeclared public questions (urban canopy and scholarly vulnerability-advisory communication) with four actions, one result per search, one round, common DataCite metadata provider, and alternatives Wikipedia versus PubMed/Crossref. This is an equal-budget route comparison, not a population-wide benchmark or complete baseline source mix. It preserves local SQLite journals, reports retrieval URL/capture times/hashes, counters, statuses, elapsed time and replay equality; no raw document passages are published.

    python -m ngbse.osint_smoke new-empty-journal-directory

Local direct native comparison on 2026-12-23:

| Question | Arm | Seconds | Actions | Candidates | Documents | Replay |
|---|---|---:|---:|---:|---:|---|
| Urban canopy | baseline | 0.151 | 2 | 0 | 0 | equal |
| Urban canopy | expanded | 0.136 | 2 | 0 | 0 | equal |
| Advisory communication | baseline | 0.135 | 2 | 0 | 0 | equal |
| Advisory communication | expanded | 0.095 | 2 | 0 | 0 | equal |

All eight searches returned `unreachable`, with stop reason `no_approved_followup`; direct transport diagnostics indicated local DNS failures. This establishes graceful failure, not provider outage or improvement in detection. It produced no new facts or relevant evidence, and no meaningful relevance/precision comparison can be claimed. Each replay equalled its original report. The additional [GitHub PR native comparison](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/51404586939/job/158832528730) ran at commit `78c6c89c701f649f6845a2fae270684fca06edb4`: seven of eight index searches were observed, with one DataCite search unreachable. The four arms replayed exactly.

| Question | Arm | Seconds | Actions | Candidates | Documents |
|---|---|---:|---:|---:|---:|
| Urban canopy | baseline | 6.719 | 4 | 2 | 2 |
| Urban canopy | expanded | 1.928 | 4 | 2 | 1 |
| Advisory communication | baseline | 3.049 | 4 | 2 | 2 |
| Advisory communication | expanded | 14.167 | 3 | 1 | 1 |

PubMed supplied one search hit, but no PubMed document capture was observed; the expanded urban arm did worse on retrieved-document count. Crossref supplied one valid DOI reference during an observed DataCite outage, and retrieved [DOI metadata](https://api.crossref.org/works/10.2139/ssrn.669023) with raw SHA-256 `b1ffc1b6eb674658828775bfbf8d5584ae86c0d932730a34da3b459dfb8e500f`. This is a genuine alternate retrieval path, not proof of query relevance or independent evidence. The two arms use consecutive live requests, not frozen provider snapshots, so transient source failure cannot demonstrate comparative precision or speed superiority. The smoke output is restricted to public references, status, counts, timing and hashes; no raw source text is logged or uploaded. Existing SIL tests remain regressions, not a new live SIL case.

Tests include a replay-derived search-coverage projection with observed, empty, partial, rate-limited, unreachable and unattempted providers, controlled replay, malformed/duplicate JSON, missing fields, status distinctions, static-safe URLs, no payload URL following, keyless bounded parameters, inventory without network, and the equal-budget fixture. The explicit local comparison demonstrates that no access to Awesome OSINT is required. The catalogue is never contacted by adapter code, even when individual providers fail. No new package, secret, fork, submodule or account dependency.

Remaining: individual catalogue source validation, independent semantic relevance review, real public-source historical/version comparison, genuine independent corroboration, precision/recall and longitudinal benchmark, production cross-process rate control, optional reviewed catalogue intake and prospective coverage-gap decision support beyond the recorded search outcomes. No claim of completion of these items is made.

## SIL: coverage by research-chain function

The 17 functions below are verbatim from the [pinned 4.1 JSON chain](../experiments/sil-reproduction/Security_Information_Loss_v4.1_EN.json). These are functions, not a mandatory order; parties may combine them, work in parallel, and repeat them. Existing capabilities represent recorded public sources only. A candidate is not an implemented connector.

| Function | Existing evidence/route | High-value complementary source or limit | This expansion |
|---|---|---|---|
| N01 Discovery | Bounded discovery, GitHub advisory revisions and public metadata | Public coordinated-disclosure reports, scholarly research; no probing | PubMed/Crossref optional index search, not vulnerability discovery |
| N02 Reporting | CVE Program, advisory records, public GitHub mentions | Published vendor/CERT report provenance; private original reports out of scope | NCSC public CSAF tracking, explicitly declared public IDs only |
| N03 Validation and scope | CVE/CNA records, advisory ranges | Vendor CSAF/VEX product semantics; separate documented applicability vs actual deployment | Red Hat VEX document tracking only; no applicability conclusion |
| N04 Remediation development and testing | Published commit history and re-checks, public issue/PR references | Official release and test records; a public commit is not tested deployment | Candidate only; no source-code testing or exploitation |
| N05 Registration and maintenance | CVE Services/cvelistV5, GHSA history, NVD history | CERT/vendor own version metadata, declared revisions | Typed CSAF tracking ID, date, revision history |
| N06 Publication and representation | GHSA, CVE, NVD, OSV, KEV JSON/CSV/public documents | Public NCSC CSAF versus HTML/PDF, vendor VEX profile | NCSC CSAF and Red Hat VEX document identity and exact JSON locators |
| N07 Enrichment and normalization | OSV and NVD metadata, source-family relations | Exact package coordinate and registry/index metadata; don't infer vulnerability equivalence | PyPI and deps.dev exact-version metadata, no advisory matching |
| N08 Threat and severity assessment | FIRST EPSS, CVSS vectors, KEV entries and changes | Public publisher risk-context and explicit scope rules; different scales not loss | No new risk scoring |
| N09 Distribution and ingestion | Public KEV mirror/feed comparisons, GitHub advisory data and downstream public issues | Public CSAF aggregator publication index/change feed, scanner data release metadata | NCSC public route; no automatic ingestion proof |
| N10 Asset identification and matching | Published package-range and CPE representations; not local asset evidence | Package identifiers / ecosystem registry exact version, scanner DB build metadata | Exact public PyPI coordinate only; no local assets/scans |
| N11 Local risk assessment | No private inventory or local risk decisions observed | Owner-authorized local evidence would be required | Outside public metadata experiment |
| N12 Decision and prioritization | Published KEV deadlines, EPSS, public policy references | Distinct actor decisions and context need direct evidence | No new decision inference |
| N13 Instruction and coordination | KEV required action and public coordination/alert text | National advisories, publisher scoped remediation instructions | CSAF document tracking only; no instruction equivalence inference |
| N14 Release and patch delivery | Published advisory/commit metadata; delivery unproven | Primary package registry + separately operated package index and public release timestamps | PyPI exact release and deps.dev index publication fields, no actual delivery claim |
| N15 Execution | No local execution observed | Actor-managed deployment records only within authorization | Not added; no installation/scanning |
| N16 Verification | Published source replay and hash integrity, public follow-up record | Release attestation and public verification statement; actual deployment needs authorised evidence | Exact metadata replay; not deployment verification |
| N17 Feedback and reassessment | Published revisions, withdrawn records, public downstream feedback | Continued public re-assessment records, version history capture | CSAF declared revision timestamps; only current metadata representation, not prior bytes |

### New bounded publication metadata routes

Two additional source families, four concrete routes, use the SIL pipeline's existing `Fetcher`, request cap, static HTTPS transport, capture manifest, native ledger, trace and configured source categories. They are **opt-in exact public record identities**: empty `public_csaf_cases` and `public_release_cases` mean no calls. The engine includes explicit cases in its existing initial task agenda and refuses any undeclared target before network access. No automatic broad search, credential, exploit discovery, product applicability enumeration, asset identification, code download, or external catalogue dependency was added.

| Route | Identity | Observation fields | Source and limitations |
|---|---|---|---|
| ncsc-csaf | Declared NCSC advisory ID + exact already published CVE reference | CSAF tracking ID/version/initial and current release/revision dates/exact CVE linkage | [NCSC public service](https://advisories.ncsc.nl/service.html), [public raw CSAF repository](https://advisories.ncsc.nl/csaf). NCSC deliberately publishes limited technical CVE detail; different scope is not a loss. No restricted API. |
| redhat-vex | Declared public CVE identity, exact Red Hat VEX path | Same document tracking fields; no package status extraction | [Red Hat CSAF/VEX guidelines](https://github.com/RedHatProductSecurity/security-data-guidelines/blob/main/docs/csaf-vex.md). VEX is per CVE, CSAF advisory per released fix. These scopes differ; no inferred equivalence. |
| pypi-release | Declared exact PyPI project and version | Registry release file count, first and last declared upload timestamps | [Official PyPI JSON API](https://docs.pypi.org/api/json/); no artifact downloads. Registry metadata describes publication, not installation. |
| deps-release | Same declared PyPI key | Index version identity and declared publication timestamp | [Official deps.dev v3 API](https://docs.deps.dev/api/v3/); index may derive data from the same registry. No dependency or advisory queries; not independent confirmation. |

New sources are registered unverified with unknown origin. The typed parsers reject unexpected publisher namespace, profile, document ID, version, missing dates or mismatched references; only metadata fields are exported. CSAF field observations carry the raw source hash and JSON path. Package release events are projected separately from native unversioned document captures, not dated field observations. Date arrays and upload counts are derived from the indicated array; no version history bytes are fabricated. Current tracking metadata is not evidence that previous editions were served unchanged. A source access failure and mismatched or unparsed response stay distinct in the trace and capture manifest. No live result is automatically asserted independent, loss, causal propagation, delivered or acted on.

Configure only specific previously published cases, for example:

    "public_csaf_cases": [{"route":"ncsc-csaf","target":"NCSC-2025-0061@CVE-2024-6119"}],
    "public_release_cases": [{"route":"pypi-release","target":"requests@2.32.5"},
                             {"route":"deps-release","target":"requests@2.32.5"}]

Both categories already exist in the default configuration, but the case arrays are empty, so normal runs incur no additional requests. All included case data is publicly documented. The NCSC case comes from the public [advisory and CSAF record](https://advisories.ncsc.nl/csaf/v2/2025/ncsc-2025-0061.json), the Red Hat case is the published documentation's VEX example, and the package case is an exact ordinary public release not selected for a vulnerability. The source capture directory remains local; CI logs only public metadata, timestamps, exact source locators, status and hashes, not raw records or package files.

    python experiments/sil-reproduction/sil_csaf_smoke.py new-local-directory

This command compares each of two already-published advisory records with its NVD publication metadata, and the one exact PyPI release with its deps.dev index metadata. Maximum six logical actions and twelve network requests, no model or new source discovery. Response bytes are captured locally by the existing journal pipeline. Differences between publication and upload/index dates are explicitly labelled distinct publisher-declared values, not verified delivery latency. This is a coverage and provenance experiment, not a claim that more sources improve security detection.

Controlled fixtures validate the two CSAF routes, exact scope gating, mismatch handling, source provenance and unknown origins, exact public metadata release pair and no external links followed; the approved live CI comparison is a separate measurement. The SIL JSON output includes `source_metadata_observations` (CSAF), `release_metadata_evidence` (unversioned registry documents with event dates, exact locators and raw hashes), and `discovery_coverage`; readable Markdown displays recorded fields, not technical detail. Existing 4.1 dossier results are unchanged. That change did not claim that Wayback acquisition, vendor CSAF historical bytes, scanner database checks, source dependence classification, incremental catalogue intake or private operational-chain evidence have been implemented.

Local native SIL comparison: six declared logical lookups, twelve bounded network requests (one retry per unreachable source), all six unreachable in the local network context; no metadata observations, no comparable timestamps. The earlier hosted scholarly experiment did successfully reach additional public providers. The SIL-specific hosted runs are reported below and must be read independently of fixture results. No public source outage or detection improvement is inferred from the local failure.

### Hosted SIL comparison at the previous draft head

[GitHub Actions run 51408074382](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/51408074382/job/158844645863), commit `f40a50686664f8d811706c5c26ab21c2d7ef8f82`, retrieved all six public source records with six direct requests. All three applicable CI jobs passed. The two CSAF routes observed distinct declared tracking and publication dates; the package metadata comparison captured the same published release with sub-second timestamp precision differences.

| Paired publication fields | Left date | Right date |
|---|---|---|
| NVD / NCSC public CSAF | 2024-09-03 16:15:07.177 UTC | 2025-02-14 08:46:28.240775 UTC |
| NVD / Red Hat VEX | 2023-07-24 20:15:10.237 UTC | 2023-07-25 06:30:00 UTC |
| PyPI first upload / deps.dev publishedAt | 2025-08-18 20:46:00.542304 UTC | 2025-08-18 20:46:00 UTC |

The source-byte hashes and exact records are in the linked job log. NCSC and Red Hat publish different scopes from NVD; elapsed dates are not delivery or causality. deps.dev may derive its timestamp from PyPI, so the 0.542304-second difference is consistent with timestamp resolution, not evidence of loss. This proves reachable metadata routes, not improved vulnerability detection. GitHub scholarly source route repeated successfully, with PubMed capture still error and Crossref actual DOI document capture. Three DataCite searches were unreachable; the coverage report exposed them.

**Date-semantics correction:** review of that run found that the first implementation put package upload/publication event dates into the representation version timestamp. That is not supported by the registry data. The corrected path retains the publisher's event timestamp and stores original registry responses as native documents with `version_at: null`. Derived release metadata is recomputed from the raw capture, after verifying the native document identity and SHA-256, with exact JSON pointers and separate event time. Missing/tampered bytes cannot yield a projected metadata row. A controlled test changes registry metadata while keeping the same release event, verifies distinct capture hashes and null representation-version timestamps. The prior run's package field version labels must not be interpreted as historical version evidence. The corrected branch was validated live in [run 51409321055](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/51409321055), commit `0bdc2d95bdb9480bc275fcb82883d17154639385`: all six sources observed in six requests, both package responses recorded with `version_at: null`, and the ledger head and the recomputed release projection equal. PubMed record retrieval still failed and all four DataCite searches were unreachable in that run.

### Archive pointer and declared checksum (Red Hat)

Added after the validation above. With `"public_archive_cases": ["advisories"]` (default: empty, no requests) the pipeline reads two one-line files that Red Hat publishes: the [latest archive pointer](https://security.access.redhat.com/data/csaf/v2/advisories/archive_latest.txt) and the `.sha256` companion of the archive it names. The archive date must be a calendar date inside the fixed file name, the checksum line must name the same file, and both addresses are templates; no address from a response is followed. Each response is a native document with `version_at: null`; `archive_metadata_evidence` in the result is recomputed from the hashed captures. It serves provenance, and the countable event is a recorded document.

Observed live in [run 51414594438](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/51414594438), commit `ca251dbba54971fc259d278896c8d8660b23e69b`: the pointer named `csaf_advisories_2026-12-20.tar.zst`, its companion declared SHA-256 `42853b82d3d921433fdb00d1e2fcb1c724f94a78669589bc61a22cc6f92346a7`, and the projection recomputed from the captures was equal.

What this does not show: the archive itself has no route and is never requested, so its contents, its signature and whether it matches the declared checksum remain unverified. The archive date is not a record revision date, and a published archive is not proof of downstream ingestion. A missing file is stored as `error` in the document journal, which has no separate status for it; `retrieval` in the trace keeps the actual outcome.

Still open for this path: the [provider metadata](https://security.access.redhat.com/data/csaf/v2/provider-metadata.json), the [deletion and change information](https://access.redhat.com/kb/5554431), and acquiring and verifying the archive bytes.

## Archived copies of unreachable pages

The engine already recorded that a page could not be read (`source_access`), but no code then tried another route. `ngbse/archive.py` adds one. It serves provenance (canon invariant 6: failures stay on record) and its countable events are an archive search and a captured document. The ledger and its rules are unchanged.

    python -m ngbse.explore run "question" run.sqlite --scope "..." --public --provider wikipedia --archive-fallback
    python -m ngbse.archive versions https://www.example.org/page versions.sqlite --public
    python -m ngbse.archive inspect run.sqlite.archive

After a finished run, `--archive-fallback` spends only the actions that run left over: one index search per page and at most two copies, the newest content and the content the archive received most often. The copies go into a separate journal that names the head of the run it continues. `versions` lists distinct contents without reading a copy.

Limits:

- Only pages that were `unreachable`, or whose address now redirects to a different page. A redirect is still not followed and keeps the status `blocked`, with the reason `retrieval_redirected`. A refusal (401, 403), a redirect to a sign-in or challenge page (recognised by words in the address) and a rate limit are left alone. So is a redirect to the same page with another scheme, `www` or closing slash, because that page still exists.
- Journals written before this distinction carry `retrieval_blocked` for redirects too; those stay excluded.
- A copy carries the original address as its declared origin, stays `unverified` and has no version date. It is not independent confirmation.
- A different digest means different bytes, possibly only a banner or a script. Ten contents at most from the newest 500 index rows; more is reported as `partial`.
- The archive can refuse an address itself: it answered `blocked` once for the OSVDB page.
- The page address is sent to `web.archive.org`. One request per three seconds in one process, no retries.

### Live comparison on frozen questions

The ten questions in `benchmarks/archive_v1.py` (SHA-256 `d8afffe3bd7dd9d95c3fdb316ebcd8687fe4b3c478b98cd884a2b50523098ef0`) were committed before the route was written and did not change. Both arms share one run and a total of six actions; a question counts as answered when the expected phrase stands in a captured document. One control has no answer, so nine is the maximum.

| Live comparison | Answered without | Answered with | Note |
|---|---:|---:|---|
| [51425767175](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/51425767175) | 2 | 4 | Both SecurityFocus records recovered; two listings lost to a bug in this code |
| [51426469115](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/51426469115) | 2 | 4 | Bug fixed; one SecurityFocus record and the petitions site recovered; four index requests unreachable |
| [51427556866](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/51427556866), first | 2 | 2 | Time limit raised from 8 to 22 seconds; four index requests still unreachable |
| the same run, second | 2 | 2 | Same settings; three index requests unreachable |
| [51428960369](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/51428960369) | 2 | 2 | Same engine code as the second comparison; one listing found but its copy unreachable, other index requests unreachable |
| [51430780814](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/51430780814), first | 2 | 3 | Redirects told apart from refusals; one SecurityFocus record recovered after a redirect |
| the same run, second | 2 | 3 | Freebase recovered |
| the same run, third | 2 | 4 | Freebase and the petitions site recovered |

So five of eight comparisons gained one or two answers and three gained none; none lost an answer. The three with the current code were announced before they ran. Only one of their four extra answers came through a redirect; the others depended on the archive answering in time, so the higher totals are not all due to that change. The longer time limit was not kept, because it showed no benefit. The original sites also answered differently between runs (`unreachable` or `blocked`). What this supports: the route can recover the right page, and it never answered the control for a page that was never published. What it does not support: that it does so dependably, or how often it would help on other questions. The author chose the pages and knew the archive existed, so this is a development set. Every recorded fallback report replayed equal. Reproduce with `python -m benchmarks.archive_compare new-directory`.
