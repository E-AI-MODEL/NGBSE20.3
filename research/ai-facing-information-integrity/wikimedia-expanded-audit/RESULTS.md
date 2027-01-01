# Matched DOI cohort: all 146 prior gap articles revisited

**1 January 2027 · 292/292 exact-repeat article pairs · 584/584 HTTP 200 responses · 125.674 seconds.**  
[Authenticated workflow run 53139859277](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/53139859277), nine offline controls passed. All page and revision identities agree with batch 001, and **every prior DOI count reproduces**. The predeclared panel of 146 gap articles and 146 matched positive controls was reconstructed byte-for-byte before acquisition.

![Measured DOI candidate dispositions and separate contrast control](doi-cohort.svg)

## What the stronger identity check found

| Class (exclusive) | Prior gap group, 146 articles |
|---|---:|
| DOI identifiers in human-readable Article HTML | 4,151 |
| DOI identifier located in Structured Contents | 3,514 |
| DOI identifier still not located | **637** |
| No matching bibliographic title/author/year keys located | **534** |
| Insufficient original bibliographic metadata for the declared comparison | 81 |
| Same work supported by exact title, author, year or alternate identifier | 16 |
| Title alone located | 5 |
| Fuzzy title/author/year candidate | 1 |

The first three lines establish the DOI denominator. The five classification lines sum to 637. The revised method changes exactly one earlier strict category: 535 strict key mismatches become 534 plus one fuzzy source candidate. In the 16 exact/alternate-ID work matches, the DOI identifier itself is still not located; we do **not** call the underlying work missing. 136 of the 146 gap articles have at least one unmatched bibliographic key combination. The other 81 insufficient-metadata outcomes are not classified as loss.

In the matched positive controls, **3,810/3,810 DOI identifiers were located**, with no new DOI gap. All 146 controls and all 146 cases reproduce their prior DOI counts. Eight of the ten preceding targeted titles fall within this cohort; all eight reproduced their prior categories. The selected Education article repeats again: 85 HTML DOIs, 23 located, 56 bibliographic key mismatches, one supported same-work identity and five insufficient metadata.

## What this establishes and what remains open

This is stable disparity at the actual publisher Article-to-Structured Contents representation boundary. It is not explained by article revision mismatch, a null top-level reference array, simple DOI formatting, or the limited set of exact/fuzzy/alternate identifier recovery rules. The 534 cases are **strong review candidates**, not established deletion of 534 works; a title can have a different spelling or placement, and an identifier can be represented indirectly. The control panel was selected on prior results and matched on DOI count and train/dev split; it is a reproducibility/contrast test, not a random population sample, independent causal trial or prevalence estimate. The two groups' DOI exposure remains unequal (4,151 vs 3,810). No external model or downstream claim-to-citation effect has yet been established.

Next: validate the missing bibliographic identities against publisher or DOI-registry metadata, and trace the inline claim-to-reference associations. Then conduct controlled answer and citation trials on source-bound positives/negatives. Scale to independent new sources only with frozen admission and scoring rules.

## Reproducibility

- [Frozen panel and method](README.md), [aggregate and independent log reduction](measured-result.json), [292 per-article receipts, part 1](observations-001.jsonl) and [part 2](observations-002.jsonl). Each row includes the public page/revision identity and response SHA-256, HTTP and time. No raw publisher payload, account information or editor metadata is redistributed.
- Previous exact [batch 001](../wikimedia-batch-001/RESULTS.md) and [ten-article audit](../wikimedia-source-audit/RESULTS.md).
- 139.41 same-revision pairs/minute; acquisition cap of 584 calls. This plus the prior six-call, 919-call and 20-call observations is 1,529 calls (3.06% of the confirmed 50,000-per-month free quota), not account-wide usage. No authorization/rate stop occurred.
- Article contents credited to their Wikipedia contributors via revision IDs, CC BY-SA 4.0; benchmark [SQuAD2.0](https://rajpurkar.github.io/SQuAD-explorer/) under CC BY-SA 4.0. No numbered historical research ledger or core/main branch changed.
