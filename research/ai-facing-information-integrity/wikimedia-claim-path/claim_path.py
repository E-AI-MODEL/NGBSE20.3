"""Fixed same-revision citation-path pilot, not a population survey or live model test."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
from collections import defaultdict
import hashlib, json, os, re, sys, time
HERE=Path(__file__).resolve().parent
for d in ('wikimedia-live-pilot','wikimedia-batch-001','wikimedia-batch','wikimedia-source-audit'):
    sys.path.insert(0,str(HERE.parent/d))
import pilot,batch,audit
PANEL={
 'Education': (9252,1393560108,[
  ('education-68','categories of education based on the subject include','68','10.1002/sce.21213',('pmid:27812226','pmc:pmc5067621'),'how students view the boundaries between their science and religious education concerning the origins of life and the universe',('berry','billingsley'),'2016',True)]),
 'Bacteria': (9028799,1385548356,[
  ('bacteria-83','in an irregularly shaped body called the nucleoid','83','10.1002/jcb.20519',('pmid:15988757',),'the bacterial nucleoid a highly organized and dynamic structure',('thanbichler',),'2005',True),
  ('bacteria-82','in green sulfur bacteria','82','10.1529/biophysj.104.040956',('pmid:15298919','pmc:pmc1304455'),'lamellar organization of pigments in chlorosomes the light harvesting complexes of green photosynthetic bacteria',('psencik',),'2004',True),
  ('unrelated-work','in an irregularly shaped body called the nucleoid','83','10.1529/biophysj.104.040956',('pmid:15298919','pmc:pmc1304455'),'lamellar organization of pigments in chlorosomes the light harvesting complexes of green photosynthetic bacteria',('psencik',),'2004',False)])
}
VOID=set('area base br col embed hr img input link meta param source track wbr'.split())
class Node:
 def __init__(self,tag='',attrs=None): self.tag=tag;self.at=dict(attrs or []);self.children=[]
 def descendants(self):
  yield self
  for c in self.children:
   if isinstance(c,Node):yield from c.descendants()
 def text(self,exclude=False):
  if self.tag in ('script','style') or (exclude and marker(self)):return ''
  return ''.join(c if isinstance(c,str) else c.text(exclude) for c in self.children)
class Document(HTMLParser):
 def __init__(self,html):
  super().__init__(convert_charrefs=True); self.root=Node();self.stack=[self.root];self.feed(html);self.close()
 def handle_starttag(self,t,a):
  n=Node(t,a);self.stack[-1].children.append(n)
  if t not in VOID:self.stack.append(n)
 def handle_startendtag(self,t,a):
  self.stack[-1].children.append(Node(t,a))
 def handle_endtag(self,t):
  for i in range(len(self.stack)-1,0,-1):
   if self.stack[i].tag==t: del self.stack[i:];break
 def handle_data(self,d):self.stack[-1].children.append(d)
def marker(n):
 return n.tag=='sup' and ('reference' in n.at.get('class','').split() or 'mw:Extension/ref' in n.at.get('typeof','').split())
def norm(s):return pilot.normalize(s)
def contains(t,p):return audit.contains(t,p)
def frag(h,title):
 try:u=urlsplit(h)
 except ValueError:return None
 if u.scheme or u.netloc:return None
 if u.path not in ('','./'+title.replace(' ','_'),title.replace(' ','_')):return None
 return unquote(u.fragment) if u.fragment else None
def doi_or_alt(obj,c):
 leaves=list(pilot.walk(obj))
 return audit.doi_located(c[3],leaves) or any(audit.alt_located(k,leaves) for k in c[4])
def exact_work(obj,c):
 leaves=list(pilot.walk(obj))
 if doi_or_alt(obj,c):return 'explicit_identifier'
 text=norm(' '.join(leaves))
 if contains(text,c[5]) and contains(text,c[7]) and all(contains(text,a) for a in c[6]):return 'same_object_title_author_year'
 return None
def summary_payload(n):
 # Include visible text and link targets but never arbitrary HTML attributes.
 return [n.text()]+[x.at.get('href','') for x in n.descendants() if x.tag=='a']
def html_graph(html,title,c):
 root=Document(html).root; nodes=list(root.descendants());idx=defaultdict(list)
 for n in nodes:
  if n.at.get('id'):idx[n.at['id']].append(n)
 ps=[n for n in nodes if n.tag=='p' and contains(norm(n.text(True)),c[1])]
 if len(ps)!=1:return {'paragraph_matches':len(ps),'status':'unresolved_paragraph'}
 p=ps[0];marks=[n for n in p.descendants() if marker(n) and norm(n.text())==c[2]]
 targets=sorted({v for m in marks for n in m.descendants() if n.tag=='a' and (v:=frag(n.at.get('href',''),title)) and v.startswith('cite_note')})
 direct=[];indirect=[];short_links=[];all_paths=[]
 for t in targets:
  if len(idx[t])!=1:continue
  note=idx[t][0]
  if k:=exact_work(summary_payload(note),c):direct.append([t,k])
  for n in note.descendants():
   if n.tag!='a':continue
   f=frag(n.at.get('href',''),title)
   if not f or not f.startswith('CITEREF'):continue
   short_links.append(f)
   if len(idx[f])!=1:continue
   if k:=exact_work(summary_payload(idx[f][0]),c):indirect.append([t,f,k])
  all_paths.append(t)
 return {'status':'measured','paragraph_matches':len(ps),'paragraph_sha256':hashlib.sha256(norm(p.text(True)).encode()).hexdigest(),'marker_matches':len(marks),'note_ids':targets,'resolved_note_count':len(all_paths),'short_reference_links':sorted(set(short_links)),'direct_paths':direct,'indirect_paths':indirect,'specific_work_path':bool(direct or indirect)}
def parts(xs,path='sections',depth=0):
 if depth>64:raise ValueError('depth')
 if not isinstance(xs,list):return
 for i,x in enumerate(xs):
  if not isinstance(x,dict):continue
  p=f'{path}/{i}'
  yield p,x
  yield from parts(x.get('has_parts'),p+'/has_parts',depth+1)
def sc_graph(s,title,c,h):
 ps=[(p,x) for p,x in parts(s.get('sections')) if x.get('type')=='paragraph' and isinstance(x.get('value'),str) and contains(norm(x['value']),c[1])]
 selected=[(p,x) for p,x in ps]
 refs=s.get('references') or []
 assert isinstance(refs,list)
 index=defaultdict(list)
 for ref in refs:
  if isinstance(ref,dict) and isinstance(ref.get('identifier'),str):index[ref['identifier']].append(ref)
 all_content={k:s.get(k) for k in ('abstract',)+pilot.CONTENT_FIELDS}
 raw=list(pilot.walk(all_content)); units=audit.units(all_content)
 anywhere_identifier=doi_or_alt(all_content,c)
 full_title_anywhere=any(contains(norm(v),c[5]) for v in raw)
 same_unit=any(contains(u,c[5]) and contains(u,c[7]) and all(contains(u,a) for a in c[6]) for u in units)
 general={'paragraph_matches':len(ps),'paragraph_paths':[p for p,x in ps],'references_count':len(refs),'specific_identity_anywhere':anywhere_identifier or same_unit,'explicit_identifier_anywhere':anywhere_identifier,'title_anywhere':full_title_anywhere,'same_unit_title_author_year':same_unit}
 if len(ps)!=1:return general|{'status':'unresolved_paragraph'}
 p,x=ps[0];cs=x.get('citations') or [];assert isinstance(cs,list)
 wanted=[z for z in cs if isinstance(z,dict) and isinstance(z.get('identifier'),str) and z['identifier'] in h.get('note_ids',[])]
 # An equal display number is not sufficient if identifier diverges: report but do not join.
 same_label=[z for z in cs if isinstance(z,dict) and isinstance(z.get('text'),str) and norm(z['text'])==c[2]]
 resolved=[];matched=[];short_links=[]
 for z in wanted:
  i=z['identifier']
  if len(index[i])!=1:continue
  ref=index[i][0]
  # match within this reference object; do not concatenate unrelated siblings.
  if k:=exact_work(ref,c):matched.append([i,k])
  for leaf in pilot.walk(ref):
   if (f:=frag(leaf,title)) and f.startswith('CITEREF'):short_links.append(f)
  resolved.append(i)
 return general|{'status':'measured','paragraph_sha256':hashlib.sha256(norm(x['value']).encode()).hexdigest(),'paragraph_citations_count':len(cs),'same_display_label_count':len(same_label),'same_note_ids':[z['identifier'] for z in wanted],'resolved_notes':resolved,'matching_reference_paths':matched,'short_reference_links':sorted(set(short_links)),'specific_work_path':bool(matched)}
def compare(title,a,b):
 page,rev,cases=PANEL[title]
 if pilot.identity(a)!=('enwiki',page,rev) or pilot.identity(b)!=('enwiki',page,rev) or a.get('date_modified')!=b.get('date_modified') or not a.get('date_modified') or not pilot.licensed(a) or not pilot.licensed(b) or a.get('name')!=title or b.get('name')!=title:
  return {'status':'revision_or_license_mismatch'}
 rows=[]
 for c in cases:
  h=html_graph(a['article_body']['html'],title,c);s=sc_graph(b,title,c,h)
  rows.append({'case':c[0],'target_doi':c[3],'expected_html_path':c[-1],'html':h,'structured':s,'html_control_pass':h.get('specific_work_path')==c[-1] if h.get('status')=='measured' and h['resolved_note_count'] else False})
 return {'status':'same_revision','identity':['enwiki',page,rev],'revision_date':a['date_modified'],'cases':rows}
def main():
 token=os.environ.pop('WME_ACCESS_TOKEN','')
 if not token:return 2
 batch.MAX_REQUESTS=4;lim=batch.Limit(); rows=[]
 for title in PANEL:
  row={'title':title}
  try:
   a,am=batch.get(title,'articles',pilot.FIELDS+('article_body.html',),token,lim);row['article']=am
   if a is None:row['status']='article_unavailable'
   else:
    b,bm=batch.get(title,'structured-contents',pilot.FIELDS+pilot.CONTENT_FIELDS,token,lim);row['structured']=bm
    if b is None:row['status']='structured_unavailable'
    else:row.update(compare(title,a,b))
  except batch.Halted:row['status']='halted'
  except Exception:row['status']='comparison_unavailable'
  rows.append(row);print('NGBSE_WME_CLAIM_ROW '+json.dumps(row,separators=(',',':'),ensure_ascii=True),flush=True)
 result={'format':'ngbse-wme-claim-path-v1','requests':lim.count,'stop':lim.stop.is_set(),'rows':len(rows),'eligible':sum(r['status']=='same_revision' for r in rows),'controls_pass':sum(c['html_control_pass'] for r in rows for c in r.get('cases',[]))}
 print('NGBSE_WME_CLAIM_SUMMARY '+json.dumps(result,separators=(',',':')),flush=True)
 return 0 if result['eligible']==2 and result['controls_pass']==4 and not lim.stop.is_set() else 3
if __name__=='__main__':raise SystemExit(main())
