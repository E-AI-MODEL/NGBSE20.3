# Run 34: aggregate historical multi-artifact metadata

## Scope and observed results
The published LightLayer snapshot at GitHub revision `334e688018207af4975e07b2a6ea25f374bd53af` reports 2 April 2026 data. We compared the 239 distinct units in its llms cohort to the published agents and robots cohorts, using exact normalized host identity and never requesting the original websites. The agents cohort matches all 239; 71 of the 99 robots records match. Results are published only as aggregates.

| Publisher-reported status | llms | agents |
|---|---:|---:|
| Reported positive | 65 | 0 |
| Root HTTP 404 | 126 | 183 |
| HTTP 200 nonqualifying | 24 | 29 |
| Unresolved | 24 | 27 |

Among the 65 llms positives, agents metadata reports 57 root 404, five nonqualifying 200 and three unresolved. A False Boolean is therefore not interchangeable with evidence of a missing file. Two sets of 24 pairs share nonqualifying/unknown states respectively; no causal explanation is established. The report from 17 March describes 249 sites/62 found, not the April snapshot; date and denominator matter. The collector's length field labeled bytes is computed from stripped decoded text length, not raw response bytes. No raw publisher file contents or real agent processes were examined. No new current broad/targeted domains or content representations are counted. Two new observations and two research questions; zero formal confirmed findings.

## Validation and publication boundary
Eight exact pinned public source/metadata Git blobs checked, three scoped mutation controls rejected; 483 native tests executed, 477 passed and six skipped. Separate historical metadata ledger: 549 source-row observations, no formal claims. No costs, no active scanning. Source aggregates and reproduction logic reside in `fixtures/lightlayer-panel-run34.json` and `lightlayer_panel_run34.py`. Owner-restricted evidence remains outside this repository. For this run, the legacy manifest and cumulative run log were left unchanged rather than retransmitting previous restricted-storage references; this standalone public summary is the safe record of the run. Future status updates should use minimized aggregate records, preserving historical records without repeating private storage information.

Next run: seek current rights-qualified publisher content and a discriminating local qualification test; keep statistical and other gates separate.
