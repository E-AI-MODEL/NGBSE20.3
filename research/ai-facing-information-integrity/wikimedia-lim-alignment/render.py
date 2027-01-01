"""Verify reviewed source binding, run released LIM and produce two distinct goal scores."""
import argparse, hashlib, html, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
LIM='6052c1a7642808a3f078ffaf957fdb6d2a1785ae'
RESEARCH='research/ai-facing-information-integrity'
HERE=Path(__file__).resolve().parent

def sha(b): return hashlib.sha256(b).hexdigest()
def git(repo,*args): return subprocess.check_output(['git','-C',str(repo),*args],stderr=subprocess.PIPE)

def check_source(observation,repo=None,source_input=None):
    cached=json.loads(source_input.read_text()) if source_input else None
    for p,want in observation['sources'].items():
        if cached is not None:
            record=cached[p]; assert record['sha']==want['git_blob_sha1']; b=record['content'].encode()
        else:
            b=git(repo,'show',f"{observation['source_commit']}:{RESEARCH}/{p}")
        assert sha(b)==want['sha256'], f'source SHA256 mismatch: {p}'
        assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==want['git_blob_sha1'], f'Git blob mismatch: {p}'


def execute(lim,observation):
    verify_version=git(lim,'rev-parse','HEAD').decode().strip()
    assert verify_version==LIM and not git(lim,'status','--porcelain','--untracked-files=no').strip(), 'LIM release checkout mismatch'
    results={}
    for key in ('focus','evidence'):
        with tempfile.TemporaryDirectory(prefix='wikimedia-lim-') as name:
            root=Path(name)
            for f in ('lim.json',key+'-goals.json','observation.json'): shutil.copyfile(HERE/f,root/f)
            env=dict(os.environ,PYTHONPATH=str(lim))
            def cli(*args):
                out=subprocess.check_output([sys.executable,'-m','eai_lim','project',*args],cwd=root,env=env,text=True)
                return json.loads(out)
            cap=cli('capture','--config','lim.json'); rep=cli('report','--config','lim.json','--goals',key+'-goals.json')
            verified=cli('verify','--config','lim.json','--goals',key+'-goals.json')
            raw=(root/'.lim/report/report.json').read_bytes(); a=json.loads(raw)['alignment']
            assert verified['verified_batches']==1 and verified['replayed_records']==1 and verified['alignment']==a['status']==rep['alignment']
            results[key]={'required':a['required'],'status':a['status'],'goal_sha256':a['goal_sha256'],'verified_batches':verified['verified_batches'],'replayed_records':verified['replayed_records'],'criteria':[{k:c[k] for k in ('id','label','state','observed','expected')} for c in a['criteria']]}
    return results

def badge(label,result):
    r=result['required']; n=sum(r.values()); value=f"{r['met']}/{n}"+('?' if r['unknown'] else '')
    title=html.escape(f"LIM {label}: {r['met']} met, {r['not_met']} unmet, {r['unknown']} unknown")
    lw=36+7*len(label); w=lw+36; color='#246e65' if r['met']==n else '#946825' if r['not_met'] else '#586d83'
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="18" viewBox="0 0 {w} 18" role="img" aria-labelledby="title"><title id="title">{title}</title><rect width="{w}" height="18" rx="3" fill="{color}"/><path fill="#455261" d="M3 0H{lw}V18H3Q0 18 0 15V3Q0 0 3 0Z"/><g fill="#fff" font-family="Verdana,DejaVu Sans,sans-serif" font-size="11" text-anchor="middle"><text x="{lw/2}" y="13">LIM {label}</text><text x="{lw+18}" y="13">{value}</text></g></svg>\n'

def main():
    p=argparse.ArgumentParser();p.add_argument('--lim',type=Path,required=True);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--repo',type=Path);g.add_argument('--source-input',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    observation=json.loads((HERE/'observation.json').read_text());check_source(observation,a.repo,a.source_input)
    results=execute(a.lim.resolve(),observation);second=execute(a.lim.resolve(),observation);assert results==second,'LIM normalized replay mismatch'
    out=a.out;out.mkdir(parents=True,exist_ok=True)
    doc={'schema':'ngbse-wikimedia-lim-v1','source_commit':observation['source_commit'],'source_bindings':len(observation['sources']),'observation_sha256':sha((HERE/'observation.json').read_bytes()),'lim_release':'v0.7.0','lim_commit':LIM,'normalized_independent_replay_equal':True,'focus':results['focus'],'evidence':results['evidence'],'unmeasured':observation['unmeasured']}
    (out/'CURRENT.json').write_text(json.dumps(doc,indent=2,sort_keys=True)+'\n')
    for key in ('focus','evidence'):(out/(key+'-badge.svg')).write_text(badge(key,results[key]))
    lines=['# Wikimedia representation integrity · research alignment','','![Focus](focus-badge.svg)  ![Evidence readiness](evidence-badge.svg)','','**Separate assessments of the declared research scope and completed evidence gates. Neither is a score of publisher integrity or research success.**','']
    for key in ('focus','evidence'):
        r=results[key]['required'];lines += [f"## {key.title()}: {r['met']}/{sum(r.values())} met",'', '| Criterion | Result | Recorded |','|---|---|---:|']
        for c in results[key]['criteria']:lines.append(f"| {c['label']} | {c['state']} | {c['observed']} |")
        lines.append('')
    lines += ['## Evidence basis','']+[f"- **{k}:** {v}" for k,v in observation['basis'].items()]
    lines += ['',f"[Exact research snapshot](https://github.com/E-AI-MODEL/NGBSE20.3/tree/{observation['source_commit']}/{RESEARCH}) · [LIM v0.7.0](https://github.com/E-AI-MODEL/lim/releases/tag/v0.7.0).",'', 'LIM captured and verified each declared typed projection and repeated the normalized result in an independent clean ledger. The public source blobs were separately hash-checked. Reviewed input fields are not an automatic proof of empirical truth. Population prevalence and production AI-answer effects remain unknown. The earlier R170/R171 monitor remains historical and unmodified. No numbered run or registered observation has been added.','']
    (out/'CURRENT.md').write_text('\n'.join(lines));print(json.dumps({k:v['required'] for k,v in results.items()},sort_keys=True))
if __name__=='__main__':main()
