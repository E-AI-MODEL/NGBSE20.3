# NGBSE | Gap as a Feature

[![LIM research focus](research/ai-facing-information-integrity/lim-alignment/public/focus-badge.svg)](research/ai-facing-information-integrity/lim-alignment/public/CURRENT.md) [Research focus](research/ai-facing-information-integrity/lim-alignment/public/CURRENT.md)

> **Start here:** [Canon](docs/CANON.md) · [Kernel boundary](docs/KERNEL.md) · [Longitudinal experiment](docs/EXPERIMENT-LONGITUDINAL.md)
>
> This is the one living laboratory of the BALLM / NGBSE / Shadowseed line.
> Shadowseed Pro is the frozen research archive. Model output is a proposal,
> never evidence or authority.

A domain-independent research instrument for finding, investigating and retaining gaps in knowledge.

This research workspace has a historical repository name, not a product version. Earlier implementations and the Shadowseed research record remain intact.

- [Technisch ontwerp en bouwvolgorde: Gap as a Feature](docs/ARCHITECTURE.md)
- [Plan van aanpak](docs/PLAN.md)
- [Optional providers and credentials](docs/PROVIDERS.md)
- [Local Evidence Ledger](docs/LEDGER.md)
- [Security Information Loss: dossier and evidence](experiments/sil-reproduction/README.md)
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
- [Private runtime: start and account test](README_RUNTIME.md)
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

Status: local research development version. The model-free engine connects public discovery, structured version comparison, recorded gaps, executable follow-up tasks and the local Evidence Ledger. The local Research Studio can execute and inspect a run. Optional BALLM request/receipt exchange can pause and resume the same run after explicit proposal selection or model-free continuation. Real public metadata trials and local browser trials exist; see PRs #3–#8 and their exact CI evidence. The comparative development test exposed an unused-budget defect and motivated a repair. It does not establish general research superiority. Actual browser GPU inference, native PDF processing, broader independent evaluation, general crash recovery, monitoring and a production-hosted research service remain unverified or unfinished. The separate public preview is not this runtime. No paid model or additional service is required for the local route.
