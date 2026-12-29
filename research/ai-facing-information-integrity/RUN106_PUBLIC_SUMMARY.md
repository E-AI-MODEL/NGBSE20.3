# Run 106: selected language coverage in a published index

A separately screened MIT-licensed documentation publisher returned an AI-facing index that exactly matches the pinned repository blob. The index lists 24 English Markdown documents. The pinned source tree contains 25 English and 25 Spanish documentation pages; the index has no Spanish links. The generator explicitly adds a README and selected English documents, while the publisher describes the full artifact as every page concatenated. The unlisted English document is the AI-documentation guide itself. Scope and language selection may be deliberate. The full artifact returned HTTP 200 but was not retained under the existing retention/text-shape gate, so its live coverage and any downstream effect remain unmeasured. No complete source-pair admission or new formal finding.

Exact parent: 100 AI-integrity unittest cases, 95 passed and five skipped. Three HTTP receipts, 404/200/200; index exact pinned Git blob, one retained body, full body withheld by retention/text-shape gate. Five licensed source Git blobs verified; pinned source tree scoped. Owner measurement readback verified. Native ledger eight observations, no claims.

Broad sample 0/100,000; targeted 25 hosts / 30 representations. No new candidate, formally confirmed finding, or model run. Broad gate remains closed. No active security testing.
