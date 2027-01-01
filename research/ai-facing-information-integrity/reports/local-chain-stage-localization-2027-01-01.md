# Local chain-stage localization: source to selected evidence

**Bounded offline follow-up, 1 January 2027.** Companion to [the semantic preservation pilots](semantic-preservation-pilots-2027-01-01.md), not a new numbered run or a claim that external AI systems lost or misused information.

## Design

Two fixed rights-qualified human-facing HTML documents were reused: the neutral official government sample and the versioned educational reference from the preceding pilots. Their prior structured-source comparisons establish 13 selected explicit proposition markers (8 and 5 respectively). Thirteen neutral questions were fixed before measurement.

The actual local processing stages were:

1. Extract the full static HTML text independently with NGBSE's standard-library HTML parser and lxml's HTML parser, using the same declared hidden-element exclusion; neither executes document content.
2. Run the existing native NGBSE lexical ranking on each extraction, with its unchanged 800-character windows, 600-character stride, distinct query-word overlap followed by matching token count and source offset. Compare top 1, 3 and 5 passages.
3. Produce an exact extractive slot answer only when its prevalidated marker is actually present within one selected passage; otherwise return unknown. No free-form model answer or external AI was used.

The tested native [HTML extraction implementation](https://github.com/E-AI-MODEL/NGBSE20.3/blob/7bb3924a4b95ab565a94b043b7819cfd21d046a9/ngbse/documents.py) and [retrieval contract](https://github.com/E-AI-MODEL/NGBSE20.3/blob/7bb3924a4b95ab565a94b043b7819cfd21d046a9/ngbse/document_contract.py) are byte-identical to the local versions used.

## Measured result

Both parser streams produced exactly these counts; they are two processing paths over the same examples, not independent samples.

| Chain stage | Government sample | Educational reference | Total |
|---|---:|---:|---:|
| Source-validated selected markers | 8/8 | 5/5 | 13/13 |
| Present after full static extraction | 8/8 | 5/5 | 13/13 |
| Present in top 1 selected passage | 8/8 | 1/5 | 9/13 |
| Present in top 3 selected passages | 8/8 | 4/5 | 12/13 |
| Present in top 5 selected passages | 8/8 | 4/5 | 12/13 |

The deterministic extractive answer checks reproduce the selected-passage coverage: 66 grounded extracts and 12 unknowns across 78 repeated parser/question/top-k checks. These are not 78 independent documents or questions. Every grounded extract was verified as an actual normalized substring of its selected passage and source. No unsupported answer was filled in. Two isolated synthetic controls (known date and deliberately removed date) pass, separately from the measured source results.

**Localization:** the selected markers are available after both complete extractions. Some become unavailable within the subsequently selected context. Thus the measured omission arises at selection/retrieval, not at source publication or extraction. In this fixed test there is no evidence of a source contradiction or full-extraction loss.

A post hoc diagnostic, after the primary result was frozen, traced the one remaining top-5 omission. The correct source marker exists in both extracted texts. In the native static-text extraction, its window ranks 12th, with one query-word overlap. In the independent lxml extraction, the marker's window has zero query-word overlap and is omitted from all ranked candidates. The primary top-k result was not changed or tuned.

## Interpretation and limitations

This is reproducible behavior of the tested deterministic local lexical method on a very small fixed panel. It is not a new claim that retrieval recall is an unknown general phenomenon. Potential contributors include limited top-k, fixed window boundaries, differences in whitespace and token adjacency between extraction methods, and vocabulary mismatch between question and source. Enlarging context recovered some measured omissions but did not solve all of them at top 5. This is evidence for evaluating chain stages separately, not proof of harm, actual external model behavior, or general web prevalence.

The full measurement was replayed with byte-identical aggregate results. The frozen plan, extraction/passage identities, answer verification and diagnostic evidence are retained separately with their authorized source proofs. No new public source was contacted for this measurement, no model was invoked, and no new registered research observations or confirmed findings were added. Run 171, the closed lease, public state, log, receipt and LIM badge remain unchanged; previous acquisition remains paused.
