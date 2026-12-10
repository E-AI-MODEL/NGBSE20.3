# NGBSE | Gap as a Feature

A domain-independent research instrument for finding, investigating and retaining gaps in knowledge.

This private development workspace has a historical repository name, not a product version. Earlier implementations and the Shadowseed research record remain intact.

- [Plan van aanpak](docs/PLAN.md)
- [Optional providers and credentials](docs/PROVIDERS.md)
- First deterministic research experiment: ngbse/engine.py

Run with Python 3.10+ and no API keys or external packages:

    python -m unittest discover -s tests -v
    python -m ngbse.providers

Provider inventory is offline by default. Explicit named account probes are available for GitHub, Firecrawl and URLScan when credentials are already supplied to the runtime. They do not execute searches.

Status: early development. The snapshot experiment uses an injected collector callback; no live research adapter, persistent ledger, autonomous agent, released skill, MCP service, production deployment, or demonstrated superiority over ordinary research.
