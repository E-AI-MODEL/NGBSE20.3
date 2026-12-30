# Run 113: continuation of bounded archive-column acquisition and scheduled source repeat

The [Common Crawl text-response corpus](https://huggingface.co/datasets/commoncrawl/llms.txt/tree/6dc389646905899d4e6cf43c487563ab39741e88) remains accessible through the exact documented provider delivery endpoint. Previous completed shards were excluded from acquisition; their verified aggregate receipts and slot identities were combined with only newly completed shards. Only the exact documented CDN endpoint was admitted; no wildcard, source-site request or full-file download. Parquet footer and WARC-Target-URI columns were read within the fixed bounds. No raw target URLs, bodies or response headers are retained.

Common Crawl exact documented CDN requalified; 3 newly completed pinned shards, 197,716 URL-column rows; cumulative 6/8, 448,052 rows. New-shard path diagnostics: 189,569 root index, 4,503 root full, 3,644 non-root, 0 query/fragment, 0 invalid. Same 500 frozen slots: 0 cumulative archive-matched, 0 additionally filled this run, 422 unknown. Not new domains or current evidence. Sumi fixed repeat: 3 requests, 3 HTTP 200, 3/3 baseline hashes, 3/3 prior hashes; 6 selected fields, 0 changed versus baseline, 0 changed versus previous complete repeat.

Only complete shards contribute to the coverage result; partial source matches are excluded. In newly completed shards 194,072 of 197,716 URL records are eligible root paths (98.16% of records, not domains). None match the frozen domain IDs exactly. This rules out a corpus consisting only of non-root paths as the explanation for zero matches in those shards; the distinction between unique publishers, exact hosts and ICANN registrable units remains unmeasured. Next: finish the two remaining shards and keep any alternate parent-domain association explicitly exploratory, not a counted match. The positive-response corpus cannot prove absence or current availability for unmatched slots. The two batches originally included 1,000 fixed rank-stratified slots with 157 known historical matches; adding a metadata match does not create a new sample unit or a usable representation. No substitutions.

| Rank decile | Selected | Prior matched | Positive archive matched (cumulative) | Additional matched (cumulative) | Unknown across both | Usable admitted |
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

Acquisition stop: RuntimeError: next whole shard does not fit predefined budget. 4,573,023 bytes in exact range receipts this run, no cost. Exact parent: 96 AI-integrity unittest cases (91 passed, 5 skipped) plus 13 robots tests passed; 40 owner measurement members exact re-read. Fixed 500-slot JSONL/Parquet ledger replay; 0 cumulative archive metadata observations, 9 native repeat observations, zero claims. Range digests, not full source-byte replay.

Broad sample 0/100,000; targeted 25 domains / 30 representations; 98 verified observations, 55 candidates, zero formally confirmed findings. No main/SIL changes. The executable metadata lane is independently qualified for bounded complete-shard work; broad statistical/content admission remains closed, as no current lawful content or representative full-outcomes source coverage has been demonstrated.
