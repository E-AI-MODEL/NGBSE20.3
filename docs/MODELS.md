# Browser-first model exchange

The model is optional. NGBSE's Python research engine remains responsible for source permissions, budgets, recorded observations and validation. Browser inference is a separate capability, not a second research engine. This first increment provides a versioned request/receipt protocol and a WebLLM client. It does not yet pause/resume the existing synchronous orchestrator, run a live model in CI or expose an HTTP endpoint.

## Local exchange

Use an active ledger with recorded passages or gaps. Configure a separate model request budget once. A trusted caller explicitly selects context, task and model.

    from ngbse.model_exchange import configure, issue, submit
    configure(ledger, max_jobs=4)
    job = issue(ledger, task="ballm", runtime="webllm", model="your-reviewed-model-id",
                passage_ids=[passage_id], max_output_tokens=1024)
    # Export job as JSON and pass it to the browser client.
    # Submit the receipt returned by that client:
    result = submit(ledger, receipt)

For a semantic request, pass task="semantic", claim_id and passage IDs. The recorded request contains only selected passage excerpts, source identifiers, extraction limitations, selected gaps and the question or claim. A context cap and token ceiling are explicit; no automatic sending or silent truncation. No source path, provider key or whole document is included by the exchange itself. Caller must still ensure selected text is suitable for the chosen runtime. The runtime and model labels are declarations, not cryptographic proof that a particular model executed.

The CLI supports configure, issue, submit and cancel. Export a request with python -m ngbse.model_exchange out/run.sqlite issue --task ballm --model MODEL --passage PASSAGE_ID, after configuring the budget. The browser receipt is an explicit input to submit. A changed ledger head invalidates the response; cancel and issue a fresh request. A pending request consumes one model job and prevents run closure. No automatic retry or fallback.

The receipt is bound to the exact recorded request digest, model and runtime. Output is parsed as strict JSON with duplicate-key rejection and validated against the exact selected references. A malformed batch is rejected as a whole; raw invalid output is not written, only a bounded hash when available. BALLM uses the existing intake and records review-only seeds; semantic output creates assessment proposals with no automatic acceptance, claim promotion or evidence links. An empty proposal list is valid. Separate model-call budget counts reservations; declared token usage is informational, not verified or a financial cap.

## Browser client

The optional browser package uses @mlc-ai/web-llm 0.2.89 (see https://www.npmjs.com/package/@mlc-ai/web-llm and https://github.com/mlc-ai/web-llm). Import browser/model-client.mjs from a bundler that resolves the package and module worker. The caller must select a reviewed model from WebLLM's supported model list and explicitly start model loading.

    const client = await loadBrowserModel(modelId, progress => updateProgress(progress));
    const receipt = await client.run(job);
    client.dispose();

Inference runs in a dedicated Web Worker on compatible WebGPU devices. The first model load can download substantial model artifacts. The browser's origin, package/model artifact integrity, caching, network policy and model license must be reviewed before deployment. Model loading is not promised to work on every phone or browser. No cloud fallback, tool calls or automatic source retrieval. Local inference does not imply the complete research process is offline; public-source collectors may still use the network. The browser client is not a trusted security boundary; all output must pass backend validation. Usage counters and runtime labels are client declarations. No browser GPU inference, mobile compatibility or model quality is established by mock tests.

Ollama and external runtime labels are supported by the same exchange envelope for future adapters, not implemented providers. Transformers.js remains a candidate for local embeddings and retrieval; no dependency added. Next integrate pause/resume orchestration, run actual browser model probes on selected hardware, then validate semantic quality before comparative research evaluation.

The optional [BALLM research checkpoint](BALLM-CHECKPOINT.md) now connects the exchange to the productive orchestrator at a safe round boundary. Model inference remains separately selected and model quality still requires a genuine runtime test.
