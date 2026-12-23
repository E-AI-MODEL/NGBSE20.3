# Weightless seeds: from what is absent to the next search

    python -m ngbse.explore run "question" run.sqlite --scope "..." --public --provider wikipedia --provider pubmed --structured --productive --weightless --rounds 3 --actions 12

Gap, then seed, then a new search. The loop already existed for declared version differences in structured data; `--weightless` lets it start from what ordinary texts leave open. It serves canon invariants 1, 2, 5, 6 and 7. The countable event is `seed_outcome_recorded`.

1. **Gap.** After each round `ngbse/absence.py` reads three absences without a model: a word of the question that no captured text mentions (`question_term_absent`), two words that never meet in one passage (`question_relation_absent`), and an index that gave no lead (`index_silent`).
2. **Seed.** Every such gap becomes a seed with its reason, its question and what would refute it. Admission is wide, authority is not: the weight is 0 and the journal refuses any other value.
3. **Search.** One seed per round words the next search from what is absent, using only the question's own words.
4. **Outcome.** `absence_lifted`, `still_absent` or `not_examined` (no index answered). Finding something raises no weight and closes no gap. A lifted absence can open a new one.
5. **Expiry.** A seed that has not led to a search two rounds after its birth expires. It stays in the journal.

The rules that admission is wide and authority strict, that finding is not promotion, and that a seed must change later inquiry or expire come from the frozen [Shadowseed Pro](https://github.com/E-AI-MODEL/shadowseed-pro) archive (commit `135e99082c772bbe763a44c3f2d5ce8aafdac6d9`). No code was copied.

Limits: words are compared by a crude stem, so a synonym or another language counts as absent. Two words in one passage are not yet a relation. Blind spots outside the question's own words, such as an assumption that all sources share, are not seen. Seeds do not yet travel from one run to the next. Which seed goes first follows a fixed order, not a judgement of value.

## Comparison

Status: stopped after one practice run, because this kind of gap hardly occurs. The test questions are unused.

**Question.** With the same twelve actions, do weightless seeds leave less of a question open than reading on, or than ordinary notes? This is a short test of the mechanism within one run, not the longitudinal experiment in [EXPERIMENT-LONGITUDINAL.md](EXPERIMENT-LONGITUDINAL.md).

**Arms.** *Reading on*: one round, ten hits per search. *Notes*: three rounds, each next search made of the question's first two words and the three words the read passages used most. *Seeds*: three rounds as above. All use the same four indexes; a request that several arms make is sent once.

**Questions.** Practice: the 20 practice questions of [HELDOUT.md](HELDOUT.md). Test: the next 15 of each set in the same hash order, never used before, in `benchmarks/inquiry_v1.json` (SHA-256 `92783388438f856cf71671ff70545a92ce89ed02c586878060fa986936a3f214`). The engine may change after practice. The test runs once and is reported whatever it shows.

**Measure.** Read from the texts each arm captured, the same way for all: pairs of question words that never met in one passage (main), and question words never met.

**Rule.** Seeds **help** only if fewer pairs stay open in total than with *each* control, and no more words stay open than with either. Otherwise they do not.

**Known weakness.** The measure counts what the seeds aim at. It cannot show that a lifted absence mattered, only whether aiming at an absence works better than not aiming.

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

An absence that matters is probably not a missing question word but something that one source raises and the others leave out. The notes arm follows what is said most; a weightless seed should follow what is hardly said. That is not built or measured here.
