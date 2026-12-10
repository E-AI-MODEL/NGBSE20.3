# Bronnen en sleutels

NGBSE must run without paid APIs or a model-provider key. A provider adapter is optional, and the engine is independent of every provider. Local fixtures remain available; public-source collectors are planned. Connected ChatGPT plugins are a separate execution context; their credentials cannot be assumed to exist in the standalone backend.

## Configuration

- Local: use .env.example as a list of supported environment variable names. Supply values to the process via a trusted local secret manager or environment configuration. The CLI intentionally does not parse or execute .env files.
- CI: GitHub Actions repository/environment secrets, not repository files. Default regression tests do not use secrets or live providers.
- Hosted runtime: managed secret store, server-side only. Never send provider keys to a browser, public frontend, report, trace or model prompt.
- Never commit actual keys. .gitignore protects untracked matching paths only; already tracked or previously exposed secrets require removal and rotation. Use secret scanning and a pre-commit check as additional protection before enabling live providers.

## Implemented inventory and explicit health probes

Run `python -m ngbse.providers` to show status of 15 possible provider configurations without any network calls. All are optional. Run `python -m ngbse.providers --probe github` (or firecrawl or urlscan) to permit a single named read-only account check when its credential is already in the runtime environment. These are account/quotas endpoints, not research queries, and a successful probe is not proof of access to every endpoint or remaining search quota. No automatic retries or substitution. Fixed HTTPS destinations, certificate verification, no redirects or ambient proxies, bounded body size and socket timeout. No response body, account identity or raw error is exported. Live probes are opt-in and may be subject to provider rate limits.

Checked endpoint contracts: [GitHub authenticated user](https://docs.github.com/en/rest/users/users?apiVersion=2026-03-10#get-the-authenticated-user), [URLScan quotas](https://docs.urlscan.io/apis/urlscan-openapi/generic/getquotas), [Firecrawl SDK credit usage](https://github.com/firecrawl/firecrawl/blob/main/apps/go-sdk/firecrawl.go). GitHub user token check is not a test of installation-token or repository authorization. URLScan returns available quotas; Firecrawl returns remaining credits. The CLI does not export either response.

States: not_configured, incomplete_configuration, not_checked, probe_unavailable, invalid_credential_format, available, authentication_failed, forbidden, rate_limited, quota_or_payment_required, redirect_blocked, unexpected_response, unreachable, provider_error. A configured provider with no implemented safe probe is not assumed to be available. Other providers need current API contract and relevance review before enabling. Exa search is not used as a background key check because it may consume credits.

## Historical secret hygiene

A filename-only inspection of current default-branch trees found a tracked .env in the original private NGBSE repository. Its contents were not read. This is a risk requiring owner-side inspection and, if actual secrets were committed, rotation and appropriate history cleanup. A filename scan cannot establish that the other repositories or historical commits are free of embedded credentials. No actual keys have been tested or transferred.

## Release checks
Offline tests pass without any provider keys; missing/invalid/rate-limited provider states must remain visible as coverage limitations when collectors are integrated. No real paid calls are required for ordinary CI. The inventory is not yet a live research adapter, full provider authorization test, or secret scanner.
