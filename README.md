# NGBSE | Gap as a Feature

A domain-independent research instrument for finding, investigating and retaining gaps in knowledge.

This private development workspace has a historical repository name, not a product version. Earlier implementations and the Shadowseed research record remain intact.

- [Technisch ontwerp en bouwvolgorde: Gap as a Feature](docs/ARCHITECTURE.md)
- [Plan van aanpak](docs/PLAN.md)
- [Optional providers and credentials](docs/PROVIDERS.md)
- [Local Evidence Ledger](docs/LEDGER.md)
- [Deterministic Gap Engine](docs/GAPS.md)
- [Seed Engine and BALLM proposal intake](docs/SEEDS.md)
- [Bounded Research Loop and local snapshots](docs/RESEARCH.md)
- [Public source adapters](docs/SOURCES.md)
- [Source Discovery](docs/DISCOVERY.md)
- [Document retrieval and passage assessment](docs/DOCUMENTS.md)
- [Research Orchestrator](docs/ORCHESTRATOR.md)
- [Structured source and version research](docs/STRUCTURED.md)
- [Productive Gaps: follow-up research](docs/PRODUCTIVE.md)
- [Model-free research and CLI](docs/CORE.md)
- [Browser-first model exchange](docs/MODELS.md)
- [BALLM research checkpoint](docs/BALLM-CHECKPOINT.md)
- [Research Studio (local)](docs/STUDIO.md)
- [Development evaluation](docs/EVALUATION.md)
- [Existing hosting capability check](docs/HOSTING.md)
- First deterministic research experiment: ngbse/engine.py

Run the model-free local demo with Python 3.10+ (no model, Node or API keys):

    python -m ngbse.core run examples/core/research.json demo.sqlite
    python -m ngbse.core inspect demo.sqlite

Explore a public question without a preconfigured final source or API key (explicit opt-in):

    python -m ngbse.explore run "water quality monitoring" public.sqlite --scope "Public environmental research" --public --provider datacite --provider wikipedia --actions 6

Explore and compare declared structured source versions (opt-in):

    python -m ngbse.explore run "water AND relatedIdentifiers.relationType:IsNewVersionOf" versions.sqlite --scope "Public dataset metadata" --public --provider datacite-metadata --structured --actions 5

Execute model-free, public gap-derived follow-up searches (explicit opt-in):

    python -m ngbse.explore run "water AND relatedIdentifiers.relationType:IsNewVersionOf AND types.resourceTypeGeneral:Dataset" gaps.sqlite --scope "Public dataset metadata" --public --provider datacite-metadata --structured --productive --rounds 2 --actions 6

Start the local Research Studio (macOS/Linux, no new dependencies):

    python3 -m ngbse.studio

Open the exact loopback URL printed in the terminal. See [local access and limitations](docs/STUDIO.md).

Run the frozen development comparison (no network by default):

    python3 -m benchmarks.evaluate

Other commands:

    python -m unittest discover -s tests -v
    python -m ngbse.providers
    python -m ngbse.gaps out/run.sqlite
    python -m ngbse.seeds out/run.sqlite

The last two commands require an existing research journal. Seed planning writes an advisory plan to an active journal, with no external calls. Provider inventory and gap inspection are offline by default. Explicit named account probes are available for GitHub, Firecrawl and URLScan with runtime credentials; they do not execute searches.

Status: early development. A local typed SQLite journal, rule-based gap detector, advisory seed planner and structured BALLM proposal intake are implemented. The snapshot experiment uses an injected collector callback. A bounded multi-round local snapshot executor performs scoped field lookups, persists results and re-detects gaps. A domain-neutral JSON catalog adapter with reviewed source mappings supports explicit public HTTPS lookups. Source discovery includes keyless DataCite and Wikipedia indexes and connected search result imports. Explicit open exploration admits and retrieves current discovery results on previously unspecified public hosts, using the existing ledger and action budget. Document intake supports local and reviewed public UTF-8 text/static HTML, exact passage retrieval, and structured semantic assessment proposals. A bounded orchestrator combines explicit field expectations, document retrieval and discovery under one shared action budget; the model-free CLI runs local sources. Optional approved BALLM follow-ups remain separate. The optional model exchange provides browser-compatible structured request/receipt validation and a WebLLM client; actual GPU inference and orchestrator integration are not yet validated. No native PDF parsing, general autonomous web search, semantic gap validation, general autonomous research, released skill, MCP service, production deployment, or demonstrated superiority over ordinary research.
