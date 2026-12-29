# Run 112: bounded archive-column acquisition and scheduled source repeat

The [Common Crawl text-response corpus](https://huggingface.co/datasets/commoncrawl/llms.txt/tree/6dc389646905899d4e6cf43c487563ab39741e88) can now be read through the exact documented provider delivery endpoint. The previously unqualified redirect was checked against [Hugging Face's dataset download documentation](https://huggingface.co/docs/hub/main/datasets-downloading) and its machine-readable metadata. Only the exact documented CDN endpoint was admitted; no wildcard, source-site request or full-file download. Parquet footer and WARC-Target-URI columns were read within the fixed bounds. No raw target URLs, bodies or response headers are retained.

Common Crawl exact documented CDN qualified; 3 complete pinned shards, 250,336 URL-column rows, 100 exact successful byte ranges. Same 500 frozen slots: 0 archive-matched, 0 additional to old 78, 422 unknown. Not new domains or current evidence. Watership fixed repeat: 4 requests, 4 HTTP 200, 2/4 baseline hashes, 2/4 prior hashes; 18 selected fields, 0 changed versus baseline, 0 changed versus previous complete repeat. Separately, two HTML text parsers agree that the publisher entry statement changed from 523 to 524 rules, with 31 sections unchanged. This is a new exploratory documentary observation, not an actual rule count or evidence of downstream impact.

Only complete shards contribute to the coverage result; partial source matches are excluded. The positive-response corpus cannot prove absence or current availability for unmatched slots. The two batches originally included 1,000 fixed rank-stratified slots with 157 known historical matches; adding a metadata match does not create a new sample unit or a usable representation. No substitutions.

| Rank decile | Selected | Prior matched | Positive archive matched | Additional matched | Unknown across both | Usable admitted |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 50 | 20 | 0 | 0 | 30 | 0 |
| 2 | 50 | 12 | 0 | 0 | 38 | 0 |
| 3 | 50 | 10 | 0 | 0 | 40 | 0 |
| 4 | 50 | 10 | 0 | 0 | 40 | 0 |
| 5 | 50 | 9 | 0 | 0 | 41 | 0 |
| 6 | 50 | 1 | 0 | 0 | 49 | 0 |
| 7 | 50 | 4 | 0 | 0 | 46 | 0 |
| 8 | 50 | 4 | 0 | 0 | 46 | 0 |
| 9 | 50 | 6 | 0 | 0 | 44 | 0 |
| 10 | 50 | 2 | 0 | 0 | 48 | 0 |

Acquisition stop: RuntimeError: next whole shard does not fit predefined budget. 5,654,811 bytes in exact range receipts, no cost. Exact parent: 96 AI-integrity unittest cases (91 passed, 5 skipped) plus 13 robots tests passed; 40 owner measurement members exact re-read. Fixed 500-slot JSONL/Parquet ledger replay; 0 archive metadata observations, 4 HTTP receipt observations, zero claims. Range digests, not full source-byte replay.

Broad sample 0/100,000; targeted 25 domains / 30 representations; 98 verified observations, 55 candidates, zero formally confirmed findings. No main/SIL changes. The executable metadata lane is independently qualified for bounded complete-shard work; broad statistical/content admission remains closed, as no current lawful content or representative full-outcomes source coverage has been demonstrated.
