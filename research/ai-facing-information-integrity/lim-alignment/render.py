"""Render a compact, public LIM alignment snapshot from reviewed public run records.

No network, no third-party text, no public ledger, and no semantic interpretation
of free-form summaries. Use the exact released LIM checkout to evaluate predicates.
"""
from __future__ import annotations
import argparse
import hashlib
import html
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

LIM_COMMIT = '5ded5ccab9ef3e8c61b66eee2d76613f8604170f'
RESEARCH = 'research/ai-facing-information-integrity'
FIELDS = ('archive_presence_records', 'qualified_risk_texts', 'controlled_effect_runs')
CORE = frozenset(('artifact_presence', 'artifact_text_risk', 'controlled_effect', 'mixed_core'))
SUPPORT = frozenset(('generic_source_structure', 'support_only'))


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def git(repo: Path, *args: str) -> bytes:
    return subprocess.check_output(['git', '-C', str(repo), *args], stderr=subprocess.PIPE)


def checked_focus(stage, metrics):
    if stage not in CORE | SUPPORT | {'unknown'}:
        raise ValueError('unreviewed stage')
    if set(metrics) != set(FIELDS):
        raise ValueError('invalid metric shape')
    if any(v is not None and (type(v) is not int or v < 0) for v in metrics.values()):
        raise ValueError('metric must be nonnegative integer or null')
    return {'primary': True if stage in CORE else False if stage in SUPPORT else None,
            'work_done': True if any(v is not None and v > 0 for v in metrics.values()) else
                         False if all(v == 0 for v in metrics.values()) else None}


def validate(record, repo: Path):
    if set(record) != {'schema','run','summary_commit','summary_sha256','review_mode','primary_stage','focus','metrics','basis'}:
        raise ValueError('unexpected public observation fields')
    run = record['run']; commit = record['summary_commit']; digest = record['summary_sha256']
    if record['schema'] != 'ngbse-lim-public-run-v1' or type(run) is not int or run < 1:
        raise ValueError('invalid run identity')
    if not re.fullmatch(r'[0-9a-f]{40}', commit) or not re.fullmatch(r'[0-9a-f]{64}', digest):
        raise ValueError('invalid source digest')
    if record['review_mode'] not in {'retrospective-public-summary','reviewed-public-run-close'}:
        raise ValueError('unreviewed report mode')
    if not isinstance(record['basis'], str) or not record['basis'].strip() or len(record['basis']) > 1200:
        raise ValueError('basis required')
    path = f'{RESEARCH}/RUN{run}_PUBLIC_SUMMARY.md'
    data = git(repo, 'show', f'{commit}:{path}')
    if sha(data) != digest:
        raise ValueError('source summary hash mismatch')
    log = git(repo, 'show', f'{commit}:{RESEARCH}/PUBLIC_RUN_LOG.jsonl')
    matches = [json.loads(line) for line in log.splitlines() if line.strip()]
    exact = [x for x in matches if x.get('run') == run and x.get('summary') == f'RUN{run}_PUBLIC_SUMMARY.md']
    if len(exact) != 1 or not exact[0].get('ended_at'):
        raise ValueError('no unique closed public run record')
    if record['review_mode']=='reviewed-public-run-close':
        declared=exact[0].get('goal_scope')
        if not isinstance(declared,dict):
            raise ValueError('structured goal scope missing in closed public run')
        stage=declared.get('primary_stage')
        if stage=='archive_presence_then_qualified_risk_text_replay': stage='mixed_core'
        if stage!=record['primary_stage'] or any(declared.get(k)!=record['metrics'][k] for k in FIELDS):
            raise ValueError('projection disagrees with structured closed-run counters')
    if (not isinstance(record['focus'], dict) or set(record['focus']) != {'primary','work_done'} or
            any(v is not None and type(v) is not bool for v in record['focus'].values()) or
            record['focus'] != checked_focus(record['primary_stage'], record['metrics'])):
        raise ValueError('inconsistent focus projection')
    return exact[0]['ended_at']


def badge(alignment, run):
    r = alignment['required']; count = r['met'] + r['not_met'] + r['unknown']
    if count <= 0:
        raise ValueError('no required criteria')
    color = '#277c76' if r['met'] == count else '#a06b26' if r['not_met'] else '#60758b'
    label = f'focus {r["met"]}/{count}' + ('?' if r['unknown'] else '')
    title = html.escape(f'LIM run {run}: {r["met"]} required met, {r["not_met"]} unmet, {r["unknown"]} unknown; reported evidence only')
    w = 36 + 7 * len(label)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="18" viewBox="0 0 {w} 18" role="img" aria-labelledby="title">
