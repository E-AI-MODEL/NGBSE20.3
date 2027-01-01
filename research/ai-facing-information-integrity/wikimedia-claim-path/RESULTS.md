# Citation trace: first same-revision proof

**Acquired 2027-01-01 14:22 UTC.** Four official API responses, 4/4 HTTP 200; two exact same-revision and license-confirmed article pairs, four predeclared HTML controls passed. Twelve offline falsification tests passed. [GitHub execution](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/53151123234), exact code 051986695ff3d8e0c587fd2c9587f3e2704b088c. `observations.jsonl` contains the bounded response-hash receipts and measured paths. No raw publisher payloads are redistributed.

| Case | Exact normalized paragraph | Marker and unique note preserved | Specific work reachable in HTML | Specific work reachable in Structured Contents |
|---|---:|---:|---:|---:|
| Education note 68 | yes | yes | yes | not demonstrated |
| Bacteria note 83 | yes | yes | yes | yes |
| Bacteria note 82 | yes | yes | yes | yes |
| Unrelated work for Bacteria note 83 | yes | yes | no | no (correct control) |

## Concrete Education case

The [pinned article revision 1393560108](https://en.wikipedia.org/w/index.php?oldid=1393560108#Others) links its subject-based education paragraph to rendered note 68. Internally the HTML marker resolves to `cite_note-71` (numbering and identifiers are distinct). That note contains three explicit bibliography links, including `CITEREFBerry2016`. The latter reaches the work DOI **10.1002/sce.21213**. The official journal identifies **Berry Billingsley**; the cited bibliography has surname and given name swapped. This is a pre-existing source-side error, not a downstream observation.

The matched Enterprise Structured Contents article preserves the normalized paragraph exactly (same SHA-256), the same rendered marker and the same reference identifier. A unique top-level reference object is present among 208 references. But the structured object does not expose any of the three bibliography fragment pointers through the tested relative-link representation; neither the target DOI, alternate PMID/PMCID, full title, nor the same-object title/author/year combination was located in the requested content fields. The specific work is not traceable by the source-bound method. This is **one reproducible source-to-representation path gap**, not an assertion that the entire paragraph is unsupported or the work is universally absent. Other representations, alternate bibliographic formulations, lookup of the raw article, or external retrieval may restore the path. The endpoint is documented as beta, with one-sided reference links explicitly possible.

The two Bacteria direct references survived in the expected paragraph and reference object. The unrelated DOI is present elsewhere in the same article but cannot satisfy the selected claim path. This falsifies the idea that global DOI presence alone is sufficient.

![Measured path contrast](claim-path.svg)

## What this establishes and what comes next

A reader or retrieval system restricted to the returned evidence cannot establish the same source identity from the measured Structured path as from the HTML path. A strict source-grounded answerability policy should abstain without that path. This is a controlled evidence-availability result, **not an observed deployed AI answer**. The next controlled model trial uses graph-derived projections of these actual observations, with the same question and known answer, separate from a real-world deployed model. Preserve the three co-cited works and the unrelated-work control. After that, a preregistered independent cohort should quantify multi-hop versus direct reference survival, separating source-side errors and cross-paragraph links. The 534 earlier candidates do not equal 534 verified missing works.

Sources: [Data dictionary](https://enterprise.wikimedia.com/docs/data-dictionary/#structured-contents-infoboxes-sections-and-lists), [pinned Education](https://en.wikipedia.org/w/index.php?oldid=1393560108), [pinned Bacteria](https://en.wikipedia.org/w/index.php?oldid=1385548356), [publisher DOI](https://doi.org/10.1002/sce.21213), [prior matched audit](../wikimedia-expanded-audit/RESULTS.md). No population estimate, no evidence of intentional manipulation, no historical run ledger change.