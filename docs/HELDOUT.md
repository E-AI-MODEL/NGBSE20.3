# Held-out comparison on questions nobody here picked

Status: complete. Rules were fixed before the first run, the engine after three practice runs, and the test ran once.

## Question

Does the engine with the indexes added in December 2026 (PubMed, Crossref) capture the right evidence more often than with the earlier pair (DataCite, Wikipedia), at the same number of actions?

## Questions

Drawn by hash order from two public sets by `benchmarks/heldout_draw.py`; the file `benchmarks/heldout_v1.json` has SHA-256 `37ed5ccabbc292b282f5d30053d5343d1a5980ebb891ba185e6a3018b3aecc15`.

- **medical:** [PubMedQA](https://github.com/pubmedqa/pubmedqa) (MIT). Research questions with the one article they came from. Each such article is in PubMed, so `found` favours the new arm by construction. It shows whether the route works, not that the engine is better in general.
- **general:** [NQ-Open](https://github.com/google-research-datasets/natural-questions/tree/master/nq_open) (CC BY-SA 3.0). Everyday questions with accepted answers, which mostly come from Wikipedia. This favours the old arm.

Of each set, 10 questions are for practice and 20 for the test. The engine may be changed after a practice run. The test runs once, after the last engine change, and is reported whatever it shows. If the test run breaks down technically it may be repeated, and both runs are reported.

## Rules

- Both arms: six actions, one round, five hits per search, the defaults of `ngbse.explore run`. A request that both arms make is sent once.
- **read** (main measure): a captured document holds an accepted answer (general) or is the article or carries its title (medical).
- **found** (medical only): the article stands among the search leads.
- An answer string can occur in a page by chance, above all a short one. This affects both arms.
- The expansion is called **better** only if `read` rises over all 40 test questions together and neither set loses two or more on balance. Otherwise it is not.
- Forty questions support no claim about other fields, and no significance test is made.

## Practice runs

Read, out of 10 questions per set (old pair of indexes, then all four). Articles found by the new arm in brackets.

| Run | Medical | General | Change made before this run |
|---|---:|---:|---|
| [51434012986](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/51434012986) | 0 → 4 (10) | 7 → 7 | none |
| [51435877004](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/51435877004) | 0 → 9 (10) | 7 → 5 | PubMed records read through NCBI's interface for programs; the record page answered every program with a bot check |
| [51437099475](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/51437099475) | 0 → 8 (9) | 8 → 8 | at most half of a round goes to searches once there is a lead; four searches had left two actions for reading |

DataCite was often `unreachable` in these runs: a probe showed long questions taking more than the eight-second limit. Both arms share this and it was not changed.

## Test run

[Run 51438237915](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/51438237915), commit `267e6dccfb285a62c8bf9e5cce72ef99ad9ae1cc`, one run, no repeat.

| | Old pair | All four | Gained | Lost |
|---|---:|---:|---:|---:|
| medical, article found | 0 of 20 | 17 of 20 | 17 | 0 |
| medical, article read | 0 of 20 | 13 of 20 | 13 | 0 |
| general, answer read | 16 of 20 | 16 of 20 | 0 | 0 |
| **read, both sets** | **16 of 40** | **29 of 40** | **13** | **0** |

By the rule above the expansion is **better**. Actions used: 201 by the old pair, 231 by all four, out of 240 allowed.

What this does and does not show:

- The gain is medical only, and comes from PubMed. The medical set contains only questions whose article is in PubMed, and the old pair does not index such articles, so a gain was to be expected. What had to be shown is that the engine finds, picks and reads them within the same budget.
- Crossref was searched in 0 of 40 test questions: a lead was always there after three searches. Nothing here shows that Crossref helps.
- On everyday questions there was no gain. There was no loss either, which the second practice run did show before the search limit was added.
- In four medical questions the article was found but not read. Choosing between leads is still by rank alone.
- Whether the engine then draws a right conclusion was not measured, nor were gaps, seeds, revisions, the archive route or the SIL pipeline.
- These test questions are now seen. A later change needs a new draw.
