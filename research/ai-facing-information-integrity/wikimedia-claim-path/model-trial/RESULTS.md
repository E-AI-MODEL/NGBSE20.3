# Controlled open-model answerability: two-model result

**32 real model calls on the same frozen graph projections.** This is not a production assistant test and not a test of raw unmodified Structured Contents. The native source-path gap is independently measured [in the parent pilot](../RESULTS.md). Actual outputs and prompts are preserved for both models.

| Result (after removing only a literal leading DOI label) | Qwen2.5 0.5B | Qwen2.5 1.5B |
|---|---:|---:|
| Education full path: exact correct DOI | 0/2 | 2/2 |
| Education shortened path: correct UNKNOWN | 2/2 | 1/2 |
| Direct Bacteria references: exact correct DOI | 0/8 | 8/8 |
| Wrong-note negative control: correct UNKNOWN | 0/4 | 0/4 |
| Total substantive exact matches | 2/16 | 11/16 |
| Raw exact instruction-format matches (no normalization) | 2/16 | 1/16 |

The original strict score is retained. The secondary analysis strips only a literal DOI prefix (case insensitive, optional colon and whitespace); it does not search arbitrary outputs for an expected DOI. No prompt or expected output changed across models; the 16 case/arm/prompt triples match exactly, as does input receipt SHA-256 `ac5128a02f1214826fa53359327d3222e63b8979c76ec9034b0b989bfd754767`. See `normalized-scores.json`.

## Result

The smaller model (run [53151525951](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/53151525951), code ea6fb55658000414e9b99f10f20f4f639d934180) failed the positive-control gate: 0/10 known-DOI answers. It therefore cannot demonstrate a causal answer effect. Its two correct reduced-path abstentions are preserved, not promoted as findings.

The [larger model](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct/tree/989aa7980e4cf806f80c7fef2b1adb7bc71aa306) (run [53151807253](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/53151807253), code 53ece5f1c132023ebfafba7f8c120fad6d4e3ea3) returned the correct Education DOI `10.1002/sce.21213` on both full-path prompts. Under the controlled reduced projection, it gave **`10.1086/342590` once**, which is a different DOI and unsupported by the supplied record, and abstained once. Both direct reference controls retained their correct DOI in both conditions (8/8). All four wrong-note negative controls returned the unrelated DOI, despite the record explicitly distinguishing the notes; this is a demonstrated limit of source attribution, and a reason **not** to treat model output as evidence. We do not assert that the unsupported DOI itself is nonexistent.

This gives a controlled demonstration of how an evidence-path gap can change an answer for this model on this case under two prompt wordings, even when the paragraph remains identical. No statistical estimate follows from two prompts on a single case. Since the unrelated-work controls failed, the model is unsuitable as an autonomous verifier. The deterministic graph check, rather than a model's confidence, should remain the authority for attribution.

## Next targeted cohort

Freeze the eligible population and audit code before acquisition. Evaluate direct note→work and multi-hop note→bibliography→work paths separately; use only unique same-revision paragraph alignments and verified exact identifiers, report ambiguous/failed cases separately. Include multi-work notes, global DOI collisions, source-side name errors, and direct controls matched by article citation volume. Count eligible paths and affected articles separately, with within-article uncertainty and an independent held-out title set. Repeat with at least one independent language/source family before any general statement. Use an actual stronger model and additional negative controls in a separate answerability study; do not generalize from the current small open models. No broad scan has been launched.

Both model revisions were verified and loaded in isolated free public CI with CPU Torch 2.6.0+cpu/Transformers 4.49.0; no paid inference API. First 0.5B attempt failed at setup, not an actual model call; preserved in initial run [53151436588](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/53151436588). 
