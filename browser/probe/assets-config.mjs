import {prebuiltAppConfig} from "@mlc-ai/web-llm";
// Harness only: point the existing loader and worker at measured, pre-fetched weights.
for (const m of prebuiltAppConfig.model_list) {
 if (/^Qwen2\.5-(0\.5|1\.5|3)B-Instruct-q4f32_1-MLC$/.test(m.model_id)) {
  m.model=new URL(`/assets/${m.model_id}/resolve/pinned/`,self.location.origin).href;
  m.model_lib=new URL(`/assets/${m.model_id}/model.wasm`,self.location.origin).href;
 }
}
