# Run 111: alternative archive coverage and source-to-representation scope

## Research execution
The extended scale route now measures a separately licensed public-source dataset against the **same 500 frozen slots** from the earlier retrospective batch. No slots were replaced, no identities or raw dataset were republished, and no origin websites were queried. The [SEMPITE dataset](https://huggingface.co/datasets/sempite/llmstxt-corpus/tree/dbb5ec94fbae04256ecacfea29988ab27dd3f5ec) (CC BY 4.0, Jacob Ezra Gerrish, [DOI](https://doi.org/10.5281/zenodo.22859104)) contains two snapshots of 1,563 registered URLs and a separate 10,858-store Shopify panel. Exact published data checksums, source schemas and paired URL-set identity passed. **None of the 500 exact original host slots was present in either panel.** Existing prior coverage stays 78 matched, 422 unknown, not 422 negatives. Across the two earlier batches: 157/1,000 known metadata matches; no extra unique domains. The 1,000-slot baseline overlap is strongly rank-dependent: 122/500 upper-ranked versus 35/500 lower-ranked. This concerns data-source coverage, not prevalence of AI files. No substitution or cross-host alias assumption was allowed.

| Rank decile | Selected | Prior matched | Alternative matched | Newly filled | Unknown across both | Usable admitted |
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

The independently published [Common Crawl text-response corpus](https://huggingface.co/datasets/commoncrawl/llms.txt/tree/6dc389646905899d4e6cf43c487563ab39741e88) was assessed for column-only metadata access without bodies, IPs or headers. Its eight pinned Parquet shards are large. The first bounded footer request required an unqualified delivery host; stopped before accepting bytes. It was not a negative result for the 500 units. This positive-record corpus could improve historical coverage but cannot establish absence from unmatched slots. The catalogue and transport boundary are documented; no retry or paid query.

## New concrete documentary observation: the scope of a merged text representation
The independently maintained [Google developer style guide mirror](https://github.com/loic-bellinger/google-developer-style-markdown/tree/43fa6da6e72d74aafb1cae73eb65948c48e676d2) contains 70 Markdown source copies; all 70 appear in the index, and all 70 local links resolve. The full representation contains 69 source-located sections. After removing the documented framing (moved standalone heading or generated navigation title, explicit source locator and section separators), all 69 bodies, titles and their sequence match exactly. The single omitted page is the changelog; the code and README explicitly describe the exclusion, while the index's full-documentation description says all listed pages are included. This is one verified mismatch between stated representation scope and actual scope, with a known deliberate explanation, not evidence of malicious intent or downstream impact. No upstream or model comparison was performed. Google guide text is subject to its [CC BY 4.0 site policy](https://developers.google.com/terms/site-policies) and exclusions; code samples Apache 2.0. No source text is reproduced here.

## Validation and next gate
104 checks passed, 5 skipped. Independent full-slot join, exact source checksums, JSONL/Parquet parity, 70 source-copy comparisons, native journals and owner-only exact checkpoint readback passed. No source-domain identifiers, raw bodies or private storage locators are public. 1 source-bound observation added; no new candidate or formal finding; broad 0/100,000, targeted 25 domains / 30 representations, 97 registered observations, 55 candidates. No paid calls, no main or SIL changes. The broad statistical admission gate remains closed because the qualified alternative source adds no coverage and the Common Crawl metadata route was not yet qualified. Continue source qualification and actual content comparisons independently rather than treating this as a reason to block every lane.
