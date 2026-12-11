# BALLM research checkpoint

The model-free loop remains the default. An explicit `--ballm-model` pauses a productive public run after retrieval, gap detection and deterministic seed generation, before the next round. A bounded model request is stored in the same journal. No model is loaded or invoked by Python. The request uses the new opt-in research-loop-v1 profile (schema version 2); older version 1 requests retain their original contract. The profile includes selected gaps, passages, current and recent queries, failed-attempt status and existing rule questions. The instruction asks for blindspot interpretation, curiosity, assumption testing and productive treatment of failures. These are instructions, not measured capabilities. The output remains a list of grounded review-only questions with an expected and disconfirming observation.

Example (choose a model actually supported by your local runtime):

    python -m ngbse.explore run "water AND relatedIdentifiers.relationType:IsNewVersionOf" run.sqlite --scope "Public dataset metadata" --public --provider datacite-metadata --structured --productive --rounds 2 --actions 6 --ballm-runtime webllm --ballm-model MODEL_ID
    python -m ngbse.explore request run.sqlite > request.json

Pass request.json to the browser client (or another explicitly selected runtime). No automatic external submission. Submit the returned exact receipt:

    python -m ngbse.model_exchange run.sqlite submit receipt.json
    python -m ngbse.explore inspect run.sqlite

Select one of the recorded accepted model candidate IDs to actually search its exact question:

    python -m ngbse.explore resume run.sqlite --select CANDIDATE_ID

Or explicitly cancel a pending model and continue the rule-based loop:

    python -m ngbse.explore resume run.sqlite --skip-model

After a completed/error receipt, resume without a selection follows the deterministic rule policy. The selected model direction takes precedence only when the caller approves its exact candidate ID. Search and retrieval still go through the existing provider and public-source controls. No model tool handle, no automatic claim promotion or gap closure. Model output may contain sensitive content despite instructions; review the proposed question before approval. A declared runtime/model receipt is not attestation of actual inference.

Checkpoint and model reservation are atomic. The frozen provider order and query/response limits are retained. The model cannot start a second request or a network action while this checkpoint is active. The exact receipt is validated by the existing model exchange. Round completion and the next round reservation are one expected-head transaction with a distinct continuation ID. This is safe pause/resume at a documented round boundary, not general recovery after an interrupted network request or process crash. Reopening an already finished checkpoint cannot repeat its external actions. Local caller code remains trusted; no multi-tenant server, worker lease or browser deployment added.

The test suite uses injected synthetic search/transport and model receipts, including stale, invalid, failed, and cancelled jobs, selection, duplicate resume and rule fallback. Browser mock tests do not establish actual WebGPU inference. The live external handoff probe is separate; it uses actual public source metadata and an explicitly authored receipt, not automatic local model inference. No new paid model API is required.

## External handoff experiment, 11 December 2026

Prepare run [48891109745](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/48891109745) captured actual public metadata and stored a pending model request in the private CI artifact for one day. The request SHA and journal anchor are fixed. The ChatGPT model in the development conversation inspected that exact request from the job log and authored the proposal in examples/ballm-probe/receipt.json. This was an explicit manual exchange, not inference initiated by the application, not a local browser model, and not an independent evaluator. The development assistant selects the single proposal as the trusted test caller. The test seeks to separate a physical-water research direction from the AI-emissions version chain found by the initial lexical search. No new model provider is configured. The second CI phase retrieves only the exact prepare artifact and validates the expected journal head and receipt before resuming; success still requires a genuine new capture. The receipt contains public references and research text, no private credentials.
