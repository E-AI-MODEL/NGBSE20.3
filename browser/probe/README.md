# Reproduce the local WebLLM probe

The fixtures are fictional and cover education, transport and energy. They do not address cybersecurity or call an external collector. No browser prompt leaves loopback. The probe does not alter model-client.mjs, worker.mjs, the request schema or Ledger behavior.

1. In `browser/`, install the pinned WebLLM dependency with `npm install --ignore-scripts`. Have Chromium, Playwright and esbuild available. The runner accepts module paths in `NGBSE_PLAYWRIGHT` and `NGBSE_ESBUILD` when they are not installed next to it.
2. Keep the listed weights outside the repository. Use the pinned Hugging Face revision and WASM library revision listed in each model manifest. Verify them with `python browser/probe/verify-assets.py /path/to/assets` before running. Place each manifest and its assets at `<assets>/<model-id>/`.
3. From the repository root, issue jobs on fresh SQLite files for all three models together:

   ```sh
   python browser/probe/ledger.py prepare jobs \
     Qwen2.5-0.5B-Instruct-q4f32_1-MLC \
     Qwen2.5-1.5B-Instruct-q4f32_1-MLC \
     Qwen2.5-3B-Instruct-q4f32_1-MLC
   ```

4. Run each model separately, with separate browser profile directories. Use `NGBSE_CHROMIUM` for the actual executable. Only on the cloud software-rendered test path, use `NGBSE_SWIFTSHADER=1`; leave it unset on hardware. Reuse an output directory only for an intentional cache experiment.

   ```sh
   node browser/probe/run.mjs MODEL_ID /path/to/assets jobs /path/to/result
   python browser/probe/ledger.py assess jobs /path/to/result/result.json
   ```

The runner substitutes the asset locations in the runtime’s built-in configuration on localhost. The application still performs its existing adapter check, worker load, inference and receipt formation. The UI starts only on click; the page and worker are restricted to the same origin. The test browser’s POST/egress guard would reject data outgoing with prompts. Model asset bytes requested by the browser are loopback traffic, not an internet download time. A run never counts as inference merely because weights loaded or a shader dispatched.

The same six system/user messages, output schemas and 256-token limit are compared; envelope IDs and model IDs are intentionally different. Each receipt goes into exactly its pending ledger. A model’s “completed” receipt and valid JSON are not a correctness judgement. Score each run at four separate gates:

- Completion documented from the browser, with latency, actual response token counters if present and any errors.
- Strict JSON, allowed reference IDs and whole-batch acceptance by the real Ledger.
- BALLM: grounded, falsifiable question that probes a consequential gap; an empty proposal list or paraphrase is not substantive.
- Semantic: correct relationship and scope per case, with the numerical evidence and a relevant limitation cited when available. Review proposals remain separate from accepted evidence.

For Linux cloud measurements the runner samples PSS (proportional resident memory of the browser and children), not GPU allocation or total host RAM. SwiftShader is a CPU WebGPU adapter; transfer, load, generation rates and memory are not representative of a hardware GPU. Output files include synthetic prompts' responses only. Do not mix the existing mock tests with actual inference counts.

For the separate 1-token diagnostic, add `NGBSE_SMOKE=1 NGBSE_TIMEOUT_MS=90000` and use a fresh output directory with the 0.5B variant. It calls WebLLM directly through the same module worker, skips the response schema, and does not produce a Ledger receipt. Do not mix it with the six paired jobs.
