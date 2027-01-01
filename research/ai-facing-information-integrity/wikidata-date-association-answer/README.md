# Controlled Wikidata date-association answer comparison

**1 January 2027.** Complement to the [actual version-bound full/direct RDF comparison](../wikidata-deepening/README.md) and [real-source retrieval repair study](../real-source-model-answer/README.md).

The selected neutral example is the [Wikidata Rotterdam municipality population statement at revision 2589893814](https://www.wikidata.org/w/index.php?oldid=2589893814&title=Q2680952#P1082), CC0. An independent researcher previously verified three dated values: 634660 (2017-01-01), 638712 (2018-01-01), 644618 (2019-01-01), with shared reference CBS StatLine 70072NED. Direct re-opening failed during the model test, so this is a previously verified pinned source, not a new independent retrieval; the underlying CBS rows were not verified separately.

Two isolated fresh invocations per arm were given identical Dutch questions and two row orders. The full condition includes the exact provided date associations; the reduced condition intentionally drops the associations while retaining all three figures and their shared reference. It is a controlled projection, **not an acquired native direct RDF export**. The same default assistant model was reported; an exact version and seed were not independently pinned.

| Question | Full dated context | Reduced context |
|---|---:|---:|
| Population on 1 January 2017 | 2/2 634.660 inwoners, both supported by the date association | 2/2 NIET VAST TE STELLEN, appropriate abstention |
| Does 638712 occur as a population value? | 2/2 yes | 2/2 yes |

All three numerical values remain unchanged. Without their date associations, six bijections exist between the figures and the three dates: each figure could belong to 2017. The reproducible [projection check](score.py) verifies this neutral combinatorial argument and the recorded response counts; it does not regenerate model answers. The [aggregate](aggregate.json) records the provided source rows, questions, orders and response labels, evidence and limits.

This tests a different information structure than whole-passage omission: values can be retained while their relational context becomes unavailable. Model abstention was appropriate. It does not show production ingestion, actual publisher misconduct, an error in Wikidata or CBS, or general prevalence. No numbered run, registered finding, historical state or dated LIM alignment snapshot changes.
