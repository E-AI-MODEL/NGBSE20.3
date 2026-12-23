# Public source discovery: an OSINT capability experiment

## Scope and pinned inputs

This experiment extends the domain-independent research engine, not the SIL-specific pipeline or the Studio. The reviewed NGBSE baseline is `abe9474f46ad8dbd976ba674055d6fdd9c93deb5` (main, no open pull requests at initial inspection). The reference catalogue is [Awesome OSINT at a31c2c688f855732e59edd3e5ba6a7f89ee1898f](https://github.com/jivoi/awesome-osint/tree/a31c2c688f855732e59edd3e5ba6a7f89ee1898f). The entire README was inventoried structurally: 1,779 lines, 75 category headings, 1,405 bullet rows with standard HTTP(S) Markdown links, 1,409 link occurrences and 1,377 exact distinct URLs. These are counts of the pinned document, not independently verified sources. Different URLs can identify the same service. Not all 1,377 links were visited; this is a targeted capability experiment, not an exhaustive service-by-service verification.

The catalogue README declares CC BY-SA 4.0; it has no standalone LICENSE at this revision. No list, wording, code, collection, submodule or dependency is copied. The upstream link documents discovery provenance; individual provider terms govern use of provider results. Source metadata below is independently authored. No run retrieves or depends on the catalogue.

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
| PubMed ESearch | New capability, implemented; live validation pending | PubMed IDs from biomedical/health and related scholarship. Adds candidate coverage outside DataCite and encyclopaedia. ESearch returns IDs, not evidence or complete metadata. |
| Crossref Works | New capability, implemented; live validation pending | Independently identified complement, not listed in this catalogue. Publisher/depositor DOI metadata candidate discovery, different coverage from DataCite. Shared DOI/origin is not independent confirmation. |
| Wayback CDX | Requires further validation | Capture-index timestamps and digest metadata aid history. A capture date is not change date. Unknown practical rate/availability and replay URLs need an explicit route, not relaxed transport. [First-party documentation](https://github.com/internetarchive/wayback/blob/master/wayback-cdx-server/README.md). |
| UK data.gov.uk CKAN | Requires further validation | Official dataset catalogue with organisations and dataset licences. Package search and query-based record retrieval need a typed route; not an arbitrary URL. [Official API documentation](https://guidance.data.gov.uk/get_data/api_documentation/). |
| World Bank Indicators | Requires further validation | Structured time series and source organisation; historical values are not archived versions. [API](https://datahelpdesk.worldbank.org/knowledgebase/articles/889392-about-the-indicators-api), [dataset-specific licences](https://datacatalog.worldbank.org/public-licenses). |
| Eurostat API | Requires further validation | Current-version dataset API; periodic local snapshots could provide revision evidence, not retrospective versions. [Official API scope](https://ec.europa.eu/eurostat/web/user-guides/data-browser/api-data-access/api-introduction). |
| SEC EDGAR | Requires further validation | First-party indexed filings, issuer statements not independently corroborated; 10 req/s fair-access and identifiable agent. [Official API](https://www.sec.gov/search-filings/edgar-application-programming-interfaces). |
| Exa and Firecrawl | Optional external integration | Existing receipt imports retained; paid/access-limited live backend integration not necessary here. |
| Search and historical research techniques | Research reference only | Inform gap hypotheses and controlled source selection, not automatic executable instructions. |
| Automatic personal enrichment, private credential/breach lookup and infrastructure probing | Rejected from this expansion | Neither needed for the non-personal public-research experiment nor compatible with bounded, rights-respecting source selection. |

Provider docs were independently reviewed on 2026-12-23. These are 2 implemented new adapters, **0 newly proven live integrations locally**. No assertion that all listed contributions are independently corroborating or automatically relevant.

## Implemented experiment and boundaries

`python -m ngbse.explore sources` lists the five explicitly selectable native adapter IDs without the network. The existing `PROVIDERS` map remains the dispatch authority. The additional route metadata includes provenance, documentation, authentication, rate, source-family caveats and validation status. Existing ledger sources, candidates, attempts and capture schemas are unchanged. No automatic source promotion.

* [NCBI ESearch](https://www.ncbi.nlm.nih.gov/books/NBK25499/) keyless, up to three requests/s for anonymous use. This adapter makes one bounded search call and spaces calls at least 0.35 seconds in its process. The official [usage policies](https://www.ncbi.nlm.nih.gov/home/about/policies/) and content rights apply; production/shared-IP deployments need additional centrally coordinated limits and the recommended provider identification/contact configuration. The result is a PMID record reference, not an invented title or a publication claim.
* [Crossref REST API](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) keyless list requests spaced at least 1.05 seconds per process, concurrency one; [public rate policies](https://www.crossref.org/blog/announcing-changes-to-rest-api-rate-limits). Request only DOI and title. Record references are built from strict static-safe DOI syntax, not provider-supplied links. [Metadata terms](https://www.crossref.org/documentation/retrieve-metadata/) distinguish abstracts and other copyrighted content; do not redistribute retrieved raw records without rights review. [Index date semantics](https://www.crossref.org/documentation/retrieve-metadata/rest-api/tips-for-using-the-crossref-rest-api/) differ from original publication or content revision dates.
* Existing public transport remains authoritative: no redirects, no ambient keys, approved public DNS/TLS origin, bounded response and query sizes. Malformed pages fail; malformed rows and duplicates are accounted for by existing discovery. No retries on rate limit or unavailable endpoints. One run cannot coordinate other processes or other clients sharing an IP; do not parallelise against provider limits.
* Search and retrieved content are untrusted metadata/data; no interpreter or model follows instructions in text. Existing document retrieval is explicit, bounded and separate from search. Generic public document capture may contain public author attribution; do not use sensitive personal queries or republish raw captures. Identifiers and titles are leads, not verified claims. URLs are deduplicated exactly, not semantically across providers or identifiers.

Examples:

    python -m ngbse.explore run "urban tree canopy heat mortality" urban.sqlite --scope "Public scholarly metadata" --public --provider datacite-metadata --provider pubmed --actions 4 --hits 1
    python -m ngbse.explore run "software vulnerability advisory disclosure communication" advisory.sqlite --scope "Public scholarly metadata" --public --provider datacite-metadata --provider crossref --actions 4 --hits 1

These are source-discovery queries for public scholarship, not vulnerability searches or analyses of an individual service. No new historical reconstruction, automatic source selection, automatic catalogue scanner, semantic independence classifier or comprehensive catalogue registry is claimed. They require a separate measured improvement to the gap pipeline. The existing engine can use alternative providers when one fails, but a failed or empty search is not proof of absence. Current gap detector does not count all failed index searches as formal gaps; the explicit attempts and coverage statuses must be inspected. This is an observed internal research blindspot, not corrected by merely adding sources.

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

All eight searches returned `unreachable`, with stop reason `no_approved_followup`; direct transport diagnostics indicated local DNS failures. This establishes graceful failure, not provider outage or improvement in detection. It produced no new facts or relevant evidence, and no meaningful relevance/precision comparison can be claimed. Each replay equalled its original report. The optional GitHub PR comparison is scoped to this branch; it can provide independent network observations but does not make live errors count as a test success of capability. Existing SIL tests remain regressions, not a new live SIL case.

Tests include controlled replay, malformed/duplicate JSON, missing fields, status distinctions, static-safe URLs, no payload URL following, keyless bounded parameters, inventory without network, and the equal-budget fixture. The explicit local comparison demonstrates that no access to Awesome OSINT is required. The catalogue is never contacted by adapter code, even when individual providers fail. No new package, secret, fork, submodule or account dependency.

Remaining: individual catalogue source validation, independent semantic relevance review, real public-source historical/version comparison, genuine independent corroboration, precision/recall and longitudinal benchmark, production cross-process rate control, optional reviewed catalogue intake and a formal coverage-gap capability. No claim of completion of these items is made.
