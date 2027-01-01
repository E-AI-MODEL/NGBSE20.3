# Batch 001 · authenticated Wikimedia Enterprise representation comparison

**1 January 2027 · 477 benchmark titles · 441 exact-revision pairs**

The [GitHub Actions run 53137300671](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/53137300671) succeeded, with all eight offline controls passing. The measured wall time was **207.033 seconds** for 919 read-only API requests, yielding 127.81 eligible pairs per minute. 477 unique result rows were recovered from the job log and independently reduced; the receipt and per-row aggregates agree. No authorization/rate-limit stop occurred. Including the preceding six-call pilot, the measured use in these two runs is 925 requests, or 1.85% of the 50,000 free monthly allowance (not a dashboard measurement of all account usage).

## Eligibility and coverage

| Outcome | Count |
|---|---:|
| Fixed SQuAD2.0 articles | 477 |
| Article Lookup HTTP 200 | 442 |
| Article Lookup HTTP 404 | 35 |
| Structured Contents HTTP 200 (only after Article Lookup success) | 442 |
| Complete exact project/page/revision/timestamp, license and bodies | 441 |
| Comparison unavailable despite two HTTP 200 responses | 1 |

Some source titles are historical aliases, encoded strings or renamed titles. The 35 lookup failures are not missing content. The single unavailable comparison is excluded. No retry or silently changed title was counted.

## Results: exact retention signals (not inferred semantic loss)

| Measurement | Original | Located in Structured Contents | Not located |
|---|---:|---:|---:|
| Distinct normalized visible HTML citation strings, per article | 68,272 | 63,449 | 4,823 (7.06%) |
| DOI links in HTML citation elements | 8,281 | 7,644 | 637 (7.69%) |
| Historical annotated answer spans found in current HTML | 2,262 | 2,255 | 7 (0.31%) |
| Digit-bearing eligible answer spans | 937 | 936 | 1 |
| Constraint-word eligible answer spans | 64 | 64 | 0 |

334/441 articles have at least one unmatched exact citation string; **146/441 have at least one DOI identifier not located**; 7/441 have an eligible answer span not matched contiguously. Of the seven unmatched answer spans, five have every normalized token somewhere in the structured content and two lack at least one token. The 1,246 selected eligible-pair anchors not found in current HTML are deliberately excluded from the retention denominator: the historic benchmark passage and today's article need not contain the same text.

The DOI comparison is an identifier-location test across all decoded content fields rather than a count of the dedicated reference array. Two high-value candidates for manual validation are [Education at revision 1393560108](https://en.wikipedia.org/w/index.php?oldid=1393560108) (85 DOI identifiers in HTML citations, 23 located in Structured Contents) and [Political philosophy at revision 1393569015](https://en.wikipedia.org/w/index.php?oldid=1393569015) (34 and 0). These are **review candidates**, not established omission of 62 or 34 referenced works. A structured reference may preserve a title or a source via another identifier; formatting or normalization can also affect the counts. The earlier carefully checked [1113 in Italy](../wikimedia-live-pilot/RESULTS.md) case is separate and directly corroborated.

## Interpretation and next steps

The 441 exact-revision pairs indicate a substantially larger mechanical discrepancy in bibliographic identifiers than in predeclared answer-span availability. This points toward a source-auditability question rather than a claim that AI-facing content broadly distorts facts. The corpus is an existing English QA benchmark, not a random Wikipedia sample. Article citation counts are per article (not deduplicated across articles). Exact matching cannot establish truth, source quality, causal mechanisms, or real AI answer effects; no production agent was tested.

Validate the most pronounced DOI candidates against title, authors, year, alternative identifiers and reference placement, including negative controls with all DOIs matched. Investigate the two cases with missing anchor tokens using the original annotated context and identical revision. Freeze any new selection and assessment rules before further scaling. Distinguish extraction errors and presentation changes from true removal of evidence.

Reproduction: [method and limits](README.md), [workflow receipt](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/53137300671), [aggregate plus independent reduction](measured-result.json), three per-article JSONL receipts ([1](observations-001.jsonl), [2](observations-002.jsonl), [3](observations-003.jsonl)). Exact pair revision links are derivable from page and revision identity in those rows. Content attribution: Wikipedia contributors via revision links and [SQuAD2.0](https://rajpurkar.github.io/SQuAD-explorer/) under CC BY-SA 4.0. No raw publisher payload, account information or editor metadata is redistributed. SHA-256 binds received responses; without archived raw bytes it does not prove offline byte-for-byte reconstruction. No historical run counters or registered findings were changed.
