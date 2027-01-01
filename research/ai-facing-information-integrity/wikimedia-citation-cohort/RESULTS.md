# Citation paths at scale: exact-revision English/French cohort

**Run completed 1 January 2027.** [GitHub Actions 53153117575](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/53153117575), exact code `7344a6946dcdcc2578a348ff3151b2dce2966ba0`. All six shards and the separate sentinel succeeded. The 2,348 frozen project/title rows were reconstructed and independently reconciled against each shard's log summaries, exact identity/HTTP receipts, per-path conservation, and panel membership. Full minimized row receipts in [observations/](observations/), summary in [summary.json](summary.json). No raw article bodies were redistributed.

![Citation path retention and within-article comparison](citation-path-results.svg)

## Main result

Among paths for which the paragraph is uniquely, exactly aligned, the same citation marker is found, and a single reference object resolves:

| Cohort / path type | Source DOI paths | Unique reference reached | DOI at that reference | DOI elsewhere only | DOI not located anywhere |
|---|---:|---:|---:|---:|---:|
| Prior SQuAD / direct | 7,546 | 4,019 | 4,019 | 0 | 0 |
| New English / direct | 2,679 | 1,394 | 1,394 | 0 | 0 |
| New French / direct | 852 | 401 | 401 | 0 | 0 |
| **Direct total** | **11,077** | **5,814** | **5,814** | **0** | **0** |
| Prior SQuAD / indirect | 1,549 | 298 | 43 | 22 | 233 |
| New English / indirect | 1,167 | 101 | 0 | 6 | 95 |
| New French / indirect | not measured | — | — | — | — |
| **Indirect total** | **2,716** | **399** | **43** | **28** | **328** |
| Both routes | 2 | 2 | 2 | 0 | 0 |

All 5,814 direct paths retained the exact DOI at the selected reference, versus **43/399 (10.8%)** detected indirect paths. An exact work identifier may be available elsewhere, as on 28 indirect paths; on 328 it was not located anywhere in the requested fields by the exact DOI detector. These are path instances, not distinct works. The absence of that DOI does not prove the work cannot be identified via alternative metadata or another endpoint.

**Within-article comparison:** 34 English articles contain both a direct and an indirect path passing the full alignment gate (21 prior, 13 new). In those same articles, **576/576 direct paths and 0/166 indirect paths** retained the DOI at its reference; all 34 articles exhibit at least one such indirect gap. This avoids comparing different article groups alone. Sixteen new English and 26 prior articles contribute fully aligned indirect paths; all 42 have at least one path gap (32 have a DOI not located anywhere; overlap with the 15 articles with elsewhere-only identifiers). The per-article data and exact denominator are in `summary.json` under `bothWithin` and `articleStats`. No independence assumption across citation paths or population prevalence is claimed.

## Coverage and excluded cases

2,336/2,348 pairs had identical current page identity, revision and modification date, CC BY-SA 4.0, and valid content; 12 title requests returned 404 and no second request. All 441 prior titles paired; 436 retained their earlier revision, five had changed versions and are analyzed only as contemporaneous current pairs. New English 928/938, French 967/969; 1,895 new pairs.

| Source path type | Source-known paths | Unique exact paragraph | Same marker & reference | Excluded alignment cases |
|---|---:|---:|---:|---:|
| Direct | 11,077 | 10,157 | 5,814 | 3 ambiguous paragraphs; 917 nonexact; 4,343 marker IDs not located |
| Indirect | 2,716 | 2,482 | 399 | 234 nonexact paragraphs; 2,083 marker IDs not located |
| Both routes | 2 | 2 | 2 | 0 |

A marker-ID mismatch may reflect renumbering or representation, not necessarily a missing marker. Direct DOI presence globally was 11,062/11,077 and indirect 2,181/2,716; these global metrics do not assert association. The conditional main comparison uses the stricter reference gate and must not be extrapolated to excluded paths.

**French coverage limitation, verified separately offline:** the frozen indirect detector only admits note→fragment links beginning `CITEREF`. French [Sfn documentation](https://fr.wikipedia.org/wiki/Mod%C3%A8le:Sfn#Ancre_s%C3%A9par%C3%A9e_de_l'ouvrage_et_automatisme) describes explicit manually positioned bibliography anchors (e.g. `PUL`); [Harvsp](https://fr.wikipedia.org/wiki/Mod%C3%A8le:Harvsp) permits deliberately unlinked references (`id=aucune`). On the frozen synthetic DOI fixture, the original anchor yielded one indirect and one direct path; changing both the fragment and target ID to `PUL` yielded zero indirect and one direct, and intentionally removing the link likewise yielded zero indirect and one direct. This establishes a detector coverage gap, not an observed omission by French Structured Contents. Zero French indirect edges are **not a zero-loss result**. Do not compare language-specific loss rates on these denominators. A next version should recognize explicitly bounded unique same-document manual anchors; ambiguous or deliberately unlinked notes are not eligible.

Across these cohorts, 779 articles included any eligible HTML DOI path (240 new English, 370 prior, 169 French); 653 articles contributed fully aligned direct paths (181 new English, 334 prior, 138 French); 42 contributed fully aligned indirect paths. These counts make the clustering visible.

## Timing and provenance

- Main 2,348 titles, six shards, 4,684 requests (4,672 HTTP 200; 12 HTTP 404). No rate/auth stop. Separate 4-request sentinel, total 4,688 within authorized free quota.
- 988.922 seconds summed shard processing; 1,034.122 seconds observed interval from first response to last response including inter-shard delays. 136.2 attempted titles/min, 135.5 valid pairs/min over that interval. First response 14:39:35.072 UTC, last 14:56:49.194 UTC; not a wall-clock estimate for live website crawls.
- Sentinel reproduced three earlier exact paths/negative control: Education note 68 / `cite_note-71` target absent from returned fields, 70/110 indirect DOI paths not located; Bacteria two positive paths intact and unrelated DOI rejected. Sentinel observations separate, not double counted in main cohort. Thirteen offline graph controls passed.
- Frozen selection includes a prior audited SQuAD title set and independently selected popular English/French pages on 2026-12-01, not representative random samples of the web. Enterprise Structured Contents is [beta with documented one-sided reference links](https://enterprise.wikimedia.com/docs/data-dictionary/#structured-contents-infoboxes-sections-and-lists). Model behavior from the earlier controlled trial is separate; no claim that a deployed model used these pages.

## Conclusion and next experiment

The contrast persists beyond a selected Education case and, importantly, within the same English articles. It supports a concrete format/path association under the measured representation. It does not show intent or universal AI behavior. Target the missing bibliography hop with a source-bound repair and test paired reference retrieval before/after, including French manual-anchor and source-side name errors. Extend to non-Wikipedia source families only after measurement coverage is independently demonstrated. No old broad scan or historical run ledger changed.