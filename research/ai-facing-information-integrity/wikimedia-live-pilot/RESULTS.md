# Live Wikimedia Enterprise source-pair pilot: 1 January 2027

**Result: 3/3 exact-revision pairs, 6/6 HTTP 200 responses.** [Authenticated workflow run 53136755197](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/53136755197), commit `c89ced3d3bef52fd6645de2ba8b821bfa59102ab`. The nine offline falsification tests also passed in the runner. The three pairs were obtained between 12:12:51 and 12:12:53 UTC.

| Article | Page / revision | Distinct visible HTML citation strings | Exact normalized strings found in structured contents | Structured references array |
|---|---|---:|---:|---:|
| [1113 in Italy](https://en.wikipedia.org/w/index.php?oldid=1249907381) | 50319244 / 1249907381 | 4 | 1 | absent or null |
| [Bimetallic strip](https://en.wikipedia.org/w/index.php?oldid=1380993994) | 589225 / 1380993994 | 3 | 3 | 5 |
| [Rosa canina](https://en.wikipedia.org/w/index.php?oldid=1385977264) | 856777 / 1385977264 | 39 (43 cite elements) | 38 | 44 |

## Real same-revision evidence

The earlier [historical snapshot](../wikimedia-historical-bibliography/README.md) suggested that 3/4 bibliography entries in 1113 in Italy were missing in Structured Contents. The new authenticated production Article Lookup and beta Structured Contents responses independently reproduce that observation on the exact same **enwiki / page 50319244 / revision 1249907381**, with the same modification date. The ordinary reader revision previously showed all four entries.

| Bibliographic identity | Article HTML | Structured contents: same leaf and global name/year |
|---|---|---|
| Bloch 1986 | present | absent |
| Falkenhausen 1989 | present | present |
| Horst 1980 | present | absent |
| Hüls 1977 | present | absent |

All three predeclared body anchors were present in both formats. This is a demonstrated difference between two actual publisher-supplied representations, not an inference from a null references array. The source citations are absent across the decoded structured content fields, not just differently stored in a list. A loss of the ability to independently verify an article's sourcing can occur without removing its main factual text.

For the other two articles exact string matching is a lower bound, not a proven fact-loss or bibliographic-loss count. The one unmatched Rosa canina citation could have been reformatted, split, or otherwise preserved. Counts of reference-array entries are not directly interchangeable with rendered cite elements. The three titles are not representative of the publisher corpus; causality, frequency, real AI answer effects, or intent are not established. The exact current API source pair is now achieved; the research needs broader stratified independent tests and answer-impact checks, not a mass claim.

The [machine-readable aggregate](measured-result.json) records response bytes and SHA-256 from the workflow. Raw payloads and private metadata were not logged, archived or republished; hashes identify the observations but cannot provide byte-for-byte replay without re-acquisition. Each article's attribution is via its exact revision permalink; both returned CC BY-SA 4.0. No numbered research run or historical registered finding count has been changed. The new workflow is bound to the research branch; main remains untouched.
