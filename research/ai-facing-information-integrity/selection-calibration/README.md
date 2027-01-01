# Selection calibration on a fixed question-answering corpus

**Bounded offline benchmark, 1 January 2027.** Companion to [local chain-stage localization](../reports/local-chain-stage-localization-2027-01-01.md). This is calibration of retrieval recall, a known evaluation problem, not an original discovery of a global failure and not a test of live model behavior. It uses no external model or website probing.

## Source and reproducibility

[Stanford SQuAD 2.0](https://rajpurkar.github.io/SQuAD-explorer/) is a published reading-comprehension corpus. The exact [official development artifact](https://github.com/rajpurkar/SQuAD-explorer/blob/eee5fdbf62f8613a7812b03419e6b29617b74fd1/dataset/dev-v2.0.json) was retrieved as 4,370,528 bytes; its recomputed Git blob SHA-1 is `c6fa1a89a12c90b7fbfa8f6fb437cfff27af41ca`. This corpus is distributed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The original text, questions, answers, and contributor information are not redistributed in this repository. Attribution: SQuAD authors Pranav Rajpurkar, Robin Jia and Percy Liang, and the original Wikipedia contributors; consult the official dataset and license for reuse.

The evaluator checks the exact publisher blob before processing. Obtain the permitted original artifact separately and run:

```sh
node test.cjs
node benchmark.cjs /path/to/dev-v2.0.json
python native_parity.py /path/to/dev-v2.0.json
```

`aggregate.json` is the full measured result. The full evaluation ran in a JavaScript runtime; the packaged Node implementation replays the subset aggregate exactly. Actual native Python NGBSE `ranked_ranges` was separately run on the first article, first two questions per paragraph (78 questions, 68 answerable). Top 1/3/5/10 exact gold-span coverage was 43/56/63/65 respectively, matching the independent JavaScript implementation on that subset. This is aggregate parity on a fixed subset, not a proof of Unicode-equivalent implementations: JavaScript lowercasing and Python casefold can differ. The synthetic fixture only verifies implementation and source-identity gating.

## Design and denominator

- 35 articles, 1,204 annotated paragraphs, 11,873 questions; 5,928 answerable and 5,945 annotated unanswerable in their **given paragraph**.
- All 20,302 provided answer spans for the answerable questions match exact source offsets. Of the 5,928, 4,964 have a majority-voted identical answer span; 1,147 have at least one valid answer containing a digit (a simple marker, **not** a validated date/quantity classification).
- Reconstruct an article candidate context by concatenating its annotated paragraphs in dataset order. It is not the complete historical article, not the original HTML, and not a machine-facing publisher representation. Only selection is measured, not extraction.
- A selected passage counts as evidence only if it contains an entire labeled source span at the correct offset; matching answer words elsewhere do not count. The majority-agreed subset and digit-containing subgroup are also recorded. No answer model or abstention classifier is exercised.
- The 5,945 unanswerable cases have no gold answer in the provided paragraph (5,930 have plausible distractor annotations). They are checked as data-contract controls, not scored as unanswerable across a reconstructed article. This does not measure no-answer classification.

Compare paragraph ranking, three fixed window/stride sizes using distinct query-word coverage then token match count and offset, and BM25 on identical 800/600 windows (k1=1.2, b=0.75). No test-time query rewrite or observed-result variant tuning is used. Selected-character totals count overlapping text separately, so they are not unique-character or token budgets.

## Measured exact gold-span recall

All percentages below use the 5,928 answerable questions. No threshold was selected on a held-out test set; these are calibration results on the public development set.

| Candidate / ranking | Top 1 | Top 3 | Top 5 | Top 10 |
|---|---:|---:|---:|---:|
| Annotated paragraph / lexical | 68.40% | 84.62% | 89.27% | 94.21% |
| 400/200 / lexical | 65.28% | 80.48% | 84.90% | 90.13% |
| 800/600 / lexical | 69.47% | 85.07% | 89.59% | 94.53% |
| 1,600/1,200 / lexical | 71.91% | 88.66% | 93.40% | 97.20% |
| 800/600 / BM25 | 75.76% | 89.95% | 93.40% | 96.66% |

BM25 on the same 800/600 windows recovers 226 additional questions at top 5 relative to the lexical baseline (+3.81 percentage points), with 3,982.5 versus 3,990.6 mean selected characters. Its top-10 coverage is 5,730/5,928; 198 exact gold spans remain unavailable in the selected context. The 1,600/1,200 lexical windows reach 5,762 at top 10 but consume approximately twice the mean character budget.

The full benchmark processed all 11,873 records and 29,640 answerable-ranking operations across five variants in **4.602 seconds** (approximately 2,580 records/s; local evaluation runtime only, excluding source acquisition and transfer). An independent full rerun took 4.649 seconds and reproduced all non-timing aggregates exactly. This is not a network acquisition throughput measurement, and the 29,640 ranking operations, various k values, and overlapping contexts are not independent samples.

A stronger ranking or larger context can reduce measurable selection omissions; it does not establish that the overall AI information chain preserves meaning. This benchmark does not include independently annotated preservation of decision qualifiers, not actual external AI systems, not source-level loss, and not global website prevalence. Population-level inferences need an independently designed evaluation frame. A separate same-revision publisher-structured-data lane is needed to test representation preservation.

No new registered research runs/observations/findings, no active lease, no changes to Run 171 or its state/log/receipt/LIM badge; no resumed hourly acquisition.
