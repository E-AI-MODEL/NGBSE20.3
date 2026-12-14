# Document retrieval and passage assessment

NGBSE can now capture UTF-8 plain text and static HTML from explicitly authorized local files or reviewed public HTTPS endpoints. The existing public transport is reused with format-specific media types, no redirects, public-address validation, fixed endpoint and worker deadline. A trusted caller supplies the source binding, allowed source IDs and basis. Each document attempt consumes one existing run call; duplicate source/format attempts are blocked, and no document retrieval runs inside the existing field-lookup loop. A failed or interrupted retrieval is not evidence that a document lacks information.

    from ngbse.documents import retrieve_local, find_passages
    result = retrieve_local(ledger, "source", "report.txt", format="text",
                            basis=["run"], allowed_sources=["source"])
    hits = find_passages(ledger, result["document_id"], "comparison group",
                         persist=True)

The ledger stores the SHA-256 of captured input bytes, size, extracted text and its SHA-256, extractor, capture time, optional separately supplied source version time, and explicit truncation status. Unknown publication/version times remain null. Raw input bytes are not preserved by default; a hash does not reconstruct the original. The recorded passage offsets are character offsets into the exact stored extracted text, not PDF page numbers or HTML byte offsets. No native PDF parser, OCR, browser rendering, CSS visibility inference, layout or table reconstruction is provided. A caller may explicitly import already extracted UTF-8 PDF text via import_pdf_text; its input digest refers to those text bytes, not the original PDF, and it remains partial. HTML is static extraction with some non-content elements excluded, always partial. Captured text has a 100,000-byte limit with explicit truncation. Plain-text page breaks (form feed) are retained; other unsupported control characters remain rejected. Text normalization/extraction is not a completeness or authenticity guarantee. Do not retain confidential documents without an appropriate local data policy.

Passage retrieval is deterministic exact word-overlap ranking in overlapping 800-character windows. It is not semantic similarity or an exhaustive reading. A stored passage is checked on replay against the exact document and character range. A persisted search records its query, selected passages and empty results. Empty results mean no lexical match in the captured text, not absence in the source or the world.

## Semantic assessment boundary

    from ngbse import semantic
    package = semantic.context(ledger, "claim", [passage_id])
    # A caller or model can now propose an assessment against these exact passages.
    assessment = semantic.propose(ledger, claim_id="claim", passage_ids=[passage_id],
                                  relation="insufficient", rationale="No causal comparison",
                                  limitations="Captured passages only", producer="reviewer",
                                  expected_head=package["head"])
    semantic.review(ledger, assessment, status="accepted", reason="Retain limitation for follow-up")

The assessment context contains the exact passages, source descriptor, hashes and extraction limitations, with an explicit stale-head check on intake. Supports, contradicts, insufficient and context are proposed semantic relations, not verified evidence. A review records a local judgment, not authenticated identity or automatic truth. Reviewed disagreement or insufficiency yields a separate review-only gap; it cannot start a collector. A currently accepted supporting passage assessment without supporting field links yields document_support_unverified rather than claim_evidence. Opposing relations across document and field tracks produce claim_conflict; provenance and shared-lineage checks include both tracks. Rejected, deferred and unreviewed assessments do not count as support. Review does not close historical gaps or promote document judgments to field evidence. BALLM can reference registered passages and document assessments; context exports document metadata and selected stored passages, not the entire captured text. No external model is invoked and no claims or field-observation links are promoted automatically. The caller must not send sensitive context to external services without authorization.

Normal tests run offline. An opt-in [document-probe] GitHub push runs actual public plain-text and static HTML retrieval with exact passage matching in two different domains. Success establishes behavior for those endpoints, not semantic assessment quality. Native PDF extraction, live model-led analysis, general unstructured discovery-to-execution orchestration and benchmark comparison remain subsequent work.
