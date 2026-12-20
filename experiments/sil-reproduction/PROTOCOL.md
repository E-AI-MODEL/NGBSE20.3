# SIL 3.0 research and reproduction protocol

The research concerns the complete security information chain, from discovery and validation through publication, distribution, assessment, implementation and verification. KEV is one bounded experiment, not validation of the entire chain.

## Evidence integrity

Committed companion files: [PDF](Security_Information_Loss_v3.0_EN%202.pdf) and [JSON](Security-Information-Loss-evidence-v3.0%202.json). Both Git blob IDs match the original local files.
The JSON is byte-identical to the earlier evidence file; internal dossier_version 2.0 and dataset_version 0.9.0 are intentionally retained.
Expected JSON SHA-256: e906c14f1413302ff0f7156931885a401ce64d8ad90b60b09129d0d5285c9bbb
Expected PDF SHA-256: 9cc82c99f73acce5f0cf7ba6e3af53e80239f71b0606774b1fc8f34592cd4938

## Research scope

Investigate loss, propagation, amplification, accumulation, persistence and recovery across technical and organizational boundaries. Distinguish observed source changes, simulated consumer behavior, reported operational outcomes and unobserved decisions. Include SIL-002 instruction integrity, applicability and scoring, scanner and finding management, patch distribution and recovery. Do not treat shared-origin reports as independent confirmation. Keep negative results and unresolved gaps.

## KEV experiment

Run python3 kev-reproduce.py from this directory. The five pinned snapshots cover selected transitions only, not the complete catalog history. The 15 December transition has two additions and two ransomware revisions; 18 December has ten additions and two removals. A count-triggered full refresh incorporates changes when the count changes. New-ID-only import retains existing values and removed records. These are modeled policies, not observations of deployed products.

The historical kev-output.txt is preserved as an author-side record with truncated hashes, not a new execution or independent replication. Full source hashes must be independently pinned before claiming verified input identity. Network retrieval and CI success do not establish operational consequences. EPSS and other cases require separate reproduction protocols and evidence.
