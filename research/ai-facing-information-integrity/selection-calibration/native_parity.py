"""Run actual native Python ranking on a deterministic small subset of the pinned corpus."""
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from ngbse.document_contract import ranked_ranges
p=Path(sys.argv[1]);raw=p.read_bytes();assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()=='c6fa1a89a12c90b7fbfa8f6fb437cfff27af41ca'
d=json.loads(raw);a=d['data'][0];t='';ps=[]
for x in a['paragraphs']:ps.append((x,len(t)));t+=x['context']+'\n\n'
count={k:0 for k in (1,3,5,10)};total=0;questions=0
for x,o in ps:
 for q in x['qas'][:2]:
  questions+=1
  if q['is_impossible']:continue
  total+=1; gold=[]
  for v in q['answers']:
   s=v['answer_start'];e=s+len(v['text']);assert x['context'][s:e]==v['text'];gold.append((o+s,o+e))
  for k in count:
   hits=ranked_ranges(t,q['question'],k);count[k]+=any(a<=s and e<=b for a,b in hits for s,e in gold)
assert questions==78 and total==68 and count=={1:43,3:56,5:63,10:65}
print(json.dumps({'questions':questions,'answerable':total,'native_python_exact_ranked_ranges':count,'matches_recorded_js_subset':True}))
