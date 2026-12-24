# SIL as an NGBSE research case

The NGBSE canon (docs/CANON.md) governs this experiment. SIL's 17 functions and six phenomena are revisable hypotheses, not a closed ontology. The original v3.0 register and PDF stay unchanged (SHA-256 `e906c14f…bbb` and `9cc82c99…938`).

## Usage

From the repository root, Python 3.10+, no packages:

    python experiments/sil-reproduction/sil_pipeline.py run --out out/sil-runs
    python experiments/sil-reproduction/sil_pipeline.py run --out out/sil-runs --arm notes --reference <same UTC time>
    python experiments/sil-reproduction/sil_pipeline.py compare out/sil-runs/*/
    python experiments/sil-reproduction/sil_pipeline.py resume out/sil-runs/<run-dir>

`run` freezes a UTC reference time, starts a new journal and runs up to `max_rounds` rounds within the budgets in `sil-config.json` (rounds, ledger actions, discovery searches, network requests, model calls, wall time, tasks per round, allowed source categories). The user supplies no sources, identifiers or follow-up questions. The latest earlier run directory in `--out` is used for seed carry unless `--previous` is given (`--previous none` disables it). Each run directory holds `journal.sqlite` (native ledger), `captures/` (original response bytes and `manifest.json`), `result.json`, `report.md` (English), `carry.json` and `run-state.json`.

Runtime needs: outbound HTTPS to api.github.com, raw.githubusercontent.com, api.osv.dev, services.nvd.nist.gov, cveawg.mitre.org and api.first.org. All are keyless. Optional environment variables, never stored: `GITHUB_TOKEN` (higher GitHub rate limits; only sent to api.github.com), `ANTHROPIC_API_KEY` or `OPENAI_API_KEY` (BALLM; provider and model in `sil-config.json`, overridable with `NGBSE_SIL_MODEL_PROVIDER` and `NGBSE_SIL_MODEL`), `EXA_API_KEY`, `FIRECRAWL_API_KEY`. Without a key the corresponding step is recorded as not configured; nothing is substituted.

## How one run works

1. Round 1 generates its own starting points: GitHub reviewed advisories updated inside the window, issue searches built from the SIL function vocabulary (quoted phrase anchored to `GHSA` or `CVE`), optional web search, and the register re-checks listed in the config (SIL-009 label/vector, SIL-010 dated EPSS series, SIL-003 and SIL-004 NVD CPE ranges, SIL-004 GitHub advisory and Apache security page, SIL-007 NVD change history). A re-check is a deterministic predicate over the full retrieved representation: `expect_entry` (one list entry contains all parts), `expect_contains` / `expect_absent` (text), and `expect_section` (the parts must occur inside the section that starts at an anchor and ends before the next boundary, so a value elsewhere on the page cannot satisfy it). The row records the capture hash and the matching excerpt.
2. Each listed advisory is recorded as field observations and gets a native `expectation_registered` (two dated versions of the record). The gap engine reports `expected_temporal`; the gatekeeper turns that gap into a history lookup in github/advisory-database (`seed_proposed` → `attempt_started` with the seed).
3. Version comparison happens in the gap engine (`temporal_change`). The gatekeeper turns a changed advisory into lookups of other representations (OSV, NVD, NVD change history, CVE record, EPSS) and into downstream searches for commits and issues that name the identifier. Hits become native discovery candidates. They are reviewed (shortlisted, deferred or rejected, with a reason) and registered. Issues are read through the API; identifiers found there become new tracked subjects.
4. Representations are compared along declared lineage edges with a documentation link (API ↔ repository, repository → OSV, FIRST → GitHub EPSS, CVE record → NVD secondary metrics). Equal values are positive controls. Differences become hypothesis claims, linked only as context, with a timing class: within expected refresh, persistence candidate, differs after refresh, or timing unknown.
5. Claims produce `claim_evidence` gaps, which the gatekeeper turns into reason searches: advisory-database PRs and the NVD change history for differences, a party's commit history for relations. BALLM, when configured, receives a bounded export (gaps, claims, report titles marked as data). Its proposals enter through `ngbse.ballm.intake`. Only a short `Search:` phrase without qualifiers or URLs can become a search, with the candidate as its basis.
6. At the end, revisions, differences, reproductions, parties, model-change candidates, open questions, negative results and limitations go through the Blindspot review (`sil_review.py`) and the freshness classification (`sil_freshness.py`). Open questions are written to `carry.json`, anchored to the journal head, for the next run.

## Reuse and deviations

| Component | Used as | Deviation and reason |
| --- | --- | --- |
| Ledger | Only journal; all actions, observations, claims, gaps, seeds, reviews | Unchanged |
| Gap engine | Detection each round; temporal, expectation, access, claim gaps | Unchanged. SIL categories (missing access, versions, explanation, relation, consequence, model gap) are a mapping in the report. Claims are typed by prefix, not by new rules |
| Seed engine | `seeds.plan` records every rule candidate and decision each round | Field-lookup tasks are not executed by `research.run`, because one planned attempt returns one field and a version capture has many. Lookups use the existing `seed_proposed` → attempt path, so each lookup traces to its gap |
| BALLM | `ballm.intake` unchanged | New opt-in `ngbse/model_runtime.py` makes the model call from Python. Docs previously said Python never invokes a model |
| Discovery / documents | Native search, review and registration events; `documents.retrieve_public` for web hits | Adapters are closures over SIL routes |
| Transport | New `public_transport.api_request` | Query strings and POST for reviewed API hosts. Same pinned DNS/TLS, no redirects, no ambient proxy, credentials on stdin |
| Shadowseed | Not present as code in this repository | Seed carry implements weightless retention between runs: a carried question is reopened only when its own subject is observed again and a step is left that follows from what was absent (`follow_up_steps`), otherwise recorded dormant, and dismissed after three dormant runs. See `docs/WEIGHTLESS.md` |

## Known limits

- CISA KEV route: consecutive versions of the catalog in the `cisagov/kev-data` mirror (JSON) are compared entry by entry; field revisions and removals become revision findings, whitespace-only edits and additions are counted, not reported as findings. The CSV of the newest version (E6), the CISA feed on cisa.gov (E7) and NVD's KEV fields `cisaActionDue`, `cisaExploitAdd`, `cisaRequiredAction`, `cisaVulnerabilityName` (E5) are compared with the mirror. Issues that name a revised entry are read whatever their age, and their text is checked for the value before and after the revision (the SIL-001 pattern: a revised deadline next to an earlier alert that still shows the old one).
- CNA chain route (CPython by default, `cna_sources` in `sil-config.json`): CVEs of a CNA whose NVD record changed in the window (NVD `sourceIdentifier`), then the CNA record history in `CVEProject/cvelistV5`, NVD's change history (first CPE-configuration event after the CNA revision, as in SIL-007) and issues that name the CVE (consumers such as Wazuh or Grype, as in SIL-008).
- Repeats: a run that carries from an earlier run (`--previous`) moves findings that an earlier run in the chain already reported to `previously_reported`, with the first report. The keys travel in `carry.json` (`reported`); a previous `result.json` is used only if it matches its journal head.
- Report: `report.md` is rendered by `sil_readable.py` from `result.json` and the captures only. Each advisory revision is recomputed from the two captured file versions and shown in plain words, with the commit link, both raw URLs and the SHA-256 of the captured bytes. `sil_verify.py` repeats every check and re-renders the report byte for byte, with the renderer version recorded in `result.json` (`sil_readable_v1.py` is frozen for runs made before version 2).
- Self-review only. Proposer, gatekeeper and reviewer are separate code paths, not separate parties.
- Timestamps without an offset are undated, with one documented exception: NVD omits the offset and its API documentation (https://nvd.nist.gov/developers/start-here) states that all times are UTC. Only the NVD routes apply that rule, and each NVD representation records the basis. Before commit 6aaeae5 the NVD routes did not, so pilots up to CI run 50691463348 dropped every NVD representation as undated and made no CVE → NVD comparisons.
- A re-check that matches says the record still states what the register states. It does not establish that the record is correct.
- Lineage edges are configured with a documentation link. Mentions found at runtime are recorded as relation hypotheses, never as dependencies.
- Search relevance is lexical. Hits without an advisory identifier are deferred as leads.
- The legacy snapshot runner remains as `replay`, a regression harness for the native field loop. The EPSS fixture dates still use the register date. The SIL-010 reproduction check retrieves FIRST's dated series to establish the original dates (see the pilot results).
