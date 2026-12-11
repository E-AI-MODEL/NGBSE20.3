# Research Orchestrator

The orchestrator connects existing discovery, document retrieval, passage search, gap harvesting and BALLM proposal intake in a synchronous, bounded workflow. It accepts a free research question and declared scope. The first discovery query is the question itself, not a model-generated strategy. Lexical passage queries are derived from up to 32 distinct words. This is a deliberately small working slice, not a general research agent.

    from pathlib import Path
    from ngbse.ledger import Ledger
    from ngbse.orchestrator import DocumentBinding, Policy, execute
    from ngbse.discovery_adapters import datacite

    ledger = Ledger.create("out/run.sqlite")
    result = execute(ledger, "What was measured?", scope="Approved public research",
                     providers={"datacite": datacite},
                     bindings=[DocumentBinding("report", "Publisher", "https://example.org/report",
                                "text", local_path=Path("report.txt"), direct=True)],
                     policy=Policy(max_actions=4, max_rounds=2))

The caller must create the output directory first. Every source binding is explicit and trusted configuration. A direct binding can be read without a discovery match; other bindings require an exact matching candidate URL. Unknown candidates are stored and never fetched automatically. Matching a reviewed binding is recorded as shortlisting, not evidence validation. Local bytes are not proof that the declared remote source produced them.

A single shared action budget counts both discovery and document attempts, including failed attempts. It is enforced by ledger replay before either kind of reservation. It is not a monetary, token or global wall-clock cap. The policy also bounds rounds, hits per search, and passages per document. Direct sources retain one opportunity before discovery exhausts the budget. Provider ordering follows the caller's configuration; no hidden fallback. The existing field-lookup loop also works independently. With explicit field bindings and expectations, it now runs inside the orchestrator and shares the action budget. See CORE.md.

After each round, the engine searches captured text, persists exact passages and harvests gaps. Optional caller-supplied proposer receives bounded local context containing passages, gaps and candidate references, not whole documents. It returns ordinary BALLM proposal objects; the existing intake validates the references. No new model provider is invoked by default. A separate trusted approve_followup callback must return True for an exact proposed question before another discovery round. It is the caller's responsibility to ensure the approved query is safe to send to configured providers. A proposal's own permission fields are not accepted. The initial question must also be authorized for all supplied providers. The approval is a recorded local declaration, not authenticated identity.

The ledger records initial scope, each round's query and basis, completed actions and proposal IDs, and a stop reason. No repeated query, unbounded loop or automatic exact document retry. A stopped journal is read-only. Interrupted work remains explicitly running/pending; this first slice does not implement orchestration recovery/resumption, and rejects a second invocation on the same journal. Callback code is trusted, not sandboxed. The supplied public transport has its own existing endpoint and deadline restrictions. Arbitrary callbacks may have side effects and are outside those guarantees.

Report returns the research trail, not a generated answer or a verified conclusion. Document assessments, semantic model integration, question decomposition, arbitrary source admission, native PDF parsing, and comparative evaluation remain separate future work.

Tests include two-round discovery of a new source after caller-approved BALLM follow-up, real local document reads, exact public binding, budget, unknown source isolation, invalid proposals, failed providers, repeated questions and interruption. Synthetic callbacks are not evidence of live model quality. An opt-in [orchestrator-probe] push runs a real keyless DataCite search and USGS document retrieval together; it measures plumbing and retained provenance, not research superiority.

## Open public exploration (step A, first increment)

    python -m ngbse.explore run "water quality monitoring" run.sqlite --scope "Public environmental research" --public --provider datacite --provider wikipedia --actions 6
    python -m ngbse.explore inspect run.sqlite

The public question is sent to the chosen indexes. No confidential questions. DataCite returns actual landing/content references; Wikipedia returns page references. Neither is a general web search. No final source hostname or endpoint is preconfigured. Existing exact-bindings mode is unchanged. Caller opt-in authorizes the class of read-only public retrieval actions, not a judgment of relevance, authenticity or publisher identity.

Current-round search, review, source registration, link, admission and reserved attempt are replayable. Registration, admission and reservation occur in one expected-head transaction before network retrieval. Provider ranks are interleaved as a scheduling heuristic, not evidence of relevance. No additional host list or source quota. Deferred and failed candidates remain visible. Exact registered references are not retrieved twice by this path. The report includes the agenda, document metadata and exact passage references.

The existing pinned DNS/TLS transport accepts canonical static HTTPS paths without userinfo, query strings, percent-encoded paths, fragments or redirects. Actual MIME selects text, HTML, JSON or CSV extraction. JSON and CSV are text captures, not parsed records; both and HTML are explicitly partial. Raw bytes are hashed but not retained. Native PDF, source-link/archival exploration, richer URL handling, schema discovery, gap-derived tasks and resume remain work in steps A–D. This opt-in path is a first slice, not autonomous arbitrary-question research or an anonymous public fetch service. Injected callbacks remain trusted.

The live CI probe is explicitly selected on the development PR. It prints search and retrieval outcomes, including failures, without using keys or models. Tests separately exercise malformed references, budget, replay authority, failures and interruptions.

The opt-in structured route now retains original JSON/CSV payloads, inspects their structure, follows explicit version metadata and reports candidate structural comparisons. See [STRUCTURED.md](STRUCTURED.md). The default open-discovery path retains its existing text-capture behavior.
