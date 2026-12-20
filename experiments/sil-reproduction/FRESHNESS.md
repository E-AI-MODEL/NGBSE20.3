# Freshness policy for SIL discovery

Default discovery window: rolling 30 days before the UTC run start; prioritize the last 7 days. Freeze the window in each run manifest. Require a verifiable publication, revision, release or observed incident timestamp within that window. Retrieval time alone is insufficient. Undated hits remain review candidates, not current findings. Reject recycled reports without a substantive recent event. Record publication, revision, event and retrieval dates separately.

Older primary documents, snapshots and standards may be used only as baselines, provenance, method references or to explain a recent change; do not count them as new hits. A newly discovered historical issue is not a recent event. Deduplicate syndicated reports and shared-origin observations. Prefer primary vendor advisories, release notes, commits, issue histories and dated official feeds. Apply the same rules across all chain functions and products.

Report recent findings separately from historical context and rejected stale candidates. Do not silently widen the window to fill a quota. If no eligible findings exist, report that outcome. This policy is a research requirement; automated enforcement and tests remain pending.
