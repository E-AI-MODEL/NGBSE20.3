# Bronnen en sleutels

NGBSE must run without paid APIs or a model-provider key. A provider adapter is optional, and the engine is independent of every provider. Local fixtures and permitted public sources remain available. Connected ChatGPT plugins are a separate execution context; their credentials cannot be assumed to exist in the standalone backend.

## Configuration

- Local: copy .env.example to .env and supply only required keys locally.
- CI: GitHub Actions repository/environment secrets, not repository files.
- Hosted runtime: managed secret store, server-side only. Never send provider keys to a browser, public frontend, report, trace or model prompt.
- Never commit actual keys. .gitignore protects untracked matching paths only; already tracked or previously exposed secrets require removal and rotation. Use secret scanning and a pre-commit check as additional protection before enabling live providers.

## Provider contract (planned; not yet implemented)

The adapter declares required configuration, available capabilities, cost/rate limits and a read-only health probe. Missing configuration must not block unrelated research. Report distinct states: not_configured, not_checked, available, authentication_failed, forbidden, rate_limited, unreachable and provider_error. A successful health probe does not establish access to every endpoint. Record the check time and a redacted diagnostic, never raw credentials or authorization headers. Do not retry authentication failures automatically. Do not silently substitute a paid provider or an unapproved source.

The names in .env.example are an inventory of possible integrations, including legacy NGBSE providers. They do not prove that old keys exist, work or remain necessary. Verify each provider's current API contract and relevance before enabling it. Check existing key validity only inside an authorized environment, using a minimal non-mutating request with the secret injected by the runtime. Never retrieve or print secret values for the investigation.

Release checks: all offline tests pass with no keys; missing/invalid/rate-limited providers leave explicit coverage gaps; credential values cannot enter logs or exports; no real paid calls are required for ordinary CI.
