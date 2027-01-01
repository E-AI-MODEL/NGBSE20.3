# Historical same-revision Enterprise bibliography comparison

**1 January 2027 · one article · public historical snapshot, not an authenticated current API capture**

The [official Structured Wikipedia dataset](https://huggingface.co/datasets/wikimedia/structured-wikipedia) contains a complete viewer row (English namespace 0, train, offset 1) for **1113 in Italy**. A separate [reader-facing revision](https://en.wikipedia.org/w/index.php?oldid=1249907381#Sources) was read, and the [MediaWiki revision-plus-HTML response](https://en.wikipedia.org/w/rest.php/v1/revision/1249907381/with_html) independently inspected for the page and revision identity. All three identifiers match: enwiki, page 50319244, revision 1249907381, modified 7 October 2024 at 13:20:34 UTC.

| Evidence element | Reader revision | Enterprise dataset row |
|---|---:|---:|
| Tested event/death entries | 3 | 3 |
| Bibliographic entries under Sources | 4 | 1 |
| Bloch (1986) | present | absent |
| Falkenhausen (1989) | present | present |
| Horst (1980) | present | absent |
| Hüls (1977) | present | absent |

**A measured representation difference:** three of four bibliography entries are not in the structured row's content fields. The top-level references field is null, but that is not evidence that there are zero sources: one bibliography entry survives inside the Sources section. This is a distinction between document content and the dedicated inline/reference collection. The other three names and their associated bibliographic entries are absent across the decoded abstract, description, sections, infoboxes, references and tables. The viewer response marked the query non-partial and returned no truncated cells. The reader/REST displays indicate the missing entries are book citations, whereas the surviving one is an encyclopedia citation; the specific parser rule and cause have not been tested.

This is evidence of a source-verification gap in **one historical official representation**, not of an incorrect historical fact, an AI answer, an attack, systematic suppression, or population prevalence. The same article revision can later be rendered with changed template dependencies; the render snapshot is not the original Enterprise input. The reader version and REST metadata were manually checked through a public web reader; no byte-exact independent HTML capture is claimed. This is a reason to compare the original Enterprise Article and Structured Contents outputs in a fresh authenticated trial. The LIM gate for that trial remains unmet.

## Reproduction and source provenance

- [Dataset viewer row](https://datasets-server.huggingface.co/rows?dataset=wikimedia%2Fstructured-wikipedia&config=enwiki_namespace_0&split=train&offset=1&length=1), retrieved HTTP 200 on 1 January 2027, 8,608 bytes, SHA-256 `fec7099cce390d280713997a18b63702c8e4aadd24e409f5805e957b98ded1e0`. The mutable viewer endpoint was not itself revision-pinned: [repository metadata](https://huggingface.co/api/datasets/wikimedia/structured-wikipedia) retrieved concurrently declared dataset commit `693ec78d0facb1bda16ed3356728f184cf2c4c83`. This is not cryptographic proof of the cache-to-commit binding.
- The [publisher dataset card at that commit](https://huggingface.co/datasets/wikimedia/structured-wikipedia/tree/693ec78d0facb1bda16ed3356728f184cf2c4c83) declares CC BY-SA 4.0. Wikipedia article content is credited to its contributors via the exact revision permalink, same license; only aggregate counts, public bibliographic identifiers and identity metadata are published here, not the original article or editor metadata.
- Local comparison: `python compare.py hf_row.json`; run twice with identical output. The code checks row completeness, page/project/revision identity, recursive decoded fields and the expected bibliography keys against the separately reviewed reader evidence. It does not retrieve the HTML or regenerate a historical render. The [aggregate](aggregate.json) is the recorded output.
- Source: [Wikimedia Enterprise Structured Contents](https://enterprise.wikimedia.com/api/structured-contents/). The public dataset is historical; a fresh pair from the documented API remains separate. No numbered run, old observation counts, registered findings or historical LIM state were changed.
