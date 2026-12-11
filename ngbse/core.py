"""Model-free local research CLI. The configuration is trusted operator input."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .collectors import LocalSnapshots, unique_object
from .discovery_adapters import datacite
from .ledger import Ledger
from .orchestrator import DocumentBinding, FieldBinding, FieldExpectation, Policy, execute, report


def run_config(config_path, journal_path, *, enable_datacite=False):
    config_path = Path(config_path).resolve()
    with config_path.open("rb") as stream:
        raw = stream.read(262_145)
    if len(raw) > 262_144:
        raise ValueError("Configuration exceeds 256 KiB")
    config = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
    if (not isinstance(config, dict)
            or set(config) != {"question", "scope", "policy", "documents", "snapshots", "expectations"}
            or any(not isinstance(config[k], list) for k in ("documents", "snapshots", "expectations"))
            or not isinstance(config["policy"], dict)):
        raise ValueError("Invalid local research configuration")
    root = config_path.parent

    def local_file(path):
        if not isinstance(path, str) or not path.strip():
            raise ValueError("Explicit local file path required")
        return (root / path).resolve()

    docs, fields, files, expectations = [], [], {}, []
    for row in config["documents"]:
        if not isinstance(row, dict) or set(row) != {"source_id", "publisher", "reference", "format", "path"}:
            raise ValueError("Invalid document entry")
        docs.append(DocumentBinding(**{k: row[k] for k in ("source_id", "publisher", "reference", "format")},
                                    local_path=local_file(row["path"]), direct=True))
    for row in config["snapshots"]:
        if not isinstance(row, dict) or set(row) != {"source_id", "publisher", "reference", "origin", "path"}:
            raise ValueError("Invalid snapshot entry")
        fields.append(FieldBinding(**{k: row[k] for k in ("source_id", "publisher", "reference", "origin")}))
        files[row["source_id"]] = local_file(row["path"])
    for row in config["expectations"]:
        if (not isinstance(row, dict)
                or set(row) != {"id", "source_ids", "record", "field", "purpose", "type", "min_versions"}
                or not isinstance(row["source_ids"], list)):
            raise ValueError("Invalid expectation entry")
        expectations.append(FieldExpectation(**{**row, "source_ids": tuple(row["source_ids"])}))
    policy = Policy(**config["policy"])
    return execute(Ledger.create(journal_path), config["question"], scope=config["scope"], policy=policy,
                   bindings=docs, field_bindings=fields, field_expectations=expectations,
                   field_collector=LocalSnapshots(files) if fields else None,
                   providers={"datacite": datacite} if enable_datacite else None)


def main():
    parser = argparse.ArgumentParser(description="Run model-free NGBSE on explicitly selected local sources.")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run")
    run.add_argument("config")
    run.add_argument("journal")
    run.add_argument("--datacite", action="store_true", help="Explicitly send the question to the public metadata index")
    inspect = commands.add_parser("inspect")
    inspect.add_argument("journal")
    args = parser.parse_args()
    result = (run_config(args.config, args.journal, enable_datacite=args.datacite)
              if args.command == "run" else report(Ledger(args.journal)))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
