import "./assets-config.mjs";
import {CreateWebWorkerMLCEngine} from "@mlc-ai/web-llm";
// Separate diagnostic: one token, no schema, no Ledger, same worker and weights.
window.probe={jobs:[],phase:"ready",diagnostic:"one-token, no JSON grammar, no Ledger"};
document.querySelector("button").onclick=async()=>{
 const p=window.probe;
 const worker=new Worker(new URL("./worker.mjs",import.meta.url),{type:"module"});
 const t=performance.now();
 try {
  p.phase="loading";
  const e=await CreateWebWorkerMLCEngine(worker,window.model,{initProgressCallback:x=>p.progress=x});
  p.loadMs=Math.round(performance.now()-t);
  p.phase="inference";
  const s=performance.now();
  const response=await e.chat.completions.create({model:window.model,stream:false,max_tokens:1,temperature:0,
   messages:[{role:"user",content:"Repeat exactly: apple"}]});
  p.oneToken={elapsedMs:Math.round(performance.now()-s),usage:response.usage??null,
   text:response.choices?.[0]?.message?.content,finishReason:response.choices?.[0]?.finish_reason};
  p.phase="complete";
 }catch(e){p.error=String(e);p.phase="error";}
 finally{worker.terminate();}
};