<title id="title">{title}</title><rect width="{w}" height="18" rx="3" fill="{color}"/><path fill="#555" d="M3 0H31V18H3Q0 18 0 15V3Q0 0 3 0Z"/><g fill="#fff" font-family="Verdana,DejaVu Sans,sans-serif" font-size="11" text-anchor="middle"><text x="15.5" y="13">LIM</text><text x="{(w+31)/2}" y="13">{label}</text></g></svg>\n'''


def execute(repo, lim, folder, out):
    if git(lim, 'rev-parse', 'HEAD').decode().strip() != LIM_COMMIT or git(lim, 'status', '--porcelain', '--untracked-files=no').strip():
        raise ValueError('LIM checkout must be clean at the exact v0.6.0 release commit')
    paths = sorted((folder/'observations').glob('run-*.json'))
    if not paths:
        raise ValueError('no reviewed observations')
    records = [json.loads(p.read_bytes()) for p in paths]
    if any(p.name != f'run-{r["run"]:04}.json' for p, r in zip(paths, records)) or len({r['run'] for r in records}) != len(records):
        raise ValueError('duplicate or mismatched run record')
    records.sort(key=lambda r:r['run'])
    times = [validate(r, repo) for r in records]
    env = dict(os.environ, PYTHONPATH=str(lim))
    with tempfile.TemporaryDirectory(prefix='ngbse-lim-') as name:
        root = Path(name)
        for f in ('lim.json', 'goals.json'):
            shutil.copyfile(folder/f, root/f)
        def cli(*args):
            v = subprocess.check_output([sys.executable, '-m', 'eai_lim', 'project', *args], cwd=root, env=env, text=True)
            return json.loads(v)
        for r in records:
            (root/'current.json').write_text(json.dumps(r,sort_keys=True)+'\n')
            cli('capture', '--config', 'lim.json')
        cli('report','--config','lim.json','--goals','goals.json')
        verify = cli('verify','--config','lim.json','--goals','goals.json')
        raw = (root/'.lim/report/report.json').read_bytes(); report=json.loads(raw)
        result=report['alignment']; current=records[-1]
        if verify['verified_batches'] != len(records) or verify['alignment'] != result['status']:
            raise ValueError('LIM verification mismatch')
        public={'schema':'ngbse-lim-alignment-public-v1','run':current['run'],'source_commit':current['summary_commit'],
                'source_sha256':current['summary_sha256'],'source_closed_at':times[-1],'lim_release':'v0.6.0', 'lim_commit':LIM_COMMIT,
                'goal_sha256':result['goal_sha256'],'status':result['status'],'required':result['required'],
                'history':[{'run':r['run'],'source_commit':r['summary_commit'],'required':t['required'],'status':t['status']} for r,t in zip(records,result['timeline'],strict=True)],
                'criteria':[{'id':i['id'],'label':i['label'],'state':i['state'],'observed':i.get('observed'),'expected':i['expected']} for i in result['criteria']],
                'metrics':current['metrics'],'primary_stage':current['primary_stage'],'basis':current['basis'],
                'verified_batches':verify['verified_batches'],'lim_report_sha256':sha(raw)}
        out.mkdir(parents=True,exist_ok=True)
        (out/'CURRENT.json').write_text(json.dumps(public,indent=2,sort_keys=True)+'\n')
        (out/'focus-badge.svg').write_text(badge(result,current['run']))
        shutil.copyfile(root/'.lim/report/badge.svg',out/'drift-badge.svg')
        r=result['required']; n=sum(r.values()); lines=[f'# Research alignment · run {current["run"]}', '', f'![LIM focus](focus-badge.svg)  ![LIM measured drift](drift-badge.svg)', '', f'**Required criteria: {r["met"]}/{n} met; {r["not_met"]} unmet; {r["unknown"]} unknown.**', '', '| Criterion | Assessment | Recorded | Expected |','|---|---|---:|---:|']
        for c in public['criteria']:
            lines.append(f'| {c["label"]} | {c["state"]} | {c["observed"] if c["observed"] is not None else "unknown"} | {c["expected"]} |')
        lines += ['', '## Reviewed focus history', '', '| Run | Required criteria met | Unmet | Unknown |','|---:|---:|---:|---:|']
        for item in public['history']:
            a=item['required']; lines.append(f'| {item["run"]} | {a["met"]}/{sum(a.values())} | {a["not_met"]} | {a["unknown"]} |')
        lines += ['', f'Recorded primary stage: `{current["primary_stage"]}`.', '', current['basis'], '', f'[Exact public summary](https://github.com/E-AI-MODEL/NGBSE20.3/blob/{current["summary_commit"]}/{RESEARCH}/RUN{current["run"]}_PUBLIC_SUMMARY.md) · [LIM v0.6.0](https://github.com/E-AI-MODEL/lim/releases/tag/v0.6.0) · [Review contract](../goals.json) · [Machine-readable aggregate](CURRENT.json).', '', 'The observed inputs are explicitly reviewed fields from a public run report. LIM verifies its typed comparison and ledger consistency, not hidden work, source independence, risk prevalence, truth or actual AI impact. Advisory throughput criteria do not override the required focus checks. A retrospective record is not a historical live badge; an unavailable metric remains unknown. The snapshot is dated to the linked run, not a live monitoring certificate.', '']
        (out/'CURRENT.md').write_text('\n'.join(lines))
        return public


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,required=True);p.add_argument('--lim',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();print(json.dumps(execute(a.repo.resolve(),a.lim.resolve(),Path(__file__).resolve().parent,a.out.resolve()),sort_keys=True))
