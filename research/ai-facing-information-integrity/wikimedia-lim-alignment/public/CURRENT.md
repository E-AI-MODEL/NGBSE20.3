# Wikimedia representation integrity · research alignment

![Focus](focus-badge.svg)  ![Evidence readiness](evidence-badge.svg)

**Separate assessments of the declared research scope and completed evidence gates. Neither is a score of publisher integrity or research success.**

## Focus: 1/1 met

| Criterion | Result | Recorded |
|---|---|---:|
| Executed relevant source-bound research, rather than plans only | met | True |

## Evidence: 5/5 met

| Criterion | Result | Recorded |
|---|---|---:|
| Controlled source-to-selection localization with independent controls | met | True |
| Exact same-revision human and Enterprise structured article pairs | met | 1 |
| Real-source paired model-answer evaluation | met | 1 |
| Repeated actual model answers with synthetic controlled omissions | met | True |
| Official same-revision Wikidata full and direct representation comparison | met | True |

## Evidence basis

- **chain-localization:** Two parsers, 13/13 extracted, 12/13 retrieved at top5; independent local controls and replay.
- **enterprise-pairs:** One verified reader-facing historical revision, matching native authenticated Article and Structured Contents outputs; three exact revision API pairs total, six HTTP 200 responses. The first pair repeats the 3/4 bibliography omission, while preserving all three tested body anchors; other two not independently compared against reader pages. No population or production AI-answer effect claimed.
- **focus:** Executed chain localization, same-revision Wikidata full/direct graph comparison and repeated synthetic model answers; publisher structured-article scope and exact revision feasibility explicitly evaluated.
- **real-model-pairs:** One real-source paired question: exact native retrieval top1 versus same passage augmented with missing source condition; 2/2 appropriate UNKNOWN vs 2/2 correct mapping, separate 1/1 control. Same default model; exact version unpinned; no production test.
- **synthetic-model:** Six fictional questions twice per arm; full 12/12 and reduced 6/12 complete-source agreement. Same default model; exact version unpinned.
- **wikidata-pair:** One same-file official historical RDF export, both full statements and actual direct values at exact declared revision. Not independent live exports.

[Exact research snapshot](https://github.com/E-AI-MODEL/NGBSE20.3/tree/69bbf1171955583245cffe45c87cd1ff56c7a318/research/ai-facing-information-integrity) · [LIM v0.7.0](https://github.com/E-AI-MODEL/lim/releases/tag/v0.7.0).

LIM captured and verified each declared typed projection and repeated the normalized result in an independent clean ledger. The public source blobs were separately hash-checked. Reviewed input fields are not an automatic proof of empirical truth. Population prevalence and production AI-answer effects remain unknown. The earlier R170/R171 monitor remains historical and unmodified. No numbered run or registered observation has been added.
