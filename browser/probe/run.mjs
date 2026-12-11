import http from 'node:http';
import fs from 'node:fs';
import {resolve,dirname,join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {readdir,readFile} from 'node:fs/promises';
const env=process.env;
const {chromium}=await import(env.NGBSE_PLAYWRIGHT??'playwright');
const {default:esbuild}=await import(env.NGBSE_ESBUILD??'esbuild');
const [model,weights,jobDirectory,outDir]=process.argv.slice(2);
if(!/^Qwen2\.5-(0\.5|1\.5|3)B-Instruct-q4f32_1-MLC$/.test(model))throw Error('Use an exact model ID');
const here=dirname(fileURLToPath(import.meta.url)), assets=resolve(weights), out=resolve(outDir);
fs.mkdirSync(out,{recursive:true});
const manifest=JSON.parse(fs.readFileSync(join(assets,model,'manifest.json')));
const files=new Map(manifest.files.map(x=>['/assets/'+x.path,{file:join(assets,x.path),size:x.bytes}]));
const jobs=JSON.parse(fs.readFileSync(join(jobDirectory,'jobs.json'))).filter(j=>j.model===model);
const csp="default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; connect-src 'self'; worker-src 'self';";
const pageHTML='<!doctype html><meta charset="utf-8"><title>NGBSE offline model probe</title><button>Start synthetic run</button><script type="module" src="/page.mjs"></script>';
for(const [src,dest] of [[env.NGBSE_SMOKE==='1'?'page-smoke.mjs':'page.mjs','page.mjs'],['worker-entry.mjs','worker.mjs']])
 await esbuild.build({entryPoints:[join(here,src)],bundle:true,format:'esm',target:'chrome120',outfile:join(out,dest),logLevel:'warning'});
const requested=[],blocked=[],errors=[];
const server=http.createServer((req,res)=>{
 if(req.method!=='GET'||req.headers['content-length']||req.headers['transfer-encoding']){blocked.push([req.method,req.url]);return res.writeHead(405).end();}
 const path=new URL(req.url,'http://127.0.0.1').pathname;
 if(req.url!==path){blocked.push([req.method,req.url]);return res.writeHead(400).end();}
 if(path==='/')return res.writeHead(200,{'content-type':'text/html','content-security-policy':csp}).end(pageHTML);
 if(['/page.mjs','/worker.mjs'].includes(path))return res.writeHead(200,{'content-type':'text/javascript','content-security-policy':csp}).end(fs.readFileSync(join(out,path.slice(1))));
 const entry=files.get(path.replace("/resolve/pinned/","/"));
 if(!entry){blocked.push(path);return res.writeHead(404).end();}
 requested.push({path,bytes:entry.size});
 const mime=path.endsWith('.json')?'application/json':path.endsWith('.wasm')?'application/wasm':'application/octet-stream';
 res.writeHead(200,{'content-type':mime,'content-length':entry.size});
 const stream=fs.createReadStream(entry.file);res.on('close',()=>stream.destroy());stream.pipe(res);
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const origin='http://127.0.0.1:'+server.address().port;
const profile=join(out,'profile'), sw=env.NGBSE_SWIFTSHADER==='1', prefix='--user-data-dir='+profile;
let context,sample,pending=false,peakPssKb=0,basePssKb=null,memSamples=0;
async function memory(){
 if(pending||process.platform!=='linux')return;
 pending=true;
 try{
  const pids=(await readdir('/proc')).filter(s=>/^\d+$/.test(s));
  const owners=await Promise.all(pids.map(async id=>{try{
   const [cmd,status]=await Promise.all([readFile('/proc/'+id+'/cmdline','utf8'),readFile('/proc/'+id+'/status','utf8')]);
   return [id,status.match(/^PPid:\s+(\d+)/m)?.[1],cmd];
  }catch{return []}}));
  const active=new Set(owners.filter(o=>o[2]?.split('\0').includes(prefix)).map(o=>o[0]));
  for(let i=0;i<8;i++)for(const [a,b] of owners)if(active.has(b))active.add(a);
  const pss=(await Promise.all([...active].map(async id=>{try{
   return Number((await readFile('/proc/'+id+'/smaps_rollup','utf8')).match(/^Pss:\s+(\d+)/m)?.[1]??0);
  }catch{return 0;}}))).reduce((a,b)=>a+b,0);
  if(pss){peakPssKb=Math.max(peakPssKb,pss);memSamples++;return pss;}
 }finally{pending=false;}
}
let snapshot={phase:'not-started',jobs:[]}, adapter=null, version=null, preClickFetches=null, err=null;
const result=()=>({model,version,adapter,softwareWebGPU:sw,filesBytes:manifest.files.reduce((a,f)=>a+f.bytes,0),
 transferredBytes:requested.reduce((a,f)=>a+f.bytes,0),requested,blocked,errors,preClickFetches,basePssKb,peakPssKb,memSamples,...snapshot,error:snapshot.error??err});
const save=()=>fs.writeFileSync(join(out,'result.json'),JSON.stringify(result(),null,2));
try {
 context=await chromium.launchPersistentContext(profile,{
   executablePath:env.NGBSE_CHROMIUM,headless:true,serviceWorkers:'block',
   args:sw?['--enable-unsafe-webgpu','--enable-unsafe-swiftshader','--use-angle=swiftshader','--enable-features=Vulkan','--disable-vulkan-surface']:[],
   timeout:25000
 });
 version=context.browser()?.version();
 await context.route('**/*',r=>{
  if(new URL(r.request().url()).origin!==origin||r.request().method()!=='GET'||r.request().postData()){
   blocked.push([r.request().method(),new URL(r.request().url()).origin]);return r.abort();
  }return r.continue();
 });
 const page=context.pages()[0]??await context.newPage();
 page.on('pageerror',e=>errors.push(String(e).slice(0,600)));
 page.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,450));});
 await page.goto(origin);
 await page.waitForFunction(()=>window.probe?.phase==='ready');
 adapter=await page.evaluate(async()=>{
  const a=await navigator.gpu?.requestAdapter();
  return a?{vendor:a.info.vendor,arch:a.info.architecture,fallback:a.info.isFallbackAdapter,f16:a.features.has('shader-f16'),
   maxBufferSize:a.limits.maxBufferSize,maxStorageBufferBindingSize:a.limits.maxStorageBufferBindingSize}:null;
 });
 if(!adapter)throw Error('WebGPU adapter unavailable');
 preClickFetches=requested.length;
 if(preClickFetches!==0)throw Error('Model fetch before start');
 await page.evaluate(({model,jobs})=>Object.assign(window,{model,jobs}),{model,jobs});
 basePssKb=await memory();
 sample=setInterval(()=>memory().catch(()=>{}),750);
 await page.locator('button').click();
 const deadline=Date.now()+Number(env.NGBSE_TIMEOUT_MS??600000);
 let last='';
 while(Date.now()<deadline){
  await new Promise(r=>setTimeout(r,1500));
  snapshot=await page.evaluate(()=>window.probe);
  save();
  const current=snapshot.phase+' '+snapshot.jobs.length+' '+Math.round((snapshot.progress?.progress??0)*100);
  if(current!==last){console.log(model,current); last=current;}
  if(['complete','error'].includes(snapshot.phase))break;
 }
 if(!['complete','error'].includes(snapshot.phase))throw Error('Time budget exceeded');
}catch(e){err=String(e);}
finally{
 clearInterval(sample);save();
 await context?.close();server.closeAllConnections();server.close();
}
console.log(JSON.stringify({model,phase:snapshot.phase,error:snapshot.error??err,jobs:snapshot.jobs.length,blocked:blocked.length,errors}));
