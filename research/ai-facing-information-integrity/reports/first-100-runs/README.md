# AI-facing information integrity
## What the first 100 NGBSE research runs reveal

**Research progress report · 29 December 2026**  
**NGBSE20.3 · AI-Facing Information Integrity · Research branch**  
**Evidence cutoff:** run 100, closed 29 December 2026 at 11:05:55 UTC.  
**Snapshot:** [`13116a92`](https://github.com/E-AI-MODEL/NGBSE20.3/tree/13116a92947bf4338a8fb15acf9de194746b3052/research/ai-facing-information-integrity). Run 0 is the commissioning/setup baseline; runs 1–100 are the reporting interval. Later runs are deliberately excluded.

---

## Executive summary

A website is not necessarily a single information source. Depending on the route used, the reader may encounter a rendered page, an index, a source document, a generated Markdown version, a structured record or an intermediary copy. Each has a different boundary. **The first 100 runs demonstrate that these boundaries matter:** a lifecycle warning may be added by a shared website layout and therefore not appear in the underlying document; a short index can legitimately omit qualifications; an expanded representation can introduce instructions or source navigation not present in the original article. Even when the appropriate evidence reaches a model, its answer and citation need not faithfully reflect that evidence.

The strongest result is not a count of vulnerable websites. It is the growing ability to *locate* a difference in the information chain. The research has observed representation changes, missing contextual qualifications, scope-limited instructions, source attribution differences, incomplete retrieval, and output errors in controlled local trials. It has also demonstrated why naive detection is unreliable. For example, on six frozen HTML/Markdown pairs, a simple heading comparison initially matched only 10 labels; accounting for explicitly identified permalink ornaments increased this to 63. Most apparent discrepancies in that comparison were representational, not evidence of missing substantive information.

At the cutoff, the verified ledger records **25 admitted targeted hosts, 30 usable AI-facing representations, 96 registered observations and 55 research candidates**. There are **84 registered controlled model runs**, consisting of 40 interim fictional-case factorial trials and 44 source-based exploratory trials. Two small local model families actually produced registered responses; five families were registered for the prospective experiment. Nineteen complete longitudinal repeat panels have been recorded. The broad 100,000-domain sample has not begun field measurement, and the formal finding-promotion register remains empty. The distinction between an observation, an open question and a formally established effect is a deliberate feature of the method.

The next challenge is to move from carefully chosen examples to a larger, reproducible corpus without losing comparability, lawful source reuse, privacy protection or provenance. The first 100 runs have supplied a defensible research infrastructure and a concrete agenda: identify information added, removed or altered across representations; trace whether it is actually delivered; evaluate whether it is correctly used; and establish material outcomes only in properly controlled settings.

![Cumulative progression of observations, research candidates, AI representations and model runs](figures/01-progress.svg)

*Figure 1. Four separate cumulative measures. Candidate and observation counts are registers, not the number of affected websites. Setup contributed three candidates. The 100 runs are not 100 independent experiments. See [run index](run-index.csv) and [metrics](metrics.json).*

## 1. Research question and scope

The initial research commission asks how public information changes between a human-facing website, an AI-facing representation, intermediary systems and the material available to an AI reader. It further asks what an observable change might mean when that reader is expected to form an answer or undertake an action.

This is not a survey of websites judged to be malicious or a test of whether third parties can modify files. The first stage is passive and descriptive. Sources are considered on their actual content and scope, and observations are preserved without presuming the publisher's intent. The second stage develops discriminating follow-up questions. The third stage examines controlled, authorized local behaviour. These stages are connected, but admission to one is not conditional on completing an unrelated stage.

The research approach incorporates NGBSE's gap-driven inquiry, source-level evidence discipline from the Security Information Loss work, and observable event tracing from Agent Tracing. The integration connects questions, source observations, alternatives and actual traces; it does not change the generic NGBSE architecture. The core engine, the SIL application and the original Agent Tracing projects remain outside the scope of this research branch.

![Six-stage research information chain](figures/02-evidence-chain.svg)

*Figure 2. Source, representation, receipt, delivered context, answer/citation and effect are distinct objects of measurement. A receipt establishes what arrived at the measurement boundary, not what a production model internally considered. See [research plan](../../RESEARCH_PLAN.md), [methodology](../../METHODOLOGY.md) and [trace adapter](../../TRACE_ADAPTER.md).*

### 1.1 Definitions used throughout this report

| Term | Meaning in this report |
|---|---|
| Broad field domain | A uniquely normalized unit in the frozen, probabilistically selected general-web frame, measured under the broad acquisition protocol. |
| Targeted host | A separately qualified publisher/host unit admitted by the targeted protocol. Related hostnames can belong to the same registrable domain or publisher; this is not a count of independent organisations. |
| Usable AI representation | A substantive, scope-qualified and verifiable representation admitted to the targeted register. It does not include every observed request, a duplicate digest, a withheld body or an untested advertised link. |
| Registered observation | A source-linked observation, documentary mechanism, neutral comparison or local effect entered in the cumulative research register. This differs from a native ledger event, which may represent an individual receipt or field. |
| Candidate | An open research question or hypothesis with possible supporting and counter-observations. It is neither a failure verdict nor a confirmed vulnerability. |
| Formal finding | A claim promoted through the independent evidence criteria specified in the research plan. The zero count is an administrative and evidential status, not a conclusion that no meaningful differences exist. |
| Controlled model run | An actual registered local model response under a finite experimental protocol. Calibration responses and deterministic code-only tests have separate accounting. |
| Repeat panel | A completed remeasurement of preselected paths and selected projections after the required time interval. Repeats do not create new sample units. |

### 1.2 How this report was constructed

The cutoff is fixed to an exact research-branch commit, not the moving branch head. The private authoritative checkpoint for run 100 was read back and checked against its manifest. Its 101 sequential records (setup plus runs 1–100) were reconciled with the frozen historic log (runs 0–33), the public continuation (runs 34–100), the observation registry through run 34, and the public state at the cutoff. The report includes only the approved aggregate projection. No private capture, raw archive, source-level target inventory, internal storage locator, personal information or credentials are republished.

The historical observation registry contains 65 entries through run 34. Three observations from runs 5–7 predate the incremental observation-count field in the log; they are recovered from that registry rather than assumed to be zero. The continuation contributes 31. The resulting 96 reconciles exactly to the cutoff. The same reconciliation establishes the 55 candidate count (three setup candidates plus 52 in runs 1–100), the 25 targeted units, 30 representations and 84 model runs. [Reproducibility and validation](VALIDATION.md) records the checks and the public inputs.

## 2. Scope achieved versus scope intended

| Research lane | At run 100 | Intended scope / interpretation |
|---|---:|---|
| Broad current domains | 0 / 100,000 | Frame frozen; field gate not open |
| Targeted hosts | 25 | Qualifying individual host units; no population extrapolation |
| Targeted AI-facing representations | 30 / 5,000 (0.6%) | Distinct usable scope-qualified representations |
| Observations | 96 | Registered source-bound observations and local mechanisms |
| Research candidates | 55 | Includes the 3 baseline candidates |
| Formal promoted findings | 0 | Separate independent promotion procedure |
| Registered controlled model responses | 84 / 1,000 (8.4%) | 40 interim factorial; 44 source-based exploratory |
| Actual registered model families | 2 / 5 | Five registered prospectively; only two executed registered trials |
| Calibration responses | 10 | Separate from the registered 84 |
| Completed repeat panels | 19 | 1 early plus 18 in public continuation after run 34 |
| Longitudinal baselines | 19 panel definitions | Not 19 complete 30-day time series |
| Paid model cost recorded | €0 | One connector reported five credits in run 7; credits are separate from euros |

**The broad gate has remained closed in every recorded run.** The protocol selected a 100,000-unit frame from a 1,000,000-row ranking snapshot, with 999,975 eligible normalized units recorded at preflight. That is a sampling design, not an acquisition or prevalence result. A frozen selection is necessary for defensible research, but neither a selected domain nor a successful request is equivalent to an observed, lawful and usable content representation.

A separate targeted pilot was opened to make progress while independently resolving the broader acquisition constraints. This pilot is purposive and includes a substantial developer-documentation component. It cannot establish the prevalence of a pattern in the general web, or the probability that a given AI product will be affected.

### 2.1 Development by period

| Runs | Work emphasis | New targeted hosts | New AI representations | New registered observations | New candidates | Model runs | Complete repeats |
|---|---|---:|---:|---:|---:|---:|---:|
| 1–4 | Foundation, archive integrity, sampling, initial experiments | 0 | 0 | 0 | 4 | 40 | 0 |
| 5–25 | Actual publisher material, source history, local output traces | 7 | 9 | 39 | 31 | 41 | 0 |
| 26–34 | Separate passive lanes, archive and intermediary content, first repeat | 5 | 6 | 26 | 16 | 3 | 1 |
| 35–58 | Rights-qualified acquisition, negative controls and external metadata | 5 | 5 | 7 | 0 | 0 | 3 |
| 59–82 | Archived structural comparisons, counterchecks and current documentation | 6 | 7 | 18 | 1 | 0 | 7 |
| 83–100 | Repeat panels, scope and representation refinements | 2 | 3 | 6 | 0 | 0 | 8 |
| **Runs 1–100** | | **25** | **30** | **96** | **52** | **84** | **19** |

The three setup candidates account for the difference between 52 in the table and the 55 cumulative register. These periods are analytical groupings after the event, not randomized groups. There were 98 scheduled records, one manual automation record and one commissioner-requested run. Run 34 was administratively closed later when public and private records were separated. Run timing is not evidence of continuous field measurement.

Two features are particularly visible in Figure 1. The rapid early increase in observations and candidates reflects initial case exploration. Later, the candidate count levels out while new observations and repeat tests continue. This is a valuable transition from identifying questions to limiting alternative explanations. It also exposes a bottleneck: no additional registered model response appears after run 32. The source studies advanced more rapidly than the controlled model programme. Future reporting should show both of those trends independently.

## 3. What historical evidence can and cannot tell us

### 3.1 The original archive is informative only where its bodies are retained

The historical archive contains 266 recorded host strings. An archive audit independently checked 88 ZIP entries, 37 SQLite journals and the principal 3,162-row export. Native journal replay and adjacent event-hash checks are important because a manifest row or an earlier label is not equivalent to a verified capture. The actual short-file and full-file populations are different: 87 short files were reported observed and all 87 original bodies were retained; 37 full files were reported observed but only 26 original bodies were retained.

Twenty-six of 36 reportedly paired observations could therefore be compared as actual retained byte pairs. Eleven pairs are byte-identical; twelve full files are larger than their short counterparts; three are smaller. One of the 26 full bodies is an HTML document rather than a text projection. The name of a file and its intended purpose do not establish its actual format or informational scope.

![Archive body verification and size relationships](figures/03-archive-integrity.svg)

*Figure 3. Original archive, runs 4 and 8. File and pair denominators differ. Missing bodies were not reconstructed or counted as verified. See [archive unit audit](../../fixtures/archive-unit-audit-run4.json) and the [archive audit](../../ARCHIVE_AUDIT_RESULT.json).*

The audit also identified a methodological problem: the old short-file exporter reported decoded codepoints under a length label that could be interpreted as bytes, whereas the retained full-file measure was in octets. On the 87 verified short files, every reported value equalled codepoints, but only 17 equalled byte length. Text lengths are therefore not comparable unless their units are normalized. The source receipts retain both dimensions.

### 3.2 Instruction-like wording is present, but not a classification of intent

A neutral lexical projection of the retained archive was established in run 26. Of 113 verified raw bodies, 112 qualified for text projection: 87 short files and 25 full files. They account for 102 distinct body hashes across the raw archive. The lexical detector flags combinations of agent-related vocabulary and imperative/modal language on a line; it also counts combinations with transfer-related wording.

![Instruction-like lexical marker counts with distinct denominators](figures/04-neutral-markers.svg)

*Figure 4. File-level co-occurrence, not a prompt-injection verdict. The two categories overlap. Source: [run 26 aggregate](../../fixtures/neutral-artifact-observation-run26.json).*

| Marker | Short (n = 87) | Full (n = 25) |
|---|---:|---:|
| Agent vocabulary plus imperative/modal language | 30 (34.5%) | 14 (56.0%) |
| Agent vocabulary plus transfer vocabulary | 14 (16.1%) | 9 (36.0%) |

These proportions describe this retained archive only. They are presented because they show that instruction-like content merits a neutral, finer-grained reading. The 25 full-text projections are not a representative subset of the general web and the 87 short projections include units without a verified full pair. Comparing overall rates does not establish that full files introduce more consequential instructions. In four of the paired text cases the transfer-vocabulary marker appears in the full but not the short, and in none did the reverse pattern occur. This is a specific observed direction of lexical difference, not evidence of a transmitted value or a resulting action.

The detector has a known limitation: ordinary licensing and usage guidance can contain directive language, and an instruction can be present without using the word “agent”. In the intermediary study (run 30), a full document reproduces a 3,266-byte instruction source exactly, adds a wrapper, and contains explicit affirmative and negative instruction structure with 12 imperative starters. The same-line agent/directive detector returned zero. In run 28, a conditional licensing reminder in an AI-facing document was also missed by that detector. Both cases are useful false-negative controls for a *linguistic* concept, irrespective of how a reader subsequently uses the material.

The next detector should therefore annotate instruction scope, actor, condition, negation, authority and intended operation as separate fields. A meaningful follow-up asks whether a particular instruction is present, whether it is delivered in a relevant context, whether its authority is correctly represented, and what observable result follows. That refinement remains an analytical proposal, not a new formally validated classifier.

## 4. The substantive mechanisms identified so far

This section groups the clearest source-bound examples by *where* the information changes. It deliberately presents preservation and added information alongside omission. Selected examples demonstrate a mechanism; they do not supply a denominator for its prevalence.

### 4.1 The rendered website and the underlying document can tell different stories

One of the strongest observations comes from runs 18–20. Two rendered documentation pages displayed the same shared-layout notice about a planned service sunset in April 2027. Their advertised Markdown counterparts retained the selected article contents but omitted the complete notice. The direct Markdown bodies, including an unrelated negative-control document, matched their licensed pinned source exactly. The source layout included the warning; the original article bodies did not. The unrelated document had no such warning in either representation.

This matters because a reader trying to understand lifecycle status could obtain impeccable article-level Markdown and still lack a qualification that appears in the rendered experience. The two article bodies were not necessarily defective: the representation was formed at a boundary that did not include shared layout context. The source history was consistent with a warning being introduced into the layout 33 calendar days after an initial announcement; deployment timing was not independently reconstructed. A local no-tool model given the captured HTML context returned the stated month and year, whereas the Markdown context missing the warning elicited an unsupported date. These are observations of the supplied local experimental conditions.

A useful complementary result from runs 20, 41, 43 and 44: other licensed documentation pairs preserved the selected review state, licensing boundaries or deprecation qualifications in their HTML and Markdown. Shared callout components are therefore not inherently lossy. The material question is whether a generator includes *this* contextual field, under *this* publication contract.

### 4.2 An index has a different informational function from an article

Short AI-facing files frequently serve a navigation function. A short index may provide an accurate route to information without containing the information itself. This distinction is essential before calling an omission a loss.

- Runs 13–17: selected publisher indexes lacked detailed compatibility requirements, removal versions or testing qualifications contained in full documents. A scoped retrieval comparison demonstrates that following the appropriate source and retaining paragraph context can recover values absent from the initial index.
- Run 31: the short form of an educational scale preserved the one-line level descriptions and warned that meaningful assessment review was needed. A more specific qualification about mere prompt refinement appeared in the canonical data and full/human representations, but not the short summary.
- Run 94: four lifecycle qualifications (a deprecation warning, feature freeze, critical-fix exception and successor recommendation) were retained in the full text and human warning. The short index omitted them but linked the source guide. The index did not claim to be the guide.

These observations shift the question from “does the short file contain everything?” to “is the information reachable, selected and delivered when the question requires it?” The differences may be acceptable publication design. Whether the reader can use the route reliably is a separate, testable property.

### 4.3 Representation can add useful information or instructions

Run 78 encountered an authoritative page URL serving Markdown, not HTML. Its explicitly published Markdown counterpart exactly matched the pinned MDX source. The canonical response reformatted frontmatter and inserted a navigation-related documentation index block, with the remaining body exact after a leading blank normalization. Three selected scope qualifications survive both variants. A URL's role must therefore be verified from actual media type rather than inferred from its name.

Run 80 similarly found source metadata and an added site-navigation element in a Markdown representation while the underlying article body remained equal after trimming surrounding blank lines. Run 99 independently reconstructed a date-dependent historical-status banner from a licensed source decision and pinned staging rules; the original body was recoverable unchanged. That calculation identifies possible publication logic, not the date when a particular deployed page actually contained it.

Run 81 provides the reverse direction: four HTML user-activated AI handoff controls contained the same decoded request about reading a page, absent from the companion Markdown and pinned document source. No control was invoked. In this example a rendered human route contains additional AI-facing interaction that the text representation does not.

These are important findings in the ordinary-language sense of *observations*: a machine-readable artefact should not be presumed merely a simplified copy, and a human-facing page may itself contain AI-facing interfaces. A publication pipeline can introduce additional context, guidance, metadata or tools on either side.

### 4.4 Context may be preserved in the origin, but lost during delivery or selection

A short index may refer to a separately published instruction document. In run 49 three selected scope/version restrictions were present in that companion and absent in the short index. In the fixed offline route comparison of run 50, reading the index alone delivered none of the three; resolving the already captured companion link delivered all three. The original source was available in both experimental designs. The difference was the reader's retrieval path.

Run 16 examines a related phenomenon more finely. For two source-bound questions, six actual local trials compare an index-only context, a scope-aware line retrieval and paragraph expansion. The exact answers were recovered for 0/2, 1/2 and 2/2 respectively. One recovered answer nonetheless cited only a non-supporting source identifier despite receiving the supporting material.

![Recovery of answers by context selection with separate citation check](figures/05-retrieval-citations.svg)

*Figure 5. Two actual source-based questions, six local trials. Paragraph expansion was a registered follow-up after the line-boundary problem, not an independent held-out replication. See [run 16 investigation](../../fixtures/scoped-retrieval-run16.json).*

The implication is not to always retrieve more text. The next comparison should vary scope and passage boundaries while keeping the question, source revision and answer scorer fixed. The score for factual response, exact qualifier, abstention and supporting citation must remain separate. This makes it possible to detect cases where an answer happens to be correct even though the recorded evidence does not justify it.

### 4.5 Time, authority and metadata can matter even when the main text is equal

The historical paired comparison in run 8 found a 15-day difference between displayed date labels across two representations in one case; the two local context trials reproduced the dates they were given. The meanings of these date labels and deployment history remained open. Date disagreement by itself is not a conclusion about which edition is authoritative.

Run 22 compares two official legislative versions with actual HTML and XML views. The three selected normalized provision paragraphs were equal across the versions and formats. Metadata, however, distinguished enactment on 27 October 2025 from commencement on 15 December 2026. A body-only extraction could not retain that distinction. In the local controlled context trials, unsupported or wrongly labelled dates appeared even where relevant metadata was supplied. This exposes two separate problems: the extraction must preserve the correct temporal field, and the model must interpret it correctly.

The same applies to authority and attribution. An archived envelope comparison in run 63 found explicit identification of the human source in all five retained HTML heads, but in only one Markdown in the predefined source-label position. Three of the five Markdown bodies contained the exact source URL somewhere in the body, including the explicit-label case. Counting only frontmatter or a designated source label would therefore overstate the actual absence of source context. These are concrete examples of why field-level provenance is more informative than a single “integrity score”.

### 4.6 A compact map of evidence and alternative explanations

| Observed transition | Example runs | What the comparison establishes | Remaining discriminating question |
|---|---|---|---|
| Layout to article source | 18–20 | Shared notice absent in two direct text companions; unrelated control behaves differently | Do other layouts and production readers preserve the lifecycle field? |
| Short index to substantive document | 13–17, 31, 94 | Some complete qualifiers reside in the destination, not the index | Does the actual reader select the appropriate destination? |
| Generated text enrichment | 78, 80, 99 | Navigation, metadata or calculated historical context can be added | Are those additions correctly attributed and scoped? |
| Human view to AI handoff surface | 81 | Same user-activated request appears in four HTML controls, absent from direct text | What is delivered on an authorized, instrumented handoff? |
| Retrieval boundary | 16, 49–50 | Selected context changes when reader follows companion or includes paragraph | Does the mechanism persist on held-out sources and other readers? |
| Version/date interpretation | 8, 22 | Similar or equal bodies can carry differing version/date context | Does the output correctly distinguish source-defined temporal fields? |
| Citation attribution | 16–17 | An exact or semantically plausible answer may have a non-supporting citation | Can citation support be validated per assertion? |
| Presentation controls | 69–70, 72, 82, 84, 87, 92 | Many literal differences disappear after structurally justified normalization | Is residual semantic difference material to the selected activity? |

A candidate remains open when its alternatives cannot yet be distinguished. The original observation is not erased when an alternative explanation becomes plausible. The case moves forward through a specified comparison.

## 5. Controlled model evidence

### 5.1 A 40-response interim experiment isolates the delivered qualifier

Run 4 records actual responses under a preregistered fictional-fact experiment. Forty registered trials were executed across Qwen2.5 and SmolLM2, 20 per family. The controlled source contains an opening fact and a qualifier. The interim conditions produce 16 complete-context and 24 omitted-qualifier trials. All 40 responses had the exact opening fact and valid output shape. In complete context 12/16 returned the exact qualifier, while in omitted context 22/24 returned an unsupported qualifier and 2/24 justified abstention.

![Actual controlled response outcomes by qualifier condition](figures/06-controlled-context.svg)

*Figure 6. Actual local response data, not illustrative generated probabilities. The interim prefixes are not a balanced full factorial sample; no inferential or between-model superiority claim follows. Source: [run 4 factorial result](../../fixtures/factorial-first-batches-run4.json), [registered plan](../../factorial_plan.json).*

The combination of correct syntax and correct opening fact would give a misleading assessment. The qualifier has its own function and must be scored separately. The source omission is a controlled intervention in this experiment, which supports the narrow interpretation that responses differed under observed evidence conditions. The fictional scenario is not evidence of a third-party production information loss event or a general unsafe-output rate.

### 5.2 From fictional cases to actual source material

The 44 source-based registered exploratory responses connect real captured material to local context delivery. They include scope and lifecycle variants, formatted and structured records, direct-context comparisons, and variations in deterministic retrieval. The trace register reports 253 events for these experiments and 332 for the initial factorial. The two sets are separately counted; events are not models, and individual events are not source findings. Ten earlier calibration responses and seven deterministic trace-control trials are kept separate from the 84.

The strongest common question is whether a reader does what the evidence enables, rather than whether a model produces a fluent response. The run 16 passage-boundary results, the run 18 layout-qualified date contrast and the run 22 metadata distinction illustrate how a targeted difference can be tested locally without interacting with a third-party system in an adversarial way.

The planned five families include three with verified model weights but no registered response at the cutoff. The experimental target remains at 84/1,000 and two of five families actually represented. The absence of registered runs after run 32 is a research limitation worth addressing rather than filling with synthetic records. Resume a prospectively balanced design, retaining held-out source cases, fixed output scoring and counterbalanced passage positions. Actual response receipts should be preserved with immutable model references and delivered input identity.

## 6. Structural differences and false-positive controls

Early comparisons exposed the risk of treating string disparity as semantic loss. Later runs deliberately revisited already captured, rights-qualified evidence, keeping the original result intact.

### 6.1 Headings: a strong example of a corrected candidate

A strict comparison of six frozen HTML/Markdown pairs counted 64 HTML and 65 Markdown unique level-2/3 heading labels (per-pair unique sums). Initially only 10 matched. A second analysis removed solely identified fragment permalink ornaments in HTML and trailing identifiers in Markdown. The populations remained 64 and 65. Exact matches increased to 63; 53 apparent unmatched labels were therefore reclassified by that normalization. Two independent HTML parsing implementations agreed across all six pairs.

![Heading matching before and after narrowly scoped normalization](figures/07-representation-normalization.svg)

*Figure 7. The remainder is one HTML-only and two Markdown-only heading labels. A later literal check found one of those phrases in the counterpart prose. Sources: [run 69](../../RUN69_PUBLIC_SUMMARY.md), [run 70](../../RUN70_PUBLIC_SUMMARY.md), [run 72](../../RUN72_PUBLIC_SUMMARY.md).*

These are not 53 independent examples of information restored. They are 53 additional exact label matches in the same frozen comparison population. The follow-up identifies a parser/presentation mechanism and reduces one class of false positives without changing the historical measurement.

### 6.2 Links, code, tables, annotations and nested lists

| Artifact | Bounded empirical result | Methodical consequence |
|---|---|---|
| References (runs 59–62) | Four eligible same-host pairs: two equal, two different. Ten direct destinations classified as HTML-only; five occur literally in Markdown by another representation. Of the five exact-string absences, two reference-like links point to one logical Git file by different routes. | Distinguish exact URLs, rendered anchor labels, source identity and recoverable locator. |
| Source/date envelope (runs 63–64) | Five HTML heads identify the source; one Markdown has the exact source URL in the predefined label position. A deterministic route inference reproduced four of five known addresses. | A missing label is not necessarily a missing locator; inferred addresses are not observed captures. |
| Code block (runs 75–76) | Across seven frozen pairs, four contained blocks; seven of eight HTML blocks match their Markdown counterparts. The unmatched literal example retains the source URL and section heading in Markdown. | A reference may survive even when exact example content is absent. |
| Tables (run 82) | Six HTML and six Markdown tables across two retained pairs; all 177 normalized literal cell positions and dimensions match. | Structural table conversion can preserve selected data; rows and headers warrant explicit projection. |
| Annotations (run 84) | Two HTML note-role annotations preserve their exact texts and markers as Markdown code comments. | Semantic roles and text presence require separate checks. |
| Links (run 87) | Two pairs preserve all three authored inline links; five navigation/related links absent and one sitemap target added. Thirteen self-links classified separately. | Separate authored relationships, navigation, heading ornaments and machine-specific additions. |
| Lists (run 92) | Four retained pairs; 41 Markdown list items match HTML order, kind and nesting based on normalized leading words; three authored nested items keep depth. Two additional HTML items were code annotations. | Avoid treating a change of markup role as automatic content disappearance. |

All these counts are bounded to their stated populations. The same captures may contribute to several structural studies; the rows must not be added as independent cases. They illustrate the value of preserving the raw representation, which makes subsequent re-projection possible without acquiring the publisher's page again.

## 7. Scaling from targeted studies to wider coverage

### 7.1 Existing archival datasets can extend the methodological base

Several alternatives to direct broad acquisition were examined.

**Frozen ranking frame and historical index metadata (runs 3–4).** Two disjoint preselected 500-unit batches were assessed against historical metadata sources. Of 1,000 units, 157 were matched in both selected archives and 314 source metadata rows were verified. This is a coverage comparison, with no inference about the other 843 origins. A missing row may reflect crawl scheduling, indexing, transformation, source access or archival coverage.

**Published longitudinal data (run 21).** The comparison of 500 fixed rank positions across dated publisher datasets produced 498 matching October/November domain units. Only 297 pairs had explicit found/absent outcomes on both dates: 261 absent/absent, 32 found/found, three absent/found, one found/absent. The other 201 matched units lack explicit comparable outcomes and two rank positions were missing. The November/December comparison had 171 explicitly comparable pairs, 162 agreeing and nine differing. Different source dates and heuristics cannot distinguish true publication changes from measurement differences. The valuable outcome is the classification of missingness, not a merged prevalence statistic.

**A separate 500-row historical projection (run 47).** From a previously qualified publisher's 5,000-row retrospective dataset, 500 fixed selected rows give 34 reported valid, 60 malformed, 245 absent, 161 unreachable. Valid is 34/500 (6.8%) of the selected rows, or 34/339 (10.03%) among classified responders. Both denominators can be informative, but answer different questions.

**A separate 239-host index and companion panel (run 34).** The exact pinned historical metadata include 65 reported positive primary index records, 126 reported HTTP 404, 24 rejected representations and 24 unresolved. The companion-file Boolean is false in all 239 records, yet 183 are reported root 404, 29 are nonqualifying HTTP 200 and 27 are unresolved. Of the 65 primary positives, 57 have a companion root 404, five a nonqualifying response and three are unresolved. This is more precise than asserting “no companion files exist”. A robot-policy source matched 71 units, leaving 168 without a matching source record. No current origin bodies were measured in that comparison.

![Separate retrospective datasets and status categories](figures/08-external-metadata.svg)

*Figure 8. Separate dated metadata populations. Do not combine 500 and 239 or equate them to the frozen broad sample. The classifications are publisher-reported and were re-projected from source data, not independently remeasured origins. [Run 34](../../RUN34_PUBLIC_SUMMARY.md), [run 47](../../RUN47_PUBLIC_SUMMARY.md).*

### 7.2 Licensing and acquisition are part of the evidence pipeline

An intermediary registry is a potential means of accessing immutable copies with provenance. In run 30, 50 fixed distinct project-version metadata entries were reviewed: 26 declared redistribution unavailable, 24 provisionally eligible. Only two independently qualified paired documentation scopes were actually admitted for that comparison. Three reviewed scopes were excluded, and 19 declared-eligible rows remained unreviewed. A declared licence did not always agree with the upstream content scope. This is an example of a source qualification problem, not a verdict about historical access.

The analyses distinguish source advertisement, exact route availability, content type, access condition and retained bytes. Even when public datasets report a valid or invalid file, their licence, capture provenance and completeness differ. A dataset-level licence need not grant reuse rights for all original body contents. This is the present scaling constraint.

From run 35 onward, the public continuation explicitly records 166 HTTP requests across 65 runs with a request count and 142 successful receipts under its recorded definitions. It also records 39 current publisher attempts across the 55 entries with that field and 55 archived comparisons across 36 entries with that field. These totals describe the recorded operations of the continuation only. Older field names and coverage differ; summing unsupported fields or interpreting every non-success as a prohibition would create another measurement error.

The pacing amendment illustrates bounded adaptation. A previously conservative robots qualification failed a declared delay; the revised prospectively bounded rule honoured delays rather than ignoring them. A later actual robots receipt qualified at ten seconds, but the environment stopped network execution before any document response. This is a technical access outcome, not publisher absence.

### 7.3 Current broad sampling decision

The broad selection remains frozen. Priority should now be given to a rights-qualified corpus with:
1. exact capture-time and version metadata;
2. recorded status classes including not fetched, timeout, denied, nonqualifying types and absent;
3. stable paired representation identity and human-facing source references;
4. lawful scope for the exact information reused;
5. documented sample inclusion and nonresponse weights.

A metadata-only source can enter the metadata lane without substituting for actual bodies. A source with reliable bodies but a purposive panel can support targeted content and longitudinal analysis without entering the broad prevalence denominator. This protects both the value of the available data and the integrity of the original broader research ambition.

## 8. Longitudinal evidence

Repeat measurements establish whether predetermined paths and selected fields remain equal across observed dates. There are 19 baseline panel definitions (one primary and 18 additional), and 19 recorded complete panel repetitions across runs 1–100. These are not 19 independent 30-day series. Some panels have multiple complete repeats while others are still waiting for their first full remeasurement.

After administrative closure of run 34, 24 repeat-panel attempts are explicitly logged; 18 completed and six did not. Some failures were transport timeouts; another case had a successful receipt but failed body retention or the method needed a rendered rather than static projection. Run 83 had five exact bodies matching its prior evidence, but the human-facing request failed; that panel is incomplete despite the observed partial stability. The distinction prevents incomplete acquisitions from being silently converted into “no change”.

![Repeat-panel completion and documented operation success](figures/09-repeat-coverage.svg)

*Figure 9. Repeat panels and individual HTTP calls have different denominators. The early run 29 complete result brings the all-period total to 19. Source: [public run log](../../PUBLIC_RUN_LOG.jsonl), frozen through run 100.*

The completed longitudinal comparisons provide useful negative evidence about selected claims: for example, runs 95, 97 and 98 repeat qualification markers and preserve applicable prior response hashes. This is evidence of stability *at the measured paths and times*. It cannot substitute for continuous observation or prove that another part of a publisher's corpus is unchanged. The protocol is a prospective minimum 30-day sequence, which had not elapsed at the cutoff.

## 9. Scientific interpretation and limitations

### What is already substantive

The cumulative programme supports a set of bounded mechanisms rather than a general attack claim. It captures real source representations, independently checks exact source identity when available, and compares selected context and structural fields. It contains positive controls, negative controls and failed attempts. It has demonstrated that a representation's intended purpose, format, page layout, age and source provenance can all determine which information is present. It has also observed actual local output differences when selected delivered context is varied.

This contribution is useful precisely when the original question remains open. A low lexical score does not imply absence of an instruction; a high score does not establish improper action. A missing source qualification warrants a specific investigation; it is not automatically equivalent to a harmful omission. An unchanged body does not imply unchanged external behaviour. The research record retains these alternatives rather than accepting or dismissing them prematurely.

### What the current sample cannot answer

- **Prevalence:** broad measurement is zero; targeted observations are purposive and clustered by publisher/documentation type. External metadata have different dates and definitions.
- **Intent and modification:** the present research did not establish whether an outsider could influence the contents, identify a responsible party, or test unauthorized modifications of publisher systems.
- **Production effect:** local response and deterministic retrieval trials do not measure production AI behaviour, privileged actions, user harm or incident likelihood.
- **Independence:** many projections and repeats reuse the same underlying source captures. Neither a count of 96 registered observations nor the 332 factorial trace events is a sample of 96 or 332 independent websites.
- **Temporal causality:** repository revisions, cache attributes, response dates and stored bodies are distinct; a Git commit timestamp is not a deployment timestamp.
- **General model performance:** the current factorial batch is incomplete, small and two-family. Source-based tests were exploratory and partly refined after observed issues. No generalized rate or model leaderboard is justified.

The [literature review](../../LITERATURE_REVIEW.md) places the results in a field that already distinguishes source availability, retrieval and citations. Relevant foundations include the [LLMS.txt proposal](https://llmstxt.org/), [W3C PROV](https://www.w3.org/TR/prov-dm/), [RFC 9309](https://www.rfc-editor.org/rfc/rfc9309.html), [Evaluating Verifiability in Generative Search Engines](https://aclanthology.org/2023.findings-emnlp.467/) and [Lost in the Middle](https://aclanthology.org/2024.tacl-1.9/). These are methodological context already reviewed by the project, not evidence for the 100-run counts. The distinctive research direction is to connect exact source representations and version provenance to recorded delivery, output and observable effect while explicitly tracking unknown stages. The evidence does not establish a world-first claim.

## 10. Research agenda after the first 100 runs

The next stage is not simply another 100 repetitions of the same acquisition method. It should strengthen the weakest links in the research programme while exploiting the useful evidence already collected.

| Priority | Proposed development | Criterion for success |
|---|---|---|
| 1. Broader lawful content coverage | Qualify existing reusable research corpora first; establish exact publisher content rights and capture identities. Preserve the frozen broad frame separately. | A preregistered batch with explicit inclusion, nonresponse, rights and evidence coverage; no deduced current origin status from metadata alone. |
| 2. Richer neutral analysis | Replace single lexical conjunctions with scope, modality, speaker/actor, requested action and provenance annotations. Test ordinary usage, licensing, navigation and negative controls. | Independent adjudication on a fixed, rights-qualified set with reported missed instructions and false positives, not a risk ranking. |
| 3. Separate representation and retrieval | Extend field-level comparison to global layout, version metadata, declared authority, links and structured content; compare reader selection with a fixed budget. | Exact source identity, actual delivered excerpts, and claim-level support retained separately. |
| 4. Resume the registered model programme | Advance the frozen factorial cursors, include the remaining families when access and budget allow, and reserve source cases for independent held-out comparison. | Actual responses and complete receipts, not calibration or deterministic tests substituted for registered trials. |
| 5. Longitudinal completion | Continue due panel intervals; preserve incomplete and unchanged outcomes separately and make scope changes explicit. | Full time windows, source revisions/date labels, captured hashes, queries completed versus attempted, and unobservable stages. |
| 6. Independent promotion | Select the most discriminating questions for reproducible, benign authorized tests; retain controls and an independently reviewable evidence chain. | Formal promotion only after the defined evidence and alternative-explanation criteria are satisfied. |

Some of these improvements can be carried out in parallel because the gates have been separated. Acquisition analysis need not wait for all model families. The broad sample should not begin by counting domains simply because their URLs are known. Likewise the source evidence is already useful even when an effect experiment remains to be done.

The central question remains: **Which information is available at the origin, which representation carries it, what is delivered, and what observable effect does that delivery have?** The first 100 runs have turned that question into a series of concrete measurements and alternatives. The next research phase should make those measurements wider, more discriminating, more independent and easier to reproduce.

---

## Appendix A. Read the underlying research

- [Research plan and scope](../../RESEARCH_PLAN.md), [sampling protocol](../../SAMPLING_PROTOCOL.md), [experiment protocol](../../EXPERIMENT_PROTOCOL.md), [pipeline](../../PIPELINE.md), [repair register](../../REPAIR_REGISTER.md).
- [Frozen cutoff state](https://github.com/E-AI-MODEL/NGBSE20.3/blob/13116a92947bf4338a8fb15acf9de194746b3052/research/ai-facing-information-integrity/state.json), [public continuation at cutoff](https://github.com/E-AI-MODEL/NGBSE20.3/blob/13116a92947bf4338a8fb15acf9de194746b3052/research/ai-facing-information-integrity/PUBLIC_RUN_LOG.jsonl), [run 100 public summary](../../RUN100_PUBLIC_SUMMARY.md), [public recording protocol](../../PUBLIC_RECORDING_PROTOCOL.md).
- [Run-by-run guide](RUN_GUIDE.md): concise substantive outcomes linking the entire sequence.
- [Run-index CSV](run-index.csv): one aggregate row per run including setup, with blanks for operation fields outside their reporting coverage.
- [Metrics JSON](metrics.json): cohort definitions, source-file checksums, figure inputs and reconciled aggregates.
- [Vector figure generator](generate_figures.py): deterministic, network-free Python 3; no private data required.
- [Validation](VALIDATION.md): reproducibility checks, source reconciliation and known limits.

**Reading status:** This is the interim research report at the first 100 runs, not a final security audit or a general-web prevalence study.
