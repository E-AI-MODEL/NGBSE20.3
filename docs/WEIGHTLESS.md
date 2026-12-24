# Weightless seeds: what the travelling ones did

Gap, then seed, then a new search, with the seed remembered but not believed. This loop already runs in the SIL pipeline: version conflicts, changes over time and unsupported claims become seeds, seeds lead to lookups and searches, and open questions travel to the next run with no authority (`_carry_in`, `carry_reassess`, `carry_out` in `sil_pipeline.py`). In the recorded runs below a travelling seed woke when a new observation named one of its records, slept otherwise, and expired after three runs asleep.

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

## Follow-up from the question (24 December 2026)

The table above was made by a rule that searched for the record number. That rule is replaced in `sil_pipeline.py`. It serves canon invariants 2, 5 and 7 and changes these counts: searches and lookups per seed, repeats, expiries, and lookups cited in a finding.

1. **The question travels as recorded values** (`inquiry`): record, field, both versions, publisher, claim text. Before, a claim seed carried only `claim:<hash>`. In the last run's `carry.json` 64 of the 105 claim seeds named a claim that its own journal does not hold. For older files the question is read back from the journal in which it arose, after the usual chain check. If that journal is missing, the seed is counted as unreadable and asks nothing.
2. **The next step follows from what was absent** (`follow_up_steps`). It is a fixed table without scores or word comparison:

| Absent | First step | Then |
|---|---|---|
| Why a reference in a GitHub advisory changed | The CVE record as it stood up to that moment | The publisher's own change proposals |
| Why a score, range or text in a GitHub advisory changed | The publisher's own change proposals | The CVE record up to that moment |
| Why a KEV entry changed | The CVE record up to that moment | |
| An expected second version | The history of that file | |
| What explains a difference between two copies | NVD change history | The publisher's own change proposals |
| Whether two linked records agree | Each of the two records | |
| Whether a party takes data from a publisher | That party's own commits, once per party | |
| EPSS movement, two NVD events in one second, model claims | No step: no authorized source is known that could answer | |

3. **A seed wakes on its own subject**, the same field of the same record, and only if a step is left. Steps taken travel along (`asked`). One step per seed per run, one seed per step. A failed request does not count as taken. Steps that would stay unused go to questions that were never put, longest asleep first (added after the live run below).
4. **Seeds can now really expire.** A seed without a step sleeps, also when its record is seen again. An expired question stays expired; a later change to the record is a new question. A question for which a step is known does not expire before it was put at least once (added after the live run below).
5. **A match is a hypothesis.** If the CVE record gained exactly the same reference inside the interval, `explain` records an `[explanation]` claim with context links and the finding names it as a possible origin. It supports nothing and closes no gap. `sil_verify.py` recomputes it from the captured bytes.
6. **BALLM** is shown up to five questions whose steps are used up. Its proposals enter through the unchanged intake and gatekeeper. They cannot wake a seed or keep it alive.

### Comparison: rules fixed before the run

`sil_followup_compare.py`. Both rules get the 165 seeds that travelled into run 4 and the observations of run 4. Old rule: the 19 searches that run made for them. New rule: `carry_reassess` itself, cut off at the same number of steps in the pipeline's own order. Both run live at the same time, on GitHub only, without a token.

- **Question:** one change to one GitHub advisory for which both captured files are in the pilot. There are 19. GHSA-q92j-grw3-h492 is left out, because it was looked at while the rule was written.
- **Answer candidate:** retrieved material that names the record, holds an exact value that changed, and is dated inside the interval in which it changed. For a CVE record the value must be absent from the version before. For search results the full text of every hit counts, also hits that the pipeline would not have read; this favours the old rule.
- **Called better** only if more questions get an answer candidate at the same number of steps. Requests are reported, because a lookup costs up to three and a search one.
- **Known bias:** the maker of the rule also chose the measure, and the measure asks what the question asks. It does not show that a finding matters more, and it is not the [longitudinal experiment](EXPERIMENT-LONGITUDINAL.md).

### Result

| 19 questions, 19 steps each | Old rule | New rule |
|---|---:|---:|
| Requests | 19 | 43 |
| Questions asked | 11 | 11 |
| Material that names the record | 3 | 11 |
| Material that holds a changed value | 0 | 9 |
| **Answer candidate** | **0** | **8** |

By the rule above the new follow-up is better on these questions. What limits that:

- **It is one mechanism, seen eight times.** All eight are Linux kernel records in which the kernel's own container gained a commit reference on 19 December around 13:00 UTC. The GitHub advisory showed it about 35 hours later. These are not eight independent successes.
- **Three questions stayed open**, all about PraisonAI: the CVE record did not gain the value inside the interval. Eight questions were asked by neither rule, because run 4 did not see those records.
- **The other steps gave little.** Of five searches in a party's own commits one had a hit. Of two searches for change proposals one had a hit, without the changed value. The 22 steps after the cut-off were not run.
- **It costs more requests.** With 19 requests the new rule would have reached two of the eight. In the pipeline carried steps are therefore capped at the tested number (`carry_steps`); the rest stays open.
- **No new finding.** The eight changes were already reported in run 3. A next run would name the origin under a repeated finding, as a hypothesis.

**Deviation from the rules.** In the first attempt GitHub's shared limit for anonymous use was exhausted: all 12 CVE lookups of the new rule failed (0 to 0, `first-attempt-rate-limited.json`). In the second attempt only the lists of commits came from a local clone of `CVEProject/cvelistV5`; the files came from GitHub as usual, and rule, questions and measure were unchanged. The cap was added after the result and does not change which steps were compared.

Bytes and log: `experiments/sil-reproduction/followup/`. Recount: `python experiments/sil-reproduction/sil_followup_compare.py score experiments/sil-reproduction/followup`.

### The first live run showed a fault

[Run 51568762852](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/51568762852) on `56a1387`, reference 24 December 10:47:18 UTC, tarball `abd24d461ff1be2b0f07e5c575b648f578ce4bf8d3f1a07d9f9dcb26d0b3d36a`. Of 181 seeds 3 woke, 156 slept and 22 expired. Three of 19 steps were taken; no origin was found.

Three days after the last run nearly all records in view were new, so old subjects did not return. All 22 expired seeds still had a step that nobody had taken. The comparison above could not show this, because it reused the observations of a run made within the hour. The run is not used as a pilot, so nothing expired in the chain.

Corrected: unused steps go to questions that were never put, and no question with a known step expires unasked. An answer about an advisory that did not return is kept as a hypothesis under `carried_explanations`. Such a seed is asked without a new trigger; that is a choice, bounded by `carry_steps`, and it gives the seed no weight. `sil_seed_lives.py` counts it apart as `first_asked`.

## Two attempts that did not work

Both tried to find gaps in ordinary texts by comparing words, without a model. The code was removed; it stands in commit `275810cfd52442513f4e9c551885fd35fd3502de` with its full record. Each had rules fixed beforehand and one practice run on 20 questions. No test questions were used.

1. **Question words that no text mentions** ([run 51442848652](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/51442848652)). A few texts together mention nearly every word: 3 of 320 word pairs stayed open with seeds, 4 with notes, 4 with reading on.
2. **A theme that only one text raises** ([run 51448487865](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/51448487865)). Seeds opened 131 new angles, notes 357, reading on 2567. A rare word is not a silenced theme: the seeds followed `obstetrics`, `categories`, `research` and `tells`. The measure was weak too.

A gap that rests on a recorded value, version or claim can be traced. A gap that rests on a missing word mostly cannot.
