# Held-out comparison on questions nobody here picked

Status: rules fixed before the first run.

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
