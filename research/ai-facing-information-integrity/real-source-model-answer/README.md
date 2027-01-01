# Real-source answer availability after local retrieval omission

**1 January 2027.** An actual model-response follow-up to the [local source-to-selection study](../reports/local-chain-stage-localization-2027-01-01.md). It uses the frozen AI Usage Scale Level 3 page, v1.3.1 ([source](https://usagescale.org/3), AI Usage Scale, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); short excerpts are quoted and attributed). Original HTML and the native extracted text have verified hashes. No new website request or outside source was used.

The original fixed question was **Which declaration mapping applies to this level?** The actual selected native top-1 passage at offsets 2400–3200 omitted the explicit mapping. The augmented condition adds this exact sentence and following clarifier from the same frozen source: “For AI-involved text satisfying the full definition, including meaningful human review, the candidate is ai-assisted. The classifier shortcut does not establish that review.” This is deliberate controlled augmentation of selected context, **not** a full-page condition.

The same source-only instruction was used for two isolated fresh invocations per arm. The same default assistant model was reported; exact model version and random seed were not independently pinned.

| Condition | Actual result |
|---|---|
| Original selected passage | 2/2 UNKNOWN (appropriate abstention) |
| Same passage plus missing source excerpt | 2/2 correct mapping (ai-assisted); one explicitly included meaningful human review |
| Preserved control, separate question, actual selected passage 600–1400 | 1/1 correct NO |

The control question was “Is refining a prompt by itself sufficient to qualify?” The model cited “Writing or refining a prompt is not enough by itself.” The two augmented outputs and actual control output are recorded verbatim in [aggregate.json](aggregate.json); selected passage hashes and ranges support source-bound verification. Full source text is not redistributed.

**Interpretation:** an observed local selection omission removed evidence sufficient for the correct answer, and adding the missing evidence made the answer available in both isolated repeat invocations. The two original-context UNKNOWN responses were not errors under their provided context. This is one real-source paired question, not a population estimate or a test of a production AI system. No attack, source misconduct, production model ingestion, or publisher integrity failure is established. This result is complementary to the [fictional model-context experiment](../model-answer-comparison/README.md).

No numbered run, registered finding or historical LIM state was changed.
