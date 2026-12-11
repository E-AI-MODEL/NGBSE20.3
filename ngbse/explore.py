"""Explicit keyless public exploration; no model or secret required."""
import argparse
import json

from .discovery_adapters import datacite_sources, datacite_metadata, wikipedia
from .ledger import Ledger
from .orchestrator import Policy, execute, report, resume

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
    run.add_argument("--productive", action="store_true",
                     help="Authorize automatic public gap-derived searches using public DOI/host/schema identifiers; no raw values")
    run.add_argument("--ballm-model", help="Explicitly pause for a selected model; no automatic inference")
    run.add_argument("--ballm-runtime", choices=["webllm", "ollama", "external"], default="webllm")
    run.add_argument("--ballm-jobs", type=int, default=1)
    run.add_argument("--ballm-tokens", type=int, default=1024)
    run.add_argument("--rounds", type=int, default=None)
    run.add_argument("--actions", type=int, default=6)
    run.add_argument("--hits", type=int, default=5)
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
    if args.command == "request":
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
        rounds = args.rounds if args.rounds is not None else (2 if args.productive else 1)
        if args.productive and not args.structured:
            parser.error("--productive requires --structured")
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
                         productive_research=args.productive, model_handoff=config)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
