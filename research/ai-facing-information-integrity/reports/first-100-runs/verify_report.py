"""Verify the minimized report against its public evidence cutoff.
Usage: python verify_report.py [path-to-NGBSE20.3-checkout]
Without a checkout only the report-local integrity checks run.
"""
import csv,json,hashlib,subprocess,re,sys,collections,xml.etree.ElementTree as ET
from pathlib import Path
p=Path(__file__).resolve().parent
metrics=json.loads((p/'metrics.json').read_text())
rows=list(csv.DictReader((p/'run-index.csv').open()))
assert [int(r['run']) for r in rows]==list(range(101))
for key,value in metrics['totals'].items():
 assert sum(int(r[key]) for r in rows)==value,(key,value)
for group in metrics['periods']:
 a,b=group['start'],group['end']
 for k,v in group.items():
  if k not in ('start','end'):assert sum(int(r[k]) for r in rows[a:b+1])==v
for k,v in metrics['later_logged_requests'].items():
 assert sum(int(r[k]) for r in rows if r[k])==v['sum']
 assert sum(bool(r[k]) for r in rows)==v['rows_with_explicit_value']
assert metrics['legacy_observations']+metrics['later_observations']==metrics['totals']['new_registered_observations']
assert metrics['factorial_registered']+metrics['publisher_content_runs']==metrics['totals']['registered_controlled_model_runs']
assert metrics['full_validation']['passed']+metrics['full_validation']['skipped']==metrics['full_validation']['total']
assert metrics['last_targeted_validation']['passed']+metrics['last_targeted_validation']['skipped']==metrics['last_targeted_validation']['total']
assert sum(metrics['historical_500'].values())==500
assert all(sum(metrics['historical_239'][k].values())==239 for k in ('llms','agents'))
figs=sorted((p/'figures').glob('*.svg'));assert len(figs)==9
before={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in figs}
subprocess.run([sys.executable,str(p/'generate_figures.py')],check=True)
assert before=={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in figs}
for f in figs:
 root=ET.parse(f).getroot()
 assert root.tag=='{http://www.w3.org/2000/svg}svg'
 assert root.find('{http://www.w3.org/2000/svg}title') is not None
 assert root.find('{http://www.w3.org/2000/svg}desc') is not None
 assert all(not e.tag.endswith(('script','foreignObject','image','a')) for e in root.iter())
report=(p/'README.md').read_text()
assert len(re.findall(r'!\[[^]]+\]\(figures/[^)]+\)',report))==9
assert len(re.findall(r'^\| (?:\[)?\d+(?:\])?',(p/'RUN_GUIDE.md').read_text(),re.M))==101
# Only safe aggregate files, no private paths or storage locators.
for f in p.rglob('*'):
 if f.is_file() and f.suffix in ('.md','.json','.csv','.svg'):
  assert not re.search(r'libfile_[a-z0-9]+|file_0000[a-z0-9]+|https://chatgpt\.com/api/library/|/workspace/scratch/',f.read_text()),f
print('Report-local checks passed: 101 ordered rows, all totals and groups, nine deterministic valid SVGs, 101 guide rows.')
if len(sys.argv)>1:
 checkout=Path(sys.argv[1]);gitpath='research/ai-facing-information-integrity/'
 read=lambda f:subprocess.check_output(['git','-C',str(checkout),'show',metrics['cutoff_commit']+':'+gitpath+f])
 for f,h in metrics['sources'].items():assert hashlib.sha256(read(f)).hexdigest()==h,f
 legacy={x['run']:x for x in map(json.loads,read('RUN_LOG.jsonl').splitlines())}
 public={x['run']:x for x in map(json.loads,read('PUBLIC_RUN_LOG.jsonl').splitlines())}
 obs=collections.Counter(x['run'] for x in map(json.loads,read('OBSERVATIONS.jsonl').splitlines()))
 assert list(legacy)==list(range(34)) and list(public)==list(range(34,101))
 for row in rows:
  n=int(row['run']);r=legacy[n] if n<34 else public[n]
  for a,b in [('new_broad_domains','new_domains'),('new_targeted_hosts','new_targeted_domains'),('new_targeted_representations','new_representations'),('new_candidates','new_candidates'),('registered_controlled_model_runs','trace_model_runs'),('new_formal_findings','confirmed_findings'),('complete_repeat_panels','complete_longitudinal_repeats')]:
   assert int(row[a])==r.get(b,0),(n,a,b)
  assert int(row['new_registered_observations'])==(obs[n] if n<=34 else r.get('new_verified_observations',0))
  for a,b in [('logged_http_requests','http_requests'),('logged_successful_http_receipts','successful_http_receipts'),('logged_attempted_repeat_panels','attempted_repeat_panels'),('logged_current_publisher_attempts','attempted_current_publishers'),('logged_archived_comparisons','archived_comparisons')]:
   assert (int(row[a]) if row[a] else None)==(public.get(n,{}).get(b))
 state=json.loads(read('state.json'))
 assert state['run_number']==100 and state['active_run'] is None
 assert state['targeted']['new_domains_processed']==metrics['totals']['new_targeted_hosts']
 assert state['targeted']['new_usable_representations']==metrics['totals']['new_targeted_representations']
 assert state['verified_observations']['total']==metrics['totals']['new_registered_observations']
 assert state['research_candidates']==metrics['totals']['new_candidates']
 assert state['controlled_model_runs']==metrics['totals']['registered_controlled_model_runs']
 assert state['confirmed_findings']==metrics['totals']['new_formal_findings']
 # Validate all intra-repository relative links at their evidence location.
 files=set(subprocess.check_output(['git','-C',str(checkout),'ls-tree','-r','--name-only',metrics['cutoff_commit']]).decode().splitlines())
 for f in p.glob('*.md'):
  for u in re.findall(r'\]\(([^)]+)\)',f.read_text()):
   if u.startswith(('https://','http://','#')):continue
   if u.startswith('../../'):assert gitpath+u[6:] in files,(f,u)
   else:assert (p/u).exists(),(f,u)
 print('Pinned public checks passed: six source-file SHA-256 values, historical and public log rows, state totals, and relative links.')
