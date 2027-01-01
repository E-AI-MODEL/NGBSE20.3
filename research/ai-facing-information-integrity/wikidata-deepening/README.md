# Full-statement versus direct-value preservation in Wikidata RDF

**Bounded historical representation comparison, 1 January 2027.** Separate from the prior Wikimedia article-representation feasibility and lexical selection calibration. This checks an intentional, documented representation distinction; it is not a new general vulnerability or a test of any AI system.

## Source and authorization

[Wikidata's dump format documentation](https://www.wikidata.org/wiki/Wikidata:Database_download) distinguishes full statement representations from truthy direct values of best-ranked statements, which omit qualifiers and references. The [RDF mapping](https://www.mediawiki.org/wiki/Wikibase/Indexing/RDF_Dump_Format) documents statement ranks, qualifier/reference nodes, and structured value metadata. [Official data access documentation](https://www.wikidata.org/wiki/Help:Data_access) describes revision-bound entity exports and the intentionally simpler `flavor=simple` representation.

One direct policy request to the live Wikidata origin timed out before body acquisition (HTTP 000, zero bytes). No entity endpoint was called. A separate official [historical RDF export fixture](https://github.com/wikimedia/wikidata-query-rdf/blob/f938b12033d1d6d7e7e181d9051e87435c9e4ed4/rdf-spark-tools/src/test/resources/org/wikidata/query/rdf/spark/transform/structureddata/dumps/Q24628793.ttl) in the Wikimedia query engine repository contains both the full statement graph and actual entity direct-value triples in the same file. It declares CC0 1.0, entity revision `2263598078`, source revision date 22 October 2024, and has exact Git blob identity `25b74bd2ddf483dc2773947276869835e9a8997c` (21,392 bytes; SHA-256 `20da07a6dbcf7c04dca45568530f0e0f22efe7d73935ea8bdc71fe26dd37039e`). The focus item is a scholarly publication. No author/editor identities, statement values or original source file are redistributed here.

## Measurement

An actual RDF/Turtle parser (installed `libserd-0`) parsed the complete 427-triple graph inertly. The selected entity's canonical statement nodes, rank, main values, qualifier/reference links, and structured-value links were compared to its actual direct-property triples in that **same fixed export**. An independent restricted pattern crosscheck reproduced the statement, qualifier-edge and reference-edge counts. Exact aggregate replay was byte-identical.

| Selected structure | Full statement graph | Entity direct-value component |
|---|---:|---:|
| Distinct best-ranked main property/value pairs | 35 | 35 |
| Exact main pairs preserved | 35/35 | 35/35 |
| Statement links | 35 | not represented |
| Statements with simple qualifier edges | 1 | not represented |
| Simple qualifier edges | 2 | 0 |
| Statements with reference links | 26 | not represented |
| Reference link edges | 26 | 0 |
| Distinct linked reference nodes | 13 | not represented |
| Simple reference-value edges | 27 | 0 |
| Linked structured value nodes | 1 | not represented |
| Structured value metadata edges | 4 | 0 |

All 35 full statements are normal/best rank in this item; no non-best statement value was present to test rank suppression. Direct main pairs exactly equal the best-ranked full values. This means the measured direct view preserves the simple main values but does not carry the full contextual structures. The zeroes describe the direct-property component, not the whole RDF file, which contains those structures. An independently retrieved live simple-export file was not obtained; we do not claim the direct-only comparison is a separate observed service response.

This is a deliberately simplified representation contract, widely documented by Wikidata. It becomes a useful control when investigating a downstream consumer that treats simplified values as if they were complete qualified statements. Nothing here establishes a particular consumer's behavior, intent, harm, or prevalence across other items. An empirical next step would compare exactly version-bound independent full/simple exports once access is available, stratify by qualifier/reference/rank patterns, and keep known intentional omissions separate from unanticipated loss.

## Replay

Acquire the exact official CC0 artifact separately (the source is not redistributed). In an environment with Python 3 and installed `libserd-0.so.0`:

```sh
python serd_reader.py  # synthetic parser smoke test only
python compare.py --file /path/to/Q24628793.ttl
```

The comparator verifies the exact source Git blob, embedded revision and CC0 license, compares actual main pairs, and emits only aggregate data. The live policy timeout in `aggregate.json` is the recorded historical access outcome, not a network request made by replay. No source was contacted during replay, no model was invoked, and no new registered observations or counter changes were made.

Run 171, its closed lease, public state/log/receipt and historical LIM alignment badge are unchanged. Earlier hourly acquisition remains paused.
