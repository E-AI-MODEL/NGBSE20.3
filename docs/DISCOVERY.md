# Source Discovery

The research question determines the source search. The core engine does not prescribe a domain, provider or index. Discovery records explicit public metadata searches and leads, not verified evidence. The source registry, field lookup and evidence ledger remain separate.

A trusted local caller configures an allowed provider list and a separate discovery budget (1–50 requests per research run). Each search has a query, basis referring to the run or a recorded gap, expectation, claim, observation or seed candidate, and 1–25 results. The attempt is committed before the adapter runs. Identical provider/query requests are not retried automatically. Only one pending discovery is allowed. A failed, empty, partial or interrupted search remains in the journal. This budget is separate from the field-lookup call budget; it counts logical requests, not money or tokens.

    from ngbse.discovery import configure, search, review, register_reviewed
    from ngbse.discovery_adapters import datacite
    configure(ledger, providers=["datacite"], max_searches=3)
    result = search(ledger, datacite, provider="datacite",
                    query="urban tree canopy", basis=["run"], limit=5)

The actual DataCite adapter makes one keyless GET to the reviewed public /dois endpoint, with URL-encoded query parameters and bounded page size. See [DataCite public REST API](https://support.datacite.org/docs/rest-api) and [list query contract](https://support.datacite.org/docs/api-get-lists). It reuses the bounded HTTPS worker, public DNS checks and no-redirect policy. It returns DOI references and titles, not fetched documents. DataCite is an optional scholarly metadata index, not a general web search or mandatory provider.

Connected Exa and Firecrawl response importers parse the observed tool formats (Exa Title/URL text blocks and Firecrawl data.web). They do not execute the connectors themselves; use import_search(ledger, result, provider=..., query=..., basis=..., limit=...). The imported mode distinguishes externally performed search from a backend adapter call. Imported searches are accounted for, but backend limits cannot retrospectively enforce external calls. Malformed tool responses are errors, never fabricated no-results. An explicitly partial response or Firecrawl warning remains partial even when the returned rows are well-formed; a successful page is never exhaustive coverage. No API keys are needed for the imports. Direct paid search adapters and live model-led source/query generation remain open.

Exact candidate URL identity is deduplicated across providers while every distinct search sighting is retained, including title and result index. This is not semantic deduplication or independent corroboration. The initial reference contract accepts HTTPS-shaped URLs with ordinary hostnames, no userinfo, query or fragment; it is syntax validation only, not a DNS/public-access or relevance check. Invalid hits are accounted for by index and reason, not raw content. No snippets, personal profiles or provider error messages are retained. The trusted caller must restrict queries and metadata to authorized, non-sensitive public research material.

A reviewer may shortlist, defer or reject a candidate, with a recorded reason. A shortlisted candidate can be explicitly registered as an unverified source via register_reviewed; this does not establish access, independence or authenticity, create a collector mapping or permit retrieval. A collector still requires explicit trusted configuration and source scope. Review changes do not erase history or automatically revoke an already registered source; runtime permission remains a separate decision. Current review identity is a local declaration, not authenticated user identity.

Live smoke is opt-in via [discovery-probe] on a push or python -m ngbse.discovery_smoke. It tests two non-cybersecurity topics with DataCite. Offline tests cover budget, duplicate sightings, review and registration, connector response formats and failure paths. Relevance and source quality still need human or separately evaluated semantic review. No automatic promotion from search hits to evidence or from model output to network execution.

Minimal title/URL excerpts from connected Exa and Firecrawl searches on 2026-12-11 are replayed as fixtures in tests/test_discovery.py. This checks ingestion of observed formats, not live connector execution by the Python backend.

## Additional public scholarly indexes (capability experiment)

The local CLI also accepts `--provider pubmed` (PubMed ESearch, PMID references) and `--provider crossref` (Crossref Works, DOI metadata references). Neither is enabled implicitly. The search contract, review/admission, evidence ledger and no-redirect transport remain unchanged. Both adapters have controlled coverage tests and observed live index searches; only Crossref document capture was observed in the initial comparison. See [the OSINT capability experiment](OSINT-CAPABILITIES.md) for attribution, catalogue triage, provider limits, comparison and unvalidated work. Use `python -m ngbse.explore sources` for offline native provider metadata.

When an orchestration has configured search providers, its report also includes `discovery_coverage`, derived from the replayed search scope and attempts. Each provider has search count and status counts, including no-result, partial and unavailability outcomes; the report lists incomplete searches by ID and configured providers not attempted. The coverage is never exhaustive. This exposes inaccessible or unsearched indexes even when formal research gaps are zero. No new gap/loss category, absence claim, source promotion or ledger event is introduced.

Once a round has a lead that can be read, at most half of its actions go to searches; indexes left out are listed as not attempted. PubMed records are read as citation and abstract through NCBI EFetch, because the record page answers programs with a bot check. See [the held-out comparison](HELDOUT.md).
