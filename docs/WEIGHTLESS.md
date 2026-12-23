# Weightless seeds: what the travelling ones did

Gap, then seed, then a new search, with the seed remembered but not believed. This loop already runs in the SIL pipeline: version conflicts, changes over time and unsupported claims become seeds, seeds lead to lookups and searches, and open questions travel to the next run with no authority (`_carry_in`, `carry_reassess`, `carry_out` in `sil_pipeline.py`). A travelling seed wakes when a new observation names one of its records, sleeps otherwise, and expires after three runs asleep.

`sil_seed_lives.py` counts what became of them. It reads verified journals and writes nothing. It serves canon invariants 5, 6 and 7.

    cd experiments/sil-reproduction
    python sil_seed_lives.py --summary pilot/20261220T221542Z-ngbse pilot/20261220T223522Z-ngbse pilot/20261221T031819Z-ngbse pilot/20261221T040143Z-ngbse

## The recorded chain of four runs

| | Run 2 | Run 3 | Run 4 |
|---|---:|---:|---:|
| Seeds that travelled in | 136 | 136 | 165 |
| Woke / slept / expired | 129 / 7 / 0 | 109 / 27 / 0 | 140 / 25 / 0 |
| Searches made for them | 16 | 7 | 19 |
| Of those, a search an earlier run had already made | 1 | 7 | 7 |
| Pages first reached through them | 17 | 10 | 12 |
| Of those, read | 9 | 5 | 8 |
| Of those, cited in a finding | 0 | 0 | 0 |
| Pages from other searches cited in a finding | 0 | 0 | 11 |

Of 165 seeds, 31 worded a search and 11 reached a page that nothing else had listed.

What this shows:

- **Travelling works, and it reaches pages.** Thirty-nine pages were first reached through a travelling seed.
- **None of them changed a finding so far.** Only run 4 can say this: in runs 2 and 3 no page from any search was cited, so their zeros mean nothing.
- **Waking is too easy.** Most seeds woke in every run, because the next run looks at the same records. Of all wakings, 336 had no search of their own, often because another seed on the same record had it. In run 3 every search was a repeat.
- **A woken seed does not ask its own question.** It searches GitHub issues for the bare record number, whatever the gap was. "Why did this field change?" and "why do these versions disagree?" lead to the same search. The seed is remembered, but what was absent is lost on the way.
- **Expiry was never tested.** The four runs lie within six hours.

This is a count over one chain, not the [longitudinal experiment](EXPERIMENT-LONGITUDINAL.md). There is no notes arm that carries anything between runs, and nobody judged whether a page mattered.

## Two attempts that did not work

Both tried to find gaps in ordinary texts by comparing words, without a model. The code was removed; it stands in commit `275810cfd52442513f4e9c551885fd35fd3502de` with its full record. Each had rules fixed beforehand and one practice run on 20 questions. No test questions were used.

1. **Question words that no text mentions** ([run 51442848652](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/51442848652)). A few texts together mention nearly every word: 3 of 320 word pairs stayed open with seeds, 4 with notes, 4 with reading on.
2. **A theme that only one text raises** ([run 51448487865](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/51448487865)). Seeds opened 131 new angles, notes 357, reading on 2567. A rare word is not a silenced theme: the seeds followed `obstetrics`, `categories`, `research` and `tells`. The measure was weak too.

A gap that rests on a recorded value, version or claim can be traced. A gap that rests on a missing word mostly cannot.
