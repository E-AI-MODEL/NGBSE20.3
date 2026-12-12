# Theory7 GFED URN regression (2026-12-12)

User supplied Studio export ngbse-256df1ff.json after scheduling the worker. Source journal head count 37, digest feafcc7b2558147457a055683772b2e24dc43de0d6525afe8e0208b8c3c708d1. Baseline tested hosted source branch head dbe516f9deb6e7f404a1843d608350c9433228e1 (reported package, deployed file hashes not independently checked).

Query: titles.title:(emissions OR "greenhouse gas") AND types.resourceTypeGeneral:Dataset AND relatedIdentifiers.relationType:IsNewVersionOf

Two captured DataCite metadata records (not underlying datasets):
- 10.18739/a22v2cc71: IsNewVersionOf, URN urn:uuid:528b9696-e5c3-4074-8623-ef475d8f46c7; raw SHA-256 40a53dfce9a6d85d34b157ccedf24bab3e7ab1d9e25cc56eaf715b19e208852b.
- 10.18739/a26m3361s: IsNewVersionOf, URN urn:uuid:5fc95412-b17e-49f3-bf78-10f65ff1ccab; raw SHA-256 292596ecb131d80fc225209037abc85a290ebc543fa4135bf0cdb37dd26eb6ac.

Observed 3/6 actions, one round, no_productive_task, zero scans with recognized links, zero comparisons and no seeds; two source_access gaps. No confirmed anomaly in emissions values. Cron scheduling was configured and this browser export exists; it does not independently identify the worker's launcher.

Root cause: prior version_links only supports DOI ordered relations in DataCite records. Existing ledgers must retain their historical scan and seed derivations; do not reinterpret historical events under a new scan rule. New optional identifiers field records a bounded, search-safe URN subset separately from fetchable links. Existing safe URL admission unchanged. Search only via configured public DataCite index, with exact quoted identifier fields and known DOI exclusions; actual equality checked on retained metadata, not on search rank. Unique own identifier yields a candidate metadata comparison, not verified identity. Related identifier only, ambiguity, no result or unsupported identifier stay unresolved (unsupported syntax outside this narrow subset is not interpreted). Existing round/action bounds apply. No automatic gap closure.

References: https://support.datacite.org/docs/queries and https://support.datacite.org/docs/what-is-the-identifiers-attribute-in-the-rest-api

Regression fixtures in tests/test_urn_versions.py are deliberately reduced synthetic representations of the two observed records and hypothetical responses; not original source bytes. Original export remains with owner. No API credentials, private paths or raw research journals committed. CI verifies implementation and replay on fixtures; live DataCite resolution of these URNs remains a separate experiment, as does updated Theory7 installation.
