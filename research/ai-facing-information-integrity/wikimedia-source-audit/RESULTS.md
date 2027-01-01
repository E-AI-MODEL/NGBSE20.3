# DOI source audit: actual same-revision confirmation

**1 January 2027 · ten articles · 20/20 HTTP 200 requests · 24.382 seconds.** [Exact workflow run 53138813891](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/53138813891), ten offline controls passed. All ten current Article and Structured Contents pairs match the exact prior batch page and revision; all ten prior DOI counts reproduce unchanged, even though raw-response byte hashes differed between acquisitions. Raw hash changes alone are not semantic change.

## Results

The five high-gap articles were deliberately selected from batch 001, not randomly. Out of 370 visible HTML DOI identifiers, 208 were located in Structured Contents; 162 were still not located after more precise matching.

| Article | HTML DOI identifiers | DOI located | Same work supported by title, author, year | Title only | Bibliographic keys not located | Insufficient metadata |
|---|---:|---:|---:|---:|---:|---:|
| [Education](https://en.wikipedia.org/w/index.php?oldid=1393560108) | 85 | 23 | 1 | 0 | 56 | 5 |
| [Political philosophy](https://en.wikipedia.org/w/index.php?oldid=1393569015) | 34 | 0 | 0 | 0 | 21 | 13 |
| [Economic inequality](https://en.wikipedia.org/w/index.php?oldid=1393817648) | 92 | 63 | 0 | 1 | 28 | 0 |
| [Communication](https://en.wikipedia.org/w/index.php?oldid=1392646064) | 26 | 3 | 0 | 0 | 17 | 6 |
| [Memory](https://en.wikipedia.org/w/index.php?oldid=1391614866) | 133 | 119 | 1 | 0 | 12 | 1 |
| **Total** | **370** | **208** | **2** | **1** | **134** | **25** |

Other source-supporting classes (substantial exact citation or explicit alternate identifier) were zero in this selected group. All 495 DOI identifiers in the three matched control articles (218 Bacteria, 139 Immune system, 138 Biodiversity) and all 11 in the two answer-anchor control articles were retained. All eight prior anchor results for the two affected articles reproduce: 12 available HTML answer spans, 10 contiguous in Structured Contents; the two unmatched spans still lack at least one normalized token. This does not yet establish a wrong model answer.

## Independent reader check for Education

I opened the exact reader revision independently of the Enterprise capture. The [Education bibliography](https://en.wikipedia.org/w/index.php?oldid=1393560108) visibly included, among others, these entries:

- DOI [10.1002/sce.21213](https://doi.org/10.1002/sce.21213) (2016; science and religious education): measured as bibliographic keys not located.
- DOI [10.1007/s10887-007-9015-1](https://doi.org/10.1007/s10887-007-9015-1) (2007; education and democracy): measured as bibliographic keys not located.
- DOI [10.4135/9781446219454](https://doi.org/10.4135/9781446219454) (1999; pedagogy): DOI not located but same-work title, author and year supported in a structured unit.

These independent source observations establish that the identifiers exist in the human-facing bibliography and give a positive and negative comparison. **Do not call every missing DOI a missing work.** The third case demonstrates why that inference is unsafe. The 134 cases had sufficiently specific original bibliographic title/author/year metadata but no detected title, alternate identifier or exact citation under the declared comparison. Alternate spellings, partial title, formatting, association changes or parser limits remain plausible explanations. Source-level confirmation needs review of those candidates and their claim-to-citation association. No externally deployed AI, downstream answer, or population prevalence was tested.

[Measured receipt and DOI-level classifications](measured-result.json), [method and controls](README.md). Independently reduced totals match the workflow's result. DOI identifiers are public bibliographic facts; no original article payload, editor identities, raw title/authorship strings or secret credentials are redistributed. Article sources credited to Wikipedia contributors at pinned revisions (CC BY-SA 4.0); benchmark [SQuAD2.0](https://rajpurkar.github.io/SQuAD-explorer/) under CC BY-SA 4.0. No numbered historical research ledger or core/main branch was changed.
