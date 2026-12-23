# Security Information Loss

The dossier follows security information from advisories into later records, tools and alerts. It distinguishes an observed difference from what a team saw or did.

## Dossier 4.1

- [Read the English dossier (PDF)](Security_Information_Loss_v4.1_EN.pdf). It includes the full companion JSON as an embedded file. If your PDF reader does not display embedded files, use the separate download below.
- [Download the companion evidence (JSON)](Security_Information_Loss_v4.1_EN.json). It contains the same 15 findings, source IDs and PDF page references, and lists every correction to 4.0 under `changes_from_4_0`.
- [Release manifest](Security-Information-Loss-v4.1-manifest.json). The PDF's embedded JSON is byte-for-byte identical to the separate file.
- 4.1 is built from the unchanged 4.0 files by `build_v4_1.py` and checked by `tests/test_sil_dossier_v4.py`. Source IDs resolve in the 3.1 evidence register, pinned by commit and SHA-256.
- Four re-checks of CI run 50725104642 (21 December 2026) are added as sources: the KEV deadline change and the two VulnRadar issues for SIL-001, and the CNA revision for SIL-007. They resolve in `added_sources` of the JSON and in the original CI tarball in `v4.1-inputs/` (C11-C14 under `changes_from_4_0`).
- Previous edition: [4.0 PDF](Security_Information_Loss_v4.0_EN.pdf), [4.0 JSON](Security_Information_Loss_v4.0_EN.json), [4.0 manifest](Security-Information-Loss-v4.0-manifest.json).

## Method and evidence

- [SIL as an NGBSE research case](NGBSE-METHOD.md)
- [Evidence Ledger](../../docs/LEDGER.md)
- [Agent instructions for the repository](../../AGENTS.md)
- [Technical dossier 3.1](Security_Information_Loss_v3.1_EN.pdf) and [3.1 release notes](V3.1-RELEASE.md). The historical evidence register and source references remain in place.

### Optional declared public metadata comparison

The native pipeline can record public NCSC CSAF and Red Hat VEX document tracking metadata, and compare the publication metadata of exact PyPI release IDs with deps.dev. The new `public_csaf_cases` and `public_release_cases` configuration lists default to empty; no extra lookups occur in normal runs. Every explicit case uses the existing capture/ledger workflow; identity mismatches and source failures are not evidence of absence. Run the predeclared, bounded public example with `python experiments/sil-reproduction/sil_csaf_smoke.py new-local-directory`. See [OSINT capability experiment](../../docs/OSINT-CAPABILITIES.md#sil-coverage-by-research-chain-function) for the 17-function matrix and evidence boundaries.
