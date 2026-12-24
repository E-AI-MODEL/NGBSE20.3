# Offline acquisition foundation
Run from the NGBSE repository root, Python 3.10+ on POSIX. No network calls.
```sh
PYTHONPATH=. python research/ai-facing-information-integrity/pipeline.py --manifest /authorized/capture-manifest.json --capture-root /authorized/captures --storage /private/new-run --limit 500 --parquet
python -m unittest discover -s tests -p 'test_ai_integrity*.py' -v
```
Only authorized local captures, fixture or approved archive mode. Optional Parquet requires pyarrow; absence is an explicit failure, not synthetic export. Manifest fields: schema=1, mode, authorization_ref, terms_reviewed, audit_repaired, selection_ref, entries. Entry: domain (canonical DNS hostname), sample broad/targeted/longitudinal, url, retrieved_at timezone, representation, status, sha256 and relative path for observed, otherwise null, version_at or null. Hostnames are not registrable domains; do not aggregate into the 100k measure until a frozen public-suffix policy is implemented and validated. Flags record declarations, not proof of authorization or rights. No public raw output. Private storage mode 0700, immutable canonical manifest and captures, batch plan, native Ledger, checkpoint with head, atomic JSONL and Parquet. Retry post-ledger crash idempotently; overlap captured with separate sample membership, increment unique host once. Fixture counts excluded from live research. Native per-batch ledger scope is capture integrity, not content comparison or finding.
Next: independent safe archive/frame and rights validation, PSL policy, selection stratification, comparable multi-version captures, semantic review, persistent GitHub run lease and checkpoint verification, bounded authorized acquisition. The old collector is quarantined. No live collector implemented or assessed yet.

Audit original archive offline, only on approved private storage (do not put archive into repository). Use a clean checkout pinned to the native replay revision, and pass the pinned commit explicitly:

```sh
python research/ai-facing-information-integrity/archive_audit.py /private/ngbse20.3-llmsweb-research-full.zip --native-repo /path/to/clean/checkout --native-ref 8fa09495c6abb706b2846f03e13604ac69f3d630 > /private/audit-result.json
```

Only aggregate results should be reviewed for release. No raw records printed. Compare `ARCHIVE_AUDIT_RESULT.json`; native replay authenticates journal structure, not real collection-time claims.

Branch run lease: run_state.py contains pure acquire/finish state transitions; caller must use exact-head conditional non-force Git update and append completed record atomically with state. Do not clear an active lease on timeout alone; reconcile actual writer and prior evidence. Unit tests cover wrong owner, overlap, closed broad gate, caps and zero-result blocked run. This does not yet prove distributed concurrency or scheduled GitHub execution.
