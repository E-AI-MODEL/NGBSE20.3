import "./assets-config.mjs";
import {loadBrowserModel} from "../model-client.mjs";

const write=(k,v)=>(window.probe[k]=v);
window.probe={jobs:[],phase:"ready"};
document.querySelector("button").onclick=async()=>{
 const model=window.model, jobs=window.jobs;
 const t0=performance.now();
 let client;
 try{
  write("phase","loading");
  client=await loadBrowserModel(model,p=>write("progress",{progress:p.progress,timeElapsed:p.timeElapsed,text:p.text}));
  write("loadMs",Math.round(performance.now()-t0));
  write("phase","inference");
  for (const job of jobs) {
   write("current",job.tag);
   const t=performance.now();
   const receipt=await client.run(job.job);
   window.probe.jobs.push({tag:job.tag,promptHash:job.promptHash, case:job.case,task:job.task,elapsedMs:Math.round(performance.now()-t),receipt});
  }
  write("phase","complete");
 }catch(e){write("error",String(e));write("phase","error");}
 finally {client?.dispose();}
};
