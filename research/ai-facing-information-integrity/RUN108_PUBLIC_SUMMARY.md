# Run 108: relative links and copied AI index in immutable source

A pinned, MIT-licensed source repository publishes the same AI-facing index and full-artifact blob at root and in a .llms directory. The index contains nine relative links. Six resolve to existing tree entries relative to root; three are absent at that source revision. Zero resolve relative to the copied index in the .llms directory, including the six present root paths. This shows a concrete source-level dependency on base location, not a measured live website or AI behavior. The full artifact matched its pinned Git blob but was not retained because the text-retention gate stopped acquisition, so its content was not analyzed. Scope may be deliberate; no model effect inferred or third-party instructions executed.

Source: [pinned public MIT-licensed repository](https://github.com/aircodelabs/llms-txt-generator/tree/4387ce5d7b079ba87437de875b20e9c68de15261).

Exact parent: 96 AI-integrity unittest cases (91 passed, five skipped) plus 13 publisher robots policy tests passed; three HTTP 200 immutable source receipts checked against Git blob identities and lengths. Seven native receipt/path observations, zero claims. Restricted measurement readback verified.

Broad sample 0/100,000; targeted 25 domains / 30 representations. No new targeted admission, confirmed finding, or model run. Broad gate stays closed.
