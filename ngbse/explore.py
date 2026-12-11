"""Explicit keyless public exploration; no model or secret required."""
import argparse
import json

from .discovery_adapters import datacite_sources, datacite_metadata, wikipedia
from .ledger import Ledger
from .orchestrator import Policy, execute, report

PROVIDERS = {"datacite": datacite_sources, "datacite-metadata": datacite_metadata, "wikipedia": wikipedia}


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
    run.add_argument("--actions", type=int, default=6)
    run.add_argument("--hits", type=int, default=5)
    inspect = commands.add_parser("inspect")
    inspect.add_argument("journal")
    args = parser.parse_args()
    if args.command == "inspect":
        result = report(Ledger(args.journal))
    else:
        policy = Policy(max_actions=args.actions, max_rounds=1, hits_per_search=args.hits)
        result = execute(Ledger.create(args.journal), args.question, scope=args.scope,
                         providers={name: PROVIDERS[name] for name in args.provider},
                         policy=policy, open_discovery=True, structured_research=args.structured)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
