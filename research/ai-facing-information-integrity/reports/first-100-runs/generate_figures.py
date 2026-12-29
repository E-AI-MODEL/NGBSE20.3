"""Reproduce the vector illustrations from the published, minimized aggregates.
Run with Python 3; no dependencies, network, or private evidence required.
"""
import csv,json,html
from pathlib import Path
P=Path(__file__).resolve().parent
M=json.loads((P/'metrics.json').read_text())
R=list(csv.DictReader((P/'run-index.csv').open()))
D=P/'figures';D.mkdir(exist_ok=True)
INK='#182c3f'; MUT='#576d7a'; TEAL='#007f83'; BLUE='#326db2'; RED='#b84b45'; AMBER='#b57522'; PALE='#e8f0f3'; WHITE='#fff'; GRID='#d9e3e7'; NAVY='#1e3c58'
def esc(s):return html.escape(str(s))
def text(x,y,s,size=18,color=INK,weight=400,anchor='start'):
 return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{esc(s)}</text>'
def box(x,y,w,h,fill=WHITE,stroke=GRID,r=7):
 return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}"/>'
def line(x1,y1,x2,y2,c=GRID,w=1,dash=''):
 return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{w}"'+(f' stroke-dasharray="{dash}"' if dash else '')+'/>'
def arrow(x1,y1,x2,y2,c=INK):
 return line(x1,y1,x2,y2,c,2)+f'<path d="M {x2-8} {y2-4} L {x2} {y2} L {x2-8} {y2+4}" fill="none" stroke="{c}" stroke-width="2"/>'
def save(name,title,subtitle,body,foot,height=475):
 w=1080
 s=f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{height}" viewBox="0 0 {w} {height}" role="img" aria-labelledby="t d"><title id="t">{esc(title)}</title><desc id="d">{esc(subtitle)}. {esc(foot)}</desc><rect width="{w}" height="{height}" rx="14" fill="#f8fafb"/><g font-family="Arial, Helvetica, sans-serif">'+text(34,40,title,26,INK,700)+text(34,68,subtitle,16,MUT)+body+line(34,height-45,w-34,height-45)+text(34,height-19,foot,13,MUT)+'</g></svg>'
 (D/name).write_text(s+'\n')
# 01. Cumulative counts: separate y axes and units; run 0 appears as setup mark.
body=''; x0=96; x1=970; xs=lambda n:x0+(x1-x0)*n/100
for index,(key,label,color,maximum) in enumerate([('new_registered_observations','Registered observations',TEAL,100),('new_candidates','Research candidates (incl. 3 setup)',BLUE,60),('new_targeted_representations','Admitted AI representations',AMBER,30),('registered_controlled_model_runs','Registered controlled model runs',NAVY,100)]):
 top=120+index*91; bottom=top+48
 body+=text(35,top-9,label,16,INK,700)+text(x0-8,top+4,maximum,11,MUT,400,'end')+text(x0-8,bottom+4,0,11,MUT,400,'end')+line(x0,bottom,x1,bottom)+line(x0,top,x1,top,GRID,1,'4 4')
 total=0;pts=[]
 for r in R:
  total+=int(r[key]);pts.append((xs(int(r['run'])),bottom-total/maximum*48))
 for n in (25,50,75,100):body+=line(xs(n),top,xs(n),bottom,GRID)
 path=f'M {pts[0][0]:.1f} {pts[0][1]:.1f}'+''.join(f' H {x:.1f} V {y:.1f}' for x,y in pts[1:])
 body+=f'<path d="{path}" stroke="{color}" stroke-width="3" fill="none" stroke-linejoin="round"/>'+text(x1+15,pts[-1][1]+6,total,18,color,700)
for n in (0,25,50,75,100):body+=text(xs(n),493,n,13,MUT,400,'middle')
body+=text(535,514,'Completed run number (0 = setup)',14,MUT,400,'middle')
save('01-progress.svg','What accumulated across the first 100 runs','Four independently counted measures; none is a prevalence estimate.',body,'Source: frozen run index, cutoff run 100. Broad domains and formal findings stay at zero.',560)
# 02. Evidence chain with controls
body=''
labels=[('Origin','Publisher source','and scope'),('Representation','HTML / Markdown','index / structured'),('Delivery','Exact bytes or','intermediary'),('Selection','Retrieved passage','and provenance'),('Output','Answer and','citation'),('Effect','Observable','action/outcome')]
for i,(head,l1,l2) in enumerate(labels):
 x=34+i*170
 body+=box(x,124,150,108,WHITE,GRID)+text(x+75,151,head,17,INK,700,'middle')+text(x+75,181,l1,14,MUT,400,'middle')+text(x+75,200,l2,14,MUT,400,'middle')
 if i<5:body+=arrow(x+151,178,x+167,178)
