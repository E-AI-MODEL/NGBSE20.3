# DOI identifier vs bibliographic work preservation

Follow-up to [batch 001](../wikimedia-batch-001/RESULTS.md), strictly bounded to ten titles (20 read-only On-demand requests at most). Fixed before acquiring the new pairs: five large DOI discrepancies (Education, Political philosophy, Economic inequality, Communication, Memory); three large matched-DOI controls (Bacteria, Immune system, Biodiversity); and the two cases with unmatched answer spans and missing normalized tokens (Elizabeth II, Estonia). The known project/page/revision per title is included in code. The comparison only admits exact matching current native Article and Structured Contents revisions, modification dates, license and nonempty bodies. A changed revision is reported separately and is not a replay of batch 001.

## Method

The first measure searched DOI identifiers against the recursively decoded content. This audit independently parses visible citation elements and their COinS bibliographic metadata (title, author, publication date), rejects disagreement with the prior extraction's DOI population, and improves the DOI-location check (case, percent-encoding, trailing delimiters and prefix collisions). No citation is treated as absent just because the DOI is absent. For each DOI that is not located, look for:

1. Same bibliographic unit containing a sufficiently specific exact title, author and year.
2. Substantial exact normalized citation text within one unit.
3. Alternate explicit publication identifiers (PMID, PMC, arXiv, ISBN).
4. Title alone, or all sufficiently specific known keys not located.
5. Insufficient bibliographic metadata.

The classes are exclusive, ordered by evidence strength. A title alone is not treated as a confirmed identity. The last two classes require manual inspection and cannot prove deletion; the exact text comparison may miss alternate spellings or formatting. No DOI links are followed. For the two anchor cases, the prior exact annotation controls are replayed from the same checksum-bound public SQuAD panel; anchor contents are not printed.

Only DOI metadata and source fingerprints, counts, public revision and bibliographic-key hashes are emitted. No raw publisher payload, account secret, editor identities, or article text appears in reports. All original content attributed to Wikipedia contributors at pinned revisions and [SQuAD2.0](https://rajpurkar.github.io/SQuAD-explorer/) under CC BY-SA 4.0. No production model effect or population prevalence claim; no numbered historical research ledger changes.

Ten offline tests cover exact DOI, URL encoding, prefix collisions, source-supporting matched title/author/year, alternate identifiers, title-only, missing keys, co-location and revision mismatch. The free-tier workflow only runs in the isolated research branch and stops on auth/rate limits. No paid routes.
