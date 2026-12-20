# Freshness policy for SIL discovery

Default discovery window: rolling 30 days before the UTC run start; prioritize the last 7 days. Freeze the window in each run manifest. Require a verifiable publication, revision, release or observed incident timestamp within that window. Retrieval time alone is insufficient. Undated hits remain review candidates, not current findings. Reject recycled reports without a substantive recent event. Record publication, revision, event and retrieval dates separately.

Older primary documents, snapshots and standards may be used only as baselines, provenance, method references or to explain a recent change; do not count them as new hits. A newly discovered historical issue is not a recent event. Deduplicate syndicated reports and shared-origin observations. Prefer primary vendor advisories, release notes, commits, issue histories and dated official feeds. Apply the same rules across all chain functions and products.

Report recent findings separately from historical context and rejected stale candidates. Do not silently widen the window to fill a quota. If no eligible findings exist, report that outcome. ## Enforcement

`sil_freshness.py` enforces this policy, and tests/test_sil_pipeline.py (FreshnessTests) checks it. Each run freezes `reference_utc`, `window_days` (1–30, never widened) and `priority_days` in the journal scope and in `result.json`. Five dates are classified separately: `published_at`, `event_at`, `change_at`, `version_at` and `retrieved_at`.

- `change_at` is set only when a dated version comparison showed a substantive field change. For an advisory this is the commit date of the newer version.
- The basis is `change_at`, else `event_at`. Retrieval time never counts. A recent `version_at` without a substantive change is `modification_unverified`. No basis means `undated_review`.
- Any non-retrieval date after the reference (+10 min skew) is `future_rejected`. A basis before the window gives `historical`, or `stale_republished` when the publication itself is recent.
- Inside the window: `current_priority` (≤ 7 days) or `current`. Only these can become a new current finding, and only with a comparison and a counter-check; otherwise the item is a candidate.
- Older versions are still fetched as baselines. A correction can only be shown against an earlier version.

