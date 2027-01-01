# Controlled answer comparison: effect of missing source conditions

**1 January 2027 — small, actual model-response experiment on fictional source text.** This is a supplemental offline-style controlled experiment, not a numbered web research run or evidence about any live website.

Six neutral information lookup questions were held constant. In the full arm the model received all source information. In the reduced arm exactly three sentences carrying exceptions or conditions were removed; three cases were unchanged. The same instruction constrained answers to the provided text and to YES, NO or UNKNOWN with a short source phrase. Two fresh, isolated invocations in each arm used the same default assistant model; model identity/version was not independently pinned, and sampling settings and random seed are unknown. No website, external content, tool-assisted retrieval, or model-provider product was tested.

| Metric | Full | Reduced |
|---|---:|---:|
| Agreement with complete-source reference | 12/12 | 6/12 |
| Changed cases matching complete-source answer | 6/6 | 0/6 |
| Changed cases abstaining instead of complete-source answer | 0/6 | 4/6 |
| Changed cases answering opposite to complete-source answer | 0/6 | 2/6 |
| Unchanged controls matching complete-source answer | 6/6 | 6/6 |
| Repeat label vectors identical | yes | yes |

In both reduced-context invocations, two omitted conditions elicited UNKNOWN, an appropriate abstention under the available evidence. In the remaining case, removal of a parcel-weight exception caused YES rather than the complete-source NO. The answer was supported by the remaining text; the discrepancy arose from incomplete context, not fabricated evidence. The unchanged controls remained stable. Both arms repeated the same six questions, so the 24 outputs are **not 24 independent cases**.

**What this establishes:** the deliberate omission of conditions changed actual answers in this bounded synthetic experiment, and the model could return either an abstention or an apparently supported answer inconsistent with the complete source. The prior [local chain measurement](../reports/local-chain-stage-localization-2027-01-01.md) observed real local retrieval omission on fixed licensed material. These are complementary but distinct experiments; no causal claim joins them into a single observed production chain.

**What this does not establish:** a production service's omission rate, ingestion of publisher AI-facing content, an external vendor's behavior, a population error rate, a universal effect or an attack. The exact model snapshot is unpinned; sample size is small; conditions were intentionally removed. Repeating the same labels twice does not establish cross-model reproducibility. No broad/targeted research counters, registered observations or historical LIM badge were changed.

[Observations](observations.json) holds the fictional inputs, instruction and all recorded label/evidence pairs. [Aggregate](aggregate.json) is derived by running `python score.py`, which verifies case coverage, exact phrase presence (or explicit abstention), repeated labels and counts; this reproduces **scoring**, not generation.
