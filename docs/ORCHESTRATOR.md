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

A single shared action budget counts both discovery and document attempts, including failed attempts. It is enforced by ledger replay before either kind of reservation. It is not a monetary, token or global wall-clock cap. The policy also bounds rounds, hits per search, and passages per document. Direct sources retain one opportunity before discovery exhausts the budget. Provider ordering follows the caller's configuration; no hidden fallback. The existing field-lookup loop continues to work independently; this orchestrator uses the document/discovery routes and does not yet integrate the field-lookup path.

After each round, the engine searches captured text, persists exact passages and harvests gaps. Optional caller-supplied proposer receives bounded local context containing passages, gaps and candidate references, not whole documents. It returns ordinary BALLM proposal objects; the existing intake validates the references. No new model provider is invoked by default. A separate trusted approve_followup callback must return True for an exact proposed question before another discovery round. It is the caller's responsibility to ensure the approved query is safe to send to configured providers. A proposal's own permission fields are not accepted. The initial question must also be authorized for all supplied providers. The approval is a recorded local declaration, not authenticated identity.

The ledger records initial scope, each round's query and basis, completed actions and proposal IDs, and a stop reason. No repeated query, unbounded loop or automatic exact document retry. A stopped journal is read-only. Interrupted work remains explicitly running/pending; this first slice does not implement orchestration recovery/resumption, and rejects a second invocation on the same journal. Callback code is trusted, not sandboxed. The supplied public transport has its own existing endpoint and deadline restrictions. Arbitrary callbacks may have side effects and are outside those guarantees.

Report returns the research trail, not a generated answer or a verified conclusion. Document assessments, semantic model integration, question decomposition, arbitrary source admission, native PDF parsing, the structured field collector route within the orchestrator and comparative evaluation remain separate future work.

Tests include two-round discovery of a new source after caller-approved BALLM follow-up, real local document reads, exact public binding, budget, unknown source isolation, invalid proposals, failed providers, repeated questions and interruption. Synthetic callbacks are not evidence of live model quality. An opt-in [orchestrator-probe] push runs a real keyless DataCite search and USGS document retrieval together; it measures plumbing and retained provenance, not research superiority.
