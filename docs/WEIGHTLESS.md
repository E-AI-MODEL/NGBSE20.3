# Weightless seeds: from what is absent to the next search

    python -m ngbse.explore run "question" run.sqlite --scope "..." --public --provider wikipedia --provider pubmed --structured --productive --weightless --rounds 3 --actions 12

Gap, then seed, then a new search. The loop already existed for declared version differences in structured data; `--weightless` lets it start from what ordinary texts leave open. It serves canon invariants 1, 2, 5, 6 and 7. The countable event is `seed_outcome_recorded`.

1. **Gap.** After each round `ngbse/absence.py` reads four absences without a model. First a theme that one text uses at least three times and connects with the question, while none of at least two other texts does (`lone_voice`). Connected means: in one passage with two words of the question. Then a word of the question that no captured text mentions (`question_term_absent`), two words that never meet in one passage (`question_relation_absent`), and an index that gave no lead (`index_silent`).
2. **Seed.** Every such gap becomes a seed with its reason, its question and what would refute it. Admission is wide, authority is not: the weight is 0 and the journal refuses any other value.
3. **Search.** One seed per round words the next search from what is absent, using the question's own words and, for a lone voice, that one theme word (letters only, at most 30). No other source text enters a query.
4. **Outcome.** `absence_lifted`, `still_absent` or `not_examined` (no index answered). Finding something raises no weight and closes no gap. A lifted absence can open a new one.
5. **Expiry.** A seed that has not led to a search two rounds after its birth expires. It stays in the journal.

The rules that admission is wide and authority strict, that finding is not promotion, and that a seed must change later inquiry or expire come from the frozen [Shadowseed Pro](https://github.com/E-AI-MODEL/shadowseed-pro) archive (commit `135e99082c772bbe763a44c3f2d5ce8aafdac6d9`). No code was copied.

Limits: words are compared by a crude stem, so a synonym or another language counts as absent. Two words in one passage are not yet a relation. What no captured text says, such as an assumption that all sources share, is not seen. A lone theme can be a side track of one text; that is why it weighs nothing. At most eight are kept as seeds at a time, and the gap says how many were not. Seeds do not yet travel from one run to the next. Which seed goes first follows a fixed order, not a judgement of value.

## Comparison

Status: stopped after the practice run, with a negative result. The rules were fixed before it and not changed after. The test questions are unused.

**Question.** With the same twelve actions, does following what one source says open more than following what most sources say? This is a short test within one run, not the longitudinal experiment in [EXPERIMENT-LONGITUDINAL.md](EXPERIMENT-LONGITUDINAL.md).

**Arms.** *Seeds*: three rounds, each next search follows a lone voice first. *Notes*: the same engine, rounds and budget, with one difference: it follows the theme that most texts share. *Reading on*: one round, ten hits per search. A request that several arms make is sent once.

**Questions.** Practice: the 20 practice questions of [HELDOUT.md](HELDOUT.md). Test: the next 15 of each set in the same hash order, never used before, in `benchmarks/inquiry_v1.json` (SHA-256 `92783388438f856cf71671ff70545a92ce89ed02c586878060fa986936a3f214`). The engine may change after practice, the measure and the rule may not. The test runs once and is reported whatever it shows.

**Measure.** New angles: themes that at least two texts connect with the question at the end, at most one of them from the first round. Words that a follow-up search asked for do not count, so no arm is paid for finding its own word.

**Rule.** Seeds **help** only if they open more new angles in total than *each* control and win on more questions than they lose against each. Otherwise they do not.

**Known weakness.** A new angle is a word that two texts share near the question. Whether it matters was not judged by anyone.

### Practice run of this version

[Run 51448487865](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/51448487865), 20 questions. Seeds and notes started from the same texts on all 20.

| | Reading on | Notes | Seeds |
|---|---:|---:|---:|
| New angles | 2567 | 357 | 131 |
| Questions where seeds opened more / fewer | 2 / 10 | 0 / 3 | |
| Prose texts read | 60 | 49 | 46 |
| Actions used | 239 | 218 | 218 |

By the rule, following a lone voice did **not** help. Three reasons show in the results:

- **It rarely started.** On 4 of 20 questions a theme worded a search. Elsewhere fewer than three prose texts had been read: more than half of the sources read were metadata records, which have no voice. Both follow-up arms then did the same thing.
- **A rare word is not a theme.** The lone voices followed were `obstetrics`, `categories`, `research` and `tells`. Two of the four met a second voice. None names a perspective that the others leave out.
- **The measure is weak as well.** It counts every word that two texts share near the question, up to 723 for one question, and so mostly rewards reading more long pages. The size of the gap between the arms therefore says little.

Counting words does not find what sources leave out; that takes reading for meaning. In the canon this is the part of BALLM: a model may propose an absence, deterministic code checks its basis and keeps its weight at zero, and someone else judges it. The loop, the zero weight, the outcomes and the expiry built here can carry such proposals, but `--weightless` does not accept a model yet.

## First version

It asked only for question words that were never met, and counted pairs of them left open.

### Practice run

[Run 51442848652](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/51442848652), 20 questions, 240 actions allowed per arm.

| | Reading on | Notes | Seeds |
|---|---:|---:|---:|
| Question words never met, of 113 | 0 | 0 | 0 |
| Pairs of them never met, of 320 | 4 | 4 | 3 |
| Actions used | 240 | 240 | 204 |
| Sources read | 160 | 149 | 100 |

The loop ran: 19 seeds worded a search (6 absences lifted, 3 still absent, 10 not examined because the index failed again), 20 were still remembered at the end and one was gone before its search. One pair on 320 is no difference to build on.

What it shows is that the gaps are the weak part, not the loop. A few captured texts together mention nearly every word of a question, so nothing seems absent. Of 40 seeds, 34 were about an index that stayed silent, which is a matter of plumbing, and only 6 about a missing relation. The medical questions are titles of existing articles, which makes this worse.

An absence that matters is probably not a missing question word but something that one source raises and the others leave out. The notes arm follows what is said most; a weightless seed should follow what is hardly said. The second version tried that with word counts.
