"""Explicit keyless public exploration; no model or secret required."""
import argparse
import json

from .discovery_adapters import datacite_sources, datacite_metadata, wikipedia, pubmed, crossref_metadata
from . import archive
from .ledger import Ledger
from .orchestrator import Policy, execute, report, resume

PROVIDERS = {"datacite": datacite_sources, "datacite-metadata": datacite_metadata, "wikipedia": wikipedia,
             "pubmed": pubmed, "crossref": crossref_metadata}


def source_inventory():
    """Describe the existing CLI provider registry; no fetching or trust assignment."""
    records = {
        "datacite": {"name": "DataCite landing/content", "category": "scholarly metadata",
                     "endpoint": "https://api.datacite.org/dois", "status": "existing",
                     "documentation": "https://support.datacite.org/docs/api"},
        "datacite-metadata": {"name": "DataCite DOI records", "category": "scholarly metadata",
                              "endpoint": "https://api.datacite.org/dois", "status": "existing",
                              "documentation": "https://support.datacite.org/docs/api"},
        "wikipedia": {"name": "English Wikipedia", "category": "encyclopaedia",
                      "endpoint": "https://en.wikipedia.org/w/rest.php/v1/search/page", "status": "existing",
                      "documentation": "https://www.mediawiki.org/wiki/API:REST_API"},
        "pubmed": {"name": "PubMed", "category": "scholarly index",
                   "endpoint": "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi",
                   "primary_url": "https://pubmed.ncbi.nlm.nih.gov/",
                   "documentation": "https://www.ncbi.nlm.nih.gov/books/NBK25499/",
                   "terms": "https://www.ncbi.nlm.nih.gov/home/about/policies/",
                   "provenance": "Awesome OSINT a31c2c688f855732e59edd3e5ba6a7f89ee1898f, Academic and Grey Literature",
                   "rate_limit": "3 requests/s public; sequential process-local search spacing 0.35s",
                   "data": ["PMID"], "lineage": "NLM index and publisher-supplied bibliographic metadata",
                   "limitations": "Search returns IDs only. Indexing and publication dates are not archival versions.",
                   "status": "search_live_observed", "validation_run": "51404586939",
                   "document_capture": "citation and abstract through NCBI EFetch; the record page answers programs with a bot check"},
        "crossref": {"name": "Crossref", "category": "scholarly metadata",
                     "endpoint": "https://api.crossref.org/works",
                     "primary_url": "https://www.crossref.org/",
                     "documentation": "https://www.crossref.org/documentation/retrieve-metadata/rest-api/",
                     "terms": "https://www.crossref.org/documentation/retrieve-metadata/",
                     "provenance": "Independently identified complement to DataCite and PubMed; not listed in Awesome OSINT",
                     "rate_limit": "Public 1 list request/s, concurrency 1; sequential process-local search spacing 1.05s",
                     "data": ["DOI", "title"], "lineage": "Depositor/publisher metadata, not necessarily independent",
                     "limitations": "Only static-safe DOI paths; no title as proof or current index date as publication revision.",
                     "status": "search_and_capture_live_observed", "validation_run": "51404586939"}
    }
    return [{"id": name, "authentication": "none", "automatic_activation": False,
             "research_action": "discover_source_candidates", "evidence_status": "unverified",
             **records[name]} for name in sorted(PROVIDERS)]


def main():
    parser = argparse.ArgumentParser(description="Explore public search results and retrieved documents.")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run")
    run.add_argument("question")
    run.add_argument("journal")
    run.add_argument("--scope", required=True)
    run.add_argument("--public", action="store_true", required=True,
                     help="Authorize sending this public question to the chosen indexes and reading their public results")
    run.add_argument("--provider", choices=sorted(PROVIDERS), action="append", required=True)
    run.add_argument("--structured", action="store_true", help="Retain and inspect structured sources and follow declared public version references")
    run.add_argument("--productive", action="store_true",
                     help="Authorize automatic public gap-derived searches using public DOI/host/schema identifiers; no raw values")
    run.add_argument("--weightless", action="store_true",
                     help="With --productive: turn what the read texts leave open into seeds of weight zero that word the next search")
    run.add_argument("--ballm-model", help="Explicitly pause for a selected model; no automatic inference")
    run.add_argument("--ballm-runtime", choices=["webllm", "ollama", "external"], default="webllm")
    run.add_argument("--ballm-jobs", type=int, default=1)
    run.add_argument("--ballm-tokens", type=int, default=1024)
    run.add_argument("--archive-fallback", action="store_true",
                     help="Afterwards, spend the remaining actions on archived copies of pages that were unreachable or redirect elsewhere; "
                          "sends those addresses to web.archive.org and writes JOURNAL.archive")
    run.add_argument("--rounds", type=int, default=None)
    run.add_argument("--actions", type=int, default=6)
    run.add_argument("--hits", type=int, default=5)
    commands.add_parser("sources", help="List local provider metadata without network access")
    inspect = commands.add_parser("inspect")
    inspect.add_argument("journal")
    request = commands.add_parser("request", help="Export the exact pending BALLM request")
    request.add_argument("journal")
    continuation = commands.add_parser("resume", help="Continue a recorded model checkpoint")
    continuation.add_argument("journal")
    decision = continuation.add_mutually_exclusive_group()
    decision.add_argument("--select", help="Explicitly approve one recorded model candidate")
    decision.add_argument("--skip-model", action="store_true")
    args = parser.parse_args()
    if args.command == "sources":
        result = source_inventory()
    elif args.command == "request":
        status = report(Ledger(args.journal)).get("model_handoff", {})
        if status.get("status") != "awaiting_receipt":
            parser.error("No pending BALLM request")
        result = status["request"]
    elif args.command == "resume":
        ledger = Ledger(args.journal)
        config = ledger.read()["state"]["orchestration"].get("model_handoff")
        if not config or any(p not in PROVIDERS for p in config["provider_order"]):
            parser.error("No supported model checkpoint")
        result = resume(ledger, providers={p: PROVIDERS[p] for p in config["provider_order"]},
                        selected_candidate=args.select, skip_model=args.skip_model)
    elif args.command == "inspect":
        result = report(Ledger(args.journal))
    else:
        if args.archive_fallback and args.ballm_model:
            parser.error("--archive-fallback cannot follow a paused model run")
        rounds = args.rounds if args.rounds is not None else (2 if args.productive else 1)
        if args.productive and not args.structured:
            parser.error("--productive requires --structured")
        if args.weightless and (not args.productive or args.ballm_model):
            parser.error("--weightless requires --productive and no --ballm-model")
        if args.productive and rounds < 2:
            parser.error("--productive requires at least two rounds")
        if not args.productive and rounds != 1:
            parser.error("--rounds > 1 requires --productive")
        if args.ballm_model and not args.productive:
            parser.error("--ballm-model requires --productive")
        config = ({"runtime": args.ballm_runtime, "model": args.ballm_model,
                   "max_jobs": args.ballm_jobs, "max_output_tokens": args.ballm_tokens}
                  if args.ballm_model else None)
        policy = Policy(max_actions=args.actions, max_rounds=rounds, hits_per_search=args.hits)
        result = execute(Ledger.create(args.journal), args.question, scope=args.scope,
                         providers={name: PROVIDERS[name] for name in args.provider},
                         policy=policy, open_discovery=True, structured_research=args.structured,
                         productive_research=args.productive, model_handoff=config,
                         weightless_seeds=args.weightless)
        if args.archive_fallback:
            result = {**result, "archive_fallback": archive.recover(Ledger(args.journal), args.journal + ".archive")}
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
