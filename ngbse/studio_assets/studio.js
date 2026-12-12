"use strict";
const $=id=>document.getElementById(id);
const hosted=!!document.querySelector('meta[name="ngbse-hosted"]');
const activePhase=p=>p==="queued"||p==="running";
const state={id:null, data:null, tab:"overview", timer:null, pending:false, generation:0, busy:null};
const labels={"datacite":"DataCite: landingspagina's en bestanden","datacite-metadata":"DataCite: datasetmetadata en versies","wikipedia":"Wikipedia: openbare beschrijvingen"};
const phaseLabels={queued:"In wachtrij",running:"Onderzoek loopt",finished:"Afgerond",awaiting_receipt:"Wacht op model",awaiting_selection:"Kies vervolg",interrupted:"Onderbroken"};
const stopLabels={action_budget:"Actiebudget bereikt",round_budget:"Rondebudget bereikt",no_productive_task:"Geen uitvoerbare vervolgtaak",followup_budget:"Onvoldoende budget voor vervolg",no_approved_followup:"Geen goedgekeurd vervolg",no_actions:"Geen acties uitgevoerd"};
let token=hosted?null:new URLSearchParams(location.hash.slice(1)).get("token");
try{if(!hosted){if(token){sessionStorage.setItem("ngbse-local-token",token);history.replaceState(null,"",location.pathname)}else token=sessionStorage.getItem("ngbse-local-token")}}catch{}
function el(tag,text,cls){const node=document.createElement(tag);if(text!==undefined&&text!==null)node.textContent=String(text);if(cls)node.className=cls;return node}
function add(parent,tag,text,cls){const node=el(tag,text,cls);parent.append(node);return node}
function line(parent,label,value,cls){if(value===null||value===undefined)return;const p=add(parent,"p",null,cls);p.append(el("strong",label+" "),document.createTextNode(String(value)));return p}
function details(parent,label){const d=add(parent,"details",null,"details");add(d,"summary",label);return d}
function entry(parent,title){const n=add(parent,"article",null,"entry");if(title)add(n,"h3",title);return n}
function notice(text,error=false){$("message").textContent=text;$("message").classList.toggle("error",error)}
function values(obj){return Object.values(obj||{})}
function textJSON(value){return JSON.stringify(value,null,2)}
function download(name,value){const blob=new Blob([textJSON(value)+"\n"],{type:"application/json"}),url=URL.createObjectURL(blob),a=el("a");a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),2000)}
async function api(path,body){
 if(!token)throw Error(hosted?"Voer je eigen toegangssleutel in.":"Open de link uit de lokale Python-console.");
 const options={headers:{"X-NGBSE-Token":token},cache:"no-store"};
 if(body!==undefined){options.method="POST";options.headers["Content-Type"]="application/json";options.body=JSON.stringify(body)}
 const res=await fetch(hosted?"."+path:path,options);
 const data=await res.json();if(!res.ok)throw Error(data.error||"Lokale aanvraag mislukt.");return data
}
function mode(){
 const p=$("mode").value==="productive";
 $("rounds").disabled=!p;$("rounds").min=p?2:1;
 if(!p)$("rounds").value=1;else if(Number($("rounds").value)<2)$("rounds").value=2;
 $("ballm-settings").disabled=hosted||!p;
 if(!p)$("ballm").checked=false;
 $("model-settings").hidden=!$("ballm").checked||!p;
 $("model").required=$("ballm").checked&&p;
}
$("mode").addEventListener("change",mode);$("ballm").addEventListener("change",mode);mode();
function updateButtons(){
 $("start-button").disabled=(hosted&&!token)||state.pending||state.busy!==null;
 $("history").disabled=state.pending;
}
async function refreshList(initial=false){
 const r=await api("/api/runs");state.busy=r.busy;
 if(initial){
  const host=$("provider-options");host.replaceChildren();
  for(const name of r.providers){const label=el("label",null,"check"),input=el("input");input.type="checkbox";input.name="provider";input.value=name;input.checked=name==="datacite-metadata"||r.providers.length===1;label.append(input,document.createTextNode(labels[name]||name));host.append(label)}
  if(!host.querySelector(":checked"))host.querySelector("input").checked=true;
 }
 const list=$("history");list.replaceChildren();
 const empty=el("option",r.runs.length?"Kies een onderzoek":"Nog geen onderzoeken");empty.value="";list.append(empty);
 for(const run of r.runs){const option=el("option",new Date(run.modified*1000).toLocaleString("nl-NL")+" · "+run.id.slice(0,8));option.value=run.id;list.append(option)}
 list.value=state.id||"";updateButtons();return r;
}
function stopPolling(){if(state.timer!==null)clearTimeout(state.timer);state.timer=null}
function poll(){stopPolling();state.timer=setTimeout(()=>openRun(state.id,false),1000)}
function pollOther(){stopPolling();state.timer=setTimeout(async()=>{try{await refreshList();if(state.busy)pollOther()}catch(error){notice(error.message,true)}},1500)}
async function openRun(id,reset=true){
 if(!id)return;stopPolling();const generation=++state.generation;state.id=id;
 if(reset){state.tab="overview";state.data=null;$("active").hidden=true;notice("Journaal openen…")}
 try{
  const result=await api("/api/runs/"+id);if(generation!==state.generation)return;
  state.data=result;state.busy=activePhase(result.phase)?id:state.busy===id?null:state.busy;
  render();await refreshList();
  if(generation===state.generation){if(activePhase(result.phase))poll();else if(state.busy)pollOther()}
 }catch(error){if(generation!==state.generation)return;notice(error.message,true);updateButtons()}
}
$("history").addEventListener("change",()=>{const id=$("history").value;if(id)openRun(id)});
$("start").addEventListener("submit",async e=>{
 e.preventDefault();if(state.pending||state.busy)return;
 const providers=[...document.querySelectorAll('input[name="provider"]:checked')].map(x=>x.value);
 if(!providers.length){notice("Kies minstens één zoekindex.",true);return}
 const body={question:$("question").value.trim(),scope:$("scope").value.trim(),providers,mode:$("mode").value,
  actions:Number($("actions").value),rounds:Number($("rounds").value),hits:Number($("hits").value),public:$("public").checked,
  model:$("ballm").checked?{runtime:$("runtime").value,model:$("model").value.trim(),max_jobs:1,max_output_tokens:1024}:null};
 state.pending=true;updateButtons();notice("Onderzoek starten…");
 try{const r=await api("/api/runs",body);state.busy=r.id;await openRun(r.id)}
 catch(error){notice(error.message,true)}
 finally{state.pending=false;updateButtons()}
});
function render(){
 const d=state.data,r=d.report;
 $("phase").textContent=phaseLabels[d.phase]||d.phase;
 $("run-title").textContent=r?r.question:"Onderzoek "+state.id.slice(0,8);
 $("active").hidden=!r;
 notice(d.message||(d.phase==="running"?"De engine voert openbare zoek- en bronacties uit. Je kunt later hetzelfde journaal openen.":d.phase==="interrupted"?"Het onderzoek is niet op een hervatbaar modelpauzepunt gestopt. Er worden geen acties automatisch herhaald.":d.phase==="finished"?(stopLabels[r.reason]||r.reason||"Onderzoek afgerond")+". Open vragen kunnen blijven bestaan.":d.phase==="awaiting_receipt"?"Exporteer het modelrequest of ga modelvrij verder.":"Bekijk de voorstellen. Kies zelf welke vraag wordt onderzocht."),d.phase==="interrupted"||!!d.message);
 if(!r)return;
 const metrics=$("metrics");metrics.replaceChildren();
 for(const [label,value] of [["Acties",r.actions],["Bronnen",values(r.documents).length],["Actuele gaps",r.current_gaps.length],["Modeljobs",values(r.model_jobs).length]]){const box=add(metrics,"div",null,"metric");add(box,"span",label);add(box,"strong",value)}
 renderCheckpoint(r);renderTab();
}
function renderCheckpoint(r){
 const box=$("checkpoint"),h=r.model_handoff||{};
 box.replaceChildren();box.hidden=!["awaiting_receipt","awaiting_selection"].includes(state.data.phase);
 if(box.hidden)return;
 add(box,"h3","BALLM · vervolg kiezen");
 if(h.status==="awaiting_receipt"){
  add(box,"p","Het journaal wacht op een antwoord van je gekozen model. Het request bevat geselecteerde bronpassages en gaps. Deel het alleen met een passende modelomgeving.");
  const b=add(box,"button","Download modelrequest","secondary");b.id="request-download";b.onclick=()=>download("ngbse-request.json",h.request);
  const label=add(box,"label","Importeer een receipt");label.htmlFor="receipt-file";const f=add(box,"input");f.type="file";f.accept=".json,application/json";f.id="receipt-file";
  const send=add(box,"button","Controleer receipt","secondary");send.id="submit-receipt";send.onclick=async()=>{if(!f.files[0]||f.files[0].size>600000){notice("Kies een JSON-receipt van maximaal 600 kB.",true);return}try{await mutate("receipt",{receipt:await f.files[0].text()})}catch(error){notice(error.message,true)}};
  const skip=add(box,"button","Model overslaan en verder","primary");skip.id="skip-model";skip.onclick=()=>mutate("resume",{selected:null,skip_model:true});
 }else{
  add(box,"p","Modelstatus: "+h.job_status+". Een voorstel is nog geen bewijs.");
  const consent=el("label",null,"check"),check=el("input");check.type="checkbox";check.id="approve-question";consent.append(check,document.createTextNode("Ik heb de gekozen vraag gelezen en keur verzending naar de zoekindexen goed."));box.append(consent);
  for(const cid of h.model_candidates||[]){const seed=r.seed_candidates[cid];if(!seed)continue;const item=entry(box,seed.question);line(item,"Verwacht:",seed.expected);line(item,"Tegenbewijs:",seed.counter_observation);line(item,"Aanleiding:",seed.rationale);line(item,"Herkomst:",cid,"mono");const b=add(item,"button","Onderzoek deze vraag","primary");b.classList.add("approve-model");b.disabled=true;check.addEventListener("change",()=>{b.disabled=!check.checked});b.onclick=()=>{if(check.checked)mutate("resume",{selected:cid,skip_model:false})}}
  const fallback=add(box,"button","Verder met modelvrije regels","secondary");fallback.id="continue-rules";fallback.onclick=()=>mutate("resume",{selected:null,skip_model:false});
 }
}
async function mutate(route,body){
 if(state.pending||!state.data?.report)return;state.pending=true;updateButtons();const id=state.id;
 const buttons=[...$("checkpoint").querySelectorAll("button")];buttons.forEach(b=>b.disabled=true);
 try{await api("/api/runs/"+id+"/"+route,{head:state.data.report.head,...body});await openRun(id,false)}
 catch(error){notice(error.message,true);renderCheckpoint(state.data.report)}
 finally{state.pending=false;updateButtons()}
}
function overview(view,r){
 add(view,"h3","Onderzoeksrondes","section-title");
 for(const row of values(r.rounds)){const item=entry(view,row.query);line(item,"Status:",row.status);line(item,"Acties:",row.action_count??"Nog niet afgerond");line(item,"Aanleiding:",row.approval);line(item,"Seed:",row.candidate_id,"mono");const list=details(item,"Zoekacties");for(const [id,s] of Object.entries(r.searches)){if(JSON.stringify(s.basis)!==JSON.stringify(row.basis)||s.query!==row.query)continue;line(list,s.provider+":",s.status+" · "+s.hits.length+" hits");add(list,"p",id,"mono")}}
 add(view,"h3","Vervolgonderzoek","subsection");
 if(!r.productive_followups?.length)add(view,"p","Nog geen uitgevoerde modelvrije gap-gestuurde vervolgtaak.","muted");
 for(const f of r.productive_followups||[]){const n=entry(view,f.query);line(n,"Gap:",f.gap_type);line(n,"Nieuwe inhoud:",f.new_capture_count);line(n,"Gapstatus:",f.gap_status);add(n,"p",f.limitation,"muted")}
}
function sources(view,r){
 add(view,"h3","Gevonden bronnen","section-title");
 if(!r.agenda?.length)add(view,"p","Nog geen bronkandidaten.","muted");
 for(const row of r.agenda||[]){const n=entry(view,row.url);line(n,"Status:",row.status);line(n,"Reden:",row.reason,"muted");const sid=row.admission?.source_id;if(!sid)continue;for(const [did,d] of Object.entries(r.documents||{})){if(d.source_id!==sid)continue;line(n,"Formaat:",d.format);line(n,"Omvang:",d.raw_size+" bytes");line(n,"SHA-256:",d.raw_sha256,"mono");line(n,"Extractie:",d.extractor+(d.truncated?" · afgekapt":""));const passages=Object.entries(r.passages).filter(([,p])=>p.document_id===did);const p=details(n,"Passages ("+passages.length+")");for(const [pid,quote] of passages){add(p,"p",quote.quote,"quote");add(p,"p",pid+" · "+quote.start+"–"+quote.end,"mono")}}}
}
function versions(view,r){
 add(view,"h3","Structuur en versies","section-title");const s=r.structured;
 if(!s){add(view,"p","Dit onderzoek gebruikt geen structurele vergelijking.","muted");return}
 for(const [id,profile] of Object.entries(s.profiles)){const n=entry(view,r.sources[r.documents[id].source_id].reference);line(n,"Inspectie:",profile.status);line(n,"Formaat:",profile.format);const d=details(n,"Velden en mogelijke recordsleutels");add(d,"pre",textJSON(profile),"mono")}
 for(const c of s.comparisons){const n=entry(view,"Vergelijking · "+c.changes_count+" veldverschillen");line(n,"Eerdere bron:",r.sources[r.documents[c.before_document].source_id].reference,"mono");line(n,"Latere bron:",r.sources[r.documents[c.after_document].source_id].reference,"mono");line(n,"Bereik:",c.scope);add(n,"p",c.limitations,"muted");const d=details(n,"Uitlijning en verschillen ("+c.changes.length+" getoond)");add(d,"pre",textJSON(c.alignments),"mono");for(const change of c.changes){add(d,"p",change.field,"field-label");const pair=add(d,"div",null,"version-row");for(const [label,v,locator] of [["Eerder",change.before,change.before_locator],["Later",change.after,change.after_locator]]){const x=add(pair,"div",null,"version-value");add(x,"strong",label);add(x,"pre",textJSON(v),"mono");add(x,"p",locator||"Ontbreekt","mono")}}}
 for(const link of s.unresolved_links||[]){const n=entry(view,"Onopgeloste versie");line(n,"Bron:",link.target);line(n,"Reden:",link.reason)}
}
function gaps(view,r){
 add(view,"h3","Actuele gaps","section-title");if(!r.current_gaps.length)add(view,"p","Geen gaps vastgesteld met de huidige regels. Dit bewijst geen volledigheid.","muted");
 for(const g of r.current_gaps){const n=entry(view,g.question);line(n,"Type:",g.type);line(n,"Verwacht bewijs:",g.expected);line(n,"Aanleiding:",g.rationale);line(n,"ID:",g.id,"mono")}
 add(view,"h3","Onderzoekstaken (seeds)","subsection");
 for(const [id,s] of Object.entries(r.seed_candidates)){const n=entry(view,s.question);line(n,"Herkomst:",s.origin+" · "+s.task);line(n,"Zoekopdracht:",s.query,"mono");line(n,"Tegenbewijs:",s.counter_observation);line(n,"ID:",id,"mono")}
}
function journal(view,r){
 add(view,"h3","Evidence Ledger","section-title");line(view,"Events:",r.head.count);line(view,"Laatste hash:",r.head.digest,"mono");add(view,"p","De hashketen controleert de vastgelegde geschiedenis, niet de waarheid van de bron.","muted");
 for(const e of state.data.events){const n=add(view,"div",null,"event");add(n,"strong",e.seq+" · "+e.kind);add(n,"div",e.recorded_at,"muted");add(n,"div",e.id,"mono")}
}
function renderTab(){
 const r=state.data?.report;if(!r)return;
 const view=$("view");view.replaceChildren();
 for(const b of document.querySelectorAll("[data-tab]"))b.setAttribute("aria-selected",String(b.dataset.tab===state.tab));
 ({overview,sources,versions,gaps,journal}[state.tab])(view,r);
}
for(const button of document.querySelectorAll("[data-tab]"))button.onclick=()=>{state.tab=button.dataset.tab;renderTab()};
$("export").onclick=()=>{if(state.data?.report)download("ngbse-"+state.id.slice(0,8)+".json",{report:state.data.report,events:state.data.events})};
async function boot(){const r=await refreshList(true);if(r.busy||r.runs.length)await openRun(r.busy||r.runs[0].id)}
if(hosted){
 $("host-login").hidden=false;$("local-label").textContent="Eigenaarstest op Theory7";
 $("storage-label").textContent="Privé opgeslagen op de server. Niet automatisch gepubliceerd.";
 $("footer-label").textContent="Research Studio · afgeschermde hostingproef.";
 $("providers").querySelector(".hint").textContent="Kies openbare zoekroutes. DataCite-routes delen dezelfde index; ze zijn geen onafhankelijk bewijs. Alle zoek- en bronacties tellen mee in hetzelfde budget. Gebruik bij meerdere routes een gewone onderzoeksvraag, geen indexspecifieke zoeksyntax.";
 $("ballm-settings").hidden=true;$("ballm").checked=false;
 $("actions").max=6;$("actions").value=6;$("rounds").max=2;$("hits").max=2;$("hits").value=2;
 updateButtons();
 $("host-login").addEventListener("submit",async e=>{
  e.preventDefault();if(state.pending)return;state.pending=true;updateButtons();
  token=$("owner-token").value.trim();$("owner-token").value="";
  try{await boot();$("host-login").hidden=true;notice("Toegang bevestigd. Onderzoeken wachten op de afzonderlijke serverworker.")}
  catch(error){token=null;notice(error.message,true)}
  finally{state.pending=false;updateButtons()}
 });
}else boot().catch(error=>{notice(error.message,true);$("start-button").disabled=true});
