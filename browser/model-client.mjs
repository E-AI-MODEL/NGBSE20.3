// Optional WebLLM client. The model receives data and a JSON schema, never tools.
const MAX_BYTES = 100000;
const enc = new TextEncoder();
const exact = (obj, keys) => obj && typeof obj === "object" && !Array.isArray(obj) &&
  Object.keys(obj).sort().join("|") === [...keys].sort().join("|");

export function checkRequest(envelope, selectedModel) {
  if (!exact(envelope, ["request", "request_sha256"]) ||
      !/^[a-f0-9]{64}$/.test(envelope.request_sha256)) throw new Error("Invalid request");
  const r = envelope.request;
  if (!r || !(r.schema_version === 1 ||
      (r.schema_version === 2 && r.profile === "research-loop-v1" && r.task === "ballm")) ||
      r.runtime !== "webllm" ||
      r.model !== selectedModel || !["ballm", "semantic"].includes(r.task) ||
      typeof r.id !== "string" || !/^model:[a-f0-9]{32}$/.test(r.id) ||
      !Number.isInteger(r.max_output_tokens) || r.max_output_tokens < 128 ||
      r.max_output_tokens > 4096 || typeof r.instruction !== "string" ||
      typeof r.context !== "object" || r.context === null ||
      typeof r.response_schema !== "object" || r.response_schema === null ||
      enc.encode(JSON.stringify(envelope)).length > 100000) throw new Error("Invalid model job");
  return r;
}

function usage(value) {
  if (!value) return null;
  const {prompt_tokens, completion_tokens} = value;
  return [prompt_tokens, completion_tokens].every(v => Number.isSafeInteger(v) && v >= 0 && v <= 10000000)
    ? {prompt_tokens, completion_tokens} : null;
}

export async function executeRequest(engine, envelope, selectedModel) {
  const r = checkRequest(envelope, selectedModel);
  const receipt = {id: r.id, request_sha256: envelope.request_sha256,
    runtime: r.runtime, model: r.model, status: "error", output: null, usage: null};
  try {
    const reply = await engine.chat.completions.create({
      model: selectedModel, stream: false, temperature: 0.1, max_tokens: r.max_output_tokens,
      messages: [
        {role: "system", content: r.instruction},
        {role: "user", content: JSON.stringify(r.context)}
      ],
      response_format: {type: "json_object", schema: JSON.stringify(r.response_schema)}
    });
    receipt.usage = usage(reply.usage);
    if (reply.model !== selectedModel) return receipt;
    const choice = reply.choices?.[0];
    if (choice?.finish_reason === "length") {
      receipt.status = "truncated";
      return receipt;
    }
    const output = choice?.message?.content;
    if (choice?.finish_reason !== "stop" || choice?.message?.tool_calls?.length ||
        typeof output !== "string" || enc.encode(output).length > MAX_BYTES) return receipt;
    receipt.status = "completed";
    receipt.output = output;
  } catch {
    // No raw provider error, no cloud fallback or automatic retry.
  }
  return receipt;
}

export async function loadBrowserModel(model, onProgress = () => {}) {
  if (!globalThis.isSecureContext || !globalThis.navigator?.gpu ||
      !await globalThis.navigator.gpu.requestAdapter()) throw new Error("WebGPU unavailable");
  const {CreateWebWorkerMLCEngine, prebuiltAppConfig} = await import("@mlc-ai/web-llm");
  if (!prebuiltAppConfig.model_list.some(item => item.model_id === model))
    throw new Error("Select an explicitly supported model");
  const worker = new Worker(new URL("./worker.mjs", import.meta.url), {type: "module"});
  try {
    const engine = await CreateWebWorkerMLCEngine(worker, model, {initProgressCallback: onProgress});
    let active = false;
    return {
      async run(envelope) {
        if (active) throw new Error("Model already running");
        active = true;
        try { return await executeRequest(engine, envelope, model); }
        finally { active = false; }
      },
      dispose() { worker.terminate(); }
    };
  } catch (error) {
    worker.terminate();
    throw new Error("Local model could not be loaded");
  }
}