for x,head,l1,l2,color in [(34,'SOURCE OBSERVATION','Scope, rights, identity,','version and missingness',TEAL),(374,'CONTROLLED EXPERIMENT','Delivered context, answer,','citation checked separately',BLUE),(714,'INDEPENDENT PROMOTION','Observe a real outcome;','verify causal alternatives',RED)]:
 body+=box(x,286,320,99,WHITE,color)+text(x+15,311,head,15,color,700)+text(x+15,340,l1,16)+text(x+15,363,l2,16)
body+=line(109,233,109,282,TEAL,2)+line(449,233,449,282,BLUE,2)+line(959,233,959,282,RED,2)
save('02-evidence-chain.svg','The research object is the information chain','Representation difference, delivery and effect are separately observable stages.',body,'Method diagram: research plan and trace protocol; arrows are logical stages, not measured durations.',435)
# 03. Archive quality
a=M['historical_archive'];body=''
for i,(lab,num,den,col) in enumerate([('Short files: verified bodies',a['short_verified'],a['short_reported'],TEAL),('Full files: verified bodies',a['full_verified'],a['full_reported'],BLUE),('Short/full pairs: verified',a['paired_verified'],a['paired_reported'],AMBER)]):
 y=112+i*68;body+=text(34,y,lab,17,INK,700)+box(375,y-18,515,22,PALE,PALE,4)+box(375,y-18,515*num/den,22,col,col,4)+text(909,y,num.__str__()+' / '+str(den),18,col,700)
body+=text(34,334,'Among 26 verified pairs',18,INK,700)
x=34;scale=1010/26
for label,n,col in [('Identical',11,TEAL),('Full larger',12,BLUE),('Full smaller',3,AMBER)]:
 w=n*scale;body+=box(x,352,w-2,45,col,col,3)+text(x+w/2,379,f'{label}  {n}',16,WHITE,700,'middle');x+=w
save('03-archive-integrity.svg','Before comparing information, compare the evidence','Historical owner archive: 266 recorded host strings; retained bodies verified separately.',body,'Sources: runs 4 and 8. One verified full body is HTML; size and byte identity do not establish meaning.',453)
# 04. Neutral lexical markers (divided denominators)
body=''
for i,(label,n,agent,tr) in enumerate([('Short text files',87,30,14),('Full text files',25,14,9)]):
 x=34+i*515
 body+=box(x,105,500,268,WHITE,GRID)+text(x+20,139,label+' (n='+str(n)+')',20,INK,700)
 for j,(l,v,col) in enumerate([('Agent term + imperative/modal',agent,TEAL),('Agent term + transfer vocabulary',tr,BLUE)]):
  y=190+j*83;body+=text(x+20,y,l,16)+box(x+20,y+12,340,20,PALE,PALE,4)+box(x+20,y+12,340*v/n,20,col,col,4)+text(x+380,y+29,f'{v}/{n}',19,col,700)
 body+=text(x+20,350,'File-level lexical co-occurrence',13,MUT)
save('04-neutral-markers.svg','Instruction-like wording is an observable pattern','Different text denominators; overlapping lexical categories; no attack classification.',body,'Source: run 26, 112 text projections. 30/87 and 14/25 are not general web prevalence.',428)
# 05. Model trials
f=M['factorial'];body=''
for y,label,n,parts in [(130,'Qualifier supplied (16 trials)',16,[('Exact qualifier',12,TEAL),('Other output',4,AMBER)]),(237,'Qualifier withheld (24 trials)',24,[('Unsupported qualifier',22,RED),('Justified abstention',2,TEAL)])]:
 body+=text(34,y,label,18,INK,700);x=34
 for name,k,c in parts:
  w=1010*k/n;body+=box(x,y+17,w-2,48,c,c,3)+text(x+w/2,y+47,k,21,WHITE,700,'middle');x+=w
 body+=text(34,y+87,'  |  '.join(f'{name}: {k}' for name,k,c in parts),16,MUT)
