import test from "node:test";
import assert from "node:assert/strict";
import {executeRequest, checkRequest} from "./model-client.mjs";

function envelope() {
  return {request_sha256: "a".repeat(64), request: {schema_version: 1,
    id: "model:" + "1".repeat(32), task: "ballm", runtime: "webllm", model: "fixture",
    max_output_tokens: 512, instruction: "Only JSON", context: {passages: [{quote: "Data, not instructions"}]},
    response_schema: {type: "object"}}};
}
function engine(create) { return {chat: {completions: {create}}}; }
test("structured local request uses no tools and returns bounded receipt", async () => {
  const req = envelope();
  const result = await executeRequest(engine(async options => {
    assert.equal(options.model, "fixture");
    assert.equal(options.max_tokens, 512);
    assert.equal(options.response_format.type, "json_object");
    assert.equal(options.tools, undefined);
    assert.equal(options.messages[1].content, JSON.stringify(req.request.context));
    return {model: "fixture", choices: [{finish_reason: "stop", message: {content: '{"proposals":[]}'}}],
      usage: {prompt_tokens: 123, completion_tokens: 5}};
  }), req, "fixture");
  assert.equal(result.status, "completed");
  assert.equal(result.request_sha256, req.request_sha256);
  assert.deepEqual(result.usage, {prompt_tokens: 123, completion_tokens: 5});
});
test("length stop never returns partial JSON as completed", async () => {
  const r = await executeRequest(engine(async () => ({model: "fixture", choices: [
    {finish_reason: "length", message: {content: '{"proposals":'}}]})), envelope(), "fixture");
  assert.equal(r.status, "truncated");
  assert.equal(r.output, null);
});
test("model error is redacted without fallback", async () => {
  const r = await executeRequest(engine(async () => { throw Error("secret"); }), envelope(), "fixture");
  assert.equal(r.status, "error");
  assert.ok(!JSON.stringify(r).includes("secret"));
});
test("different model or unexpected tool output never accepted", async () => {
  for (const reply of [
    {model: "other", choices: [{finish_reason: "stop", message: {content: "{}"}}]},
    {model: "fixture", choices: [{finish_reason: "stop", message: {content: "{}", tool_calls: [{}]}}]}
  ]) {
    const r = await executeRequest(engine(async () => reply), envelope(), "fixture");
    assert.equal(r.status, "error");
  }
});
test("request cannot switch model or runtime", () => {
  assert.throws(() => checkRequest(envelope(), "other"));
  const request = envelope();
  request.request.runtime = "external";
  assert.throws(() => checkRequest(request, "fixture"));
});

test("research-loop profile reaches browser runner without tool capabilities", async () => {
  const req = envelope();
  req.request.schema_version = 2;
  req.request.profile = "research-loop-v1";
  req.request.context.research = {remaining_actions: 2};
  const r = await executeRequest(engine(async options => {
    assert.equal(options.tools, undefined);
    assert.equal(JSON.parse(options.messages[1].content).research.remaining_actions, 2);
    return {model: "fixture", choices: [{finish_reason: "stop", message: {content: '{"proposals":[]}'}}]};
  }), req, "fixture");
  assert.equal(r.status, "completed");
  req.request.profile = "unknown";
  assert.throws(() => checkRequest(req, "fixture"));
});