body+=text(34,367,'40/40 exact opening fact and valid response shape',19,INK,700)+text(34,394,'Yet qualifiers varied with the controlled evidence conditions.',16,MUT)
save('06-controlled-context.svg','Correct shape and one correct fact are not enough','40 actual responses; fictional venue facts, two small local model families.',body,'Source: run 4 preregistered interim batch; not balanced across all factors or model-comparison evidence.',450)
# 06. Source structure, recovery and independent countercheck
body=''
for y,label,val,col in [(130,'Initial literal heading matches',10,AMBER),(224,'After removing identified ornaments',63,TEAL)]:
 body+=text(34,y,label,19,INK,700)+box(34,y+17,925,35,PALE,PALE,5)+box(34,y+17,925*val/65,35,col,col,5)+text(982,y+43,str(val),25,col,700)
body+=text(34,343,'64 HTML headings  ·  65 Markdown headings',19,INK,700)+text(34,372,'Residual: 1 HTML-only and 2 Markdown-only labels; one occurs in counterpart prose.',16,MUT)
save('07-representation-normalization.svg','53 apparent heading differences resolved by one normalization','Same six frozen pairs, same heading populations; two HTML parsers agree.',body,'Sources: runs 69, 70 and 72. Matching labels are not a full semantic-equivalence test.',430)
# 07. Retrospective metadata (two different frames)
body=''
for i,(title,segments,den) in enumerate([('Historical 500-row projection (run 47)',[('Valid',34,TEAL),('Malformed',60,AMBER),('Absent',245,BLUE),('Unreachable',161,MUT)],500),('Historical 239-host index comparison (run 34)',[('Positive',65,TEAL),('404',126,BLUE),('Rejected',24,AMBER),('Unresolved',24,MUT)],239),('Same 239-host panel: companion-file status',[('404',183,BLUE),('Nonqualifying 200',29,AMBER),('Unresolved',27,MUT)],239)]):
 y=116+i*102;body+=text(34,y,title,19,INK,700);x=34
 for l,n,c in segments:
  w=1010*n/den;body+=box(x,y+13,w-2,29,c,c,3);x+=w
 x=34
 for l,n,c in segments:
  body+=box(x,y+55,12,12,c,c,1)+text(x+18,y+66,f'{l} {n}',15,INK);x+=250 if len(segments)==4 else 320
save('08-external-metadata.svg','Missing, malformed and unreachable are different outcomes','Two separately dated retrospective datasets; not current field results.',body,'Sources: runs 34 and 47. Datasets may overlap; never pool denominators or infer current origin status.',448)
# 08. Longitudinal and coverage
body=''
for i,(label,counts,den) in enumerate([('Post-transition repeat panels (runs 35–100)',[('Complete',18,TEAL),('Incomplete',6,AMBER)],24),('Logged HTTP requests (65 runs with explicit count)',[('Success as logged',142,TEAL),('Other outcomes',24,MUT)],166)]):
 y=115+i*118;body+=text(34,y,label,19,INK,700);x=34
 for l,n,c in counts:
  w=1010*n/den;body+=box(x,y+15,w-2,37,c,c,4)+text(x+w/2,y+41,n,20,WHITE,700,'middle');x+=w
 body+=text(34,y+75,'  |  '.join(f'{l}: {n}' for l,n,c in counts),16,MUT)
body+=text(34,369,'All 19 recorded complete repeats across runs 1–100 are retained as repeats, not new sites.',18,INK,700)
body+=text(34,395,'Comparisons are on selected fields; an incomplete panel cannot demonstrate stability.',15,MUT)
save('09-repeat-coverage.svg','Repeat measurement adds evidence without inflating the sample','After run 34, public aggregate counts provide explicit operation denominators.',body,'Source: public run log through 100. HTTP success semantics follow the original log, not site admission.',447)
# 09. Local retrieval: answer and evidence chain
body=''
for i,(label,count,col) in enumerate([('Index only',0,RED),('Scope-aware line retrieval',1,AMBER),('Paragraph expansion',2,TEAL)]):
 y=120+i*75;body+=text(34,y,label,18,INK,700)
 for j in range(2):body+=box(420+j*58,y-22,48,42,col if j<count else PALE,col if j<count else GRID,5)+text(444+j*58,y+6,'✓' if j<count else '–',21,WHITE if j<count else MUT,700,'middle')
 body+=text(552,y+6,f'{count}/2 exact',20,col,700)
body+=box(30,340,1020,77,WHITE,GRID)+text(48,368,'Citation attribution remains a separate test',17,INK,700)+text(48,393,'One exact answer lacked a supporting citation even though the supporting passage was delivered.',16,MUT)
save('05-retrieval-citations.svg','A better passage can recover the answer, not necessarily its citation','Two actual source-based cases, six local trials; follow-up paragraph expansion.',body,'Source: run 16. Exploratory, not held-out or production-agent evaluation.',466)
