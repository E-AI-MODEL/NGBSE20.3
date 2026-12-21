"""Rebuild SIL 3.1 from immutable v3.0 and verified historical artifacts.

Run from repository root: python experiments/sil-reproduction/build_v3_1.py
Requires PyMuPDF, ReportLab and Liberation Sans fonts. No network or model calls.
The manifest binds the two outputs without a circular self-hash.
"""
from __future__ import annotations
import copy, hashlib, json, os, re, sys, tarfile, tempfile
from pathlib import Path
from urllib.parse import urlparse
from xml.sax.saxutils import escape
from datetime import date, datetime, timezone

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT))
INPUT=HERE/'v3.1-inputs'
OLD_JSON=HERE/'Security-Information-Loss-evidence-v3.0 2.json'
OLD_PDF=HERE/'Security_Information_Loss_v3.0_EN 2.pdf'
NEW_JSON=HERE/'Security-Information-Loss-evidence-v3.1.json'
NEW_PDF=HERE/'Security_Information_Loss_v3.1_EN.pdf'
MANIFEST=HERE/'Security-Information-Loss-v3.1-manifest.json'
RUNS=[
 (50692925698,'20261220T231021Z','c33d991e5f2dc940a1ecb1a19beed78662dac9aabe6a5b4939d0427bdbfae05c','primary'),
 (50695253679,'20261220T233251Z','188b6a7e7422b895713c3d3f33d6e8c04adb86906f84d0798d5631a00da44657','supplementary')]
SNAPS=[('2026-12-08','21d084304b'),('2026-12-11','1f882a9b12'),('2026-12-15','f7557c4f3e'),('2026-12-17','abd6ec49e5'),('2026-12-18','b1ef00331a')]
LABELS={
'SIL-001':'Source observations and modeled imports; public derived-state persistence',
'SIL-002':'Document comparison; operator outcome unobserved',
'SIL-003':'External research and rechecked NVD representation',
'SIL-004':'Rechecked conflicting representations; technical boundary unresolved',
'SIL-005':'External device test and published bulletin observations',
'SIL-006':'Historical inspection; causal hypothesis not established',
'SIL-007':'Pinned source / NVD history; consumer behavior reported',
'SIL-008':'Pinned source / curator revision; scanner and gate effects reported',
'SIL-009':'Rechecked representation; shared origin possible',
'SIL-010':'Author-run component replay; dated FIRST series rechecked',
'SIL-011':'Reported feeder behavior; no independent execution',
'SIL-012':'Reported derived-state inconsistency; not independently reproduced',
'SIL-013':'Reported reimport outcomes; not independently reproduced',
'STUDY-001':'Author-side comparative sample; not rerun',
'TRACE-001':'Cross-case comparison; common-origin multiplier not established'}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_bytes())
def write(p,d):Path(p).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def ordered(a):return list(dict.fromkeys(a))
def extract(archive,dest):
    with tarfile.open(archive) as tar:
        for m in tar.getmembers():
            if m.name.startswith(('/', '\\')) or '..' in Path(m.name).parts or not(m.isfile() or m.isdir()):
                raise ValueError(f'Unsafe archive member: {m.name}')
        tar.extractall(dest,filter='data')
def urls(obj):
    if isinstance(obj,dict):
        return [s for k,v in obj.items() if k not in ('extracted_pages',) for s in urls(v)]
    if isinstance(obj,list):return [s for v in obj for s in urls(v)]
    if isinstance(obj,str) and obj.startswith(('https://','http://')) and not any(x.isspace() for x in obj):return [obj]
    return []
def kev_replay(tmp):
    archive=INPUT/'kev-snapshots.tgz'; extract(archive,tmp)
    items=[];trans=[];prev=None
    for label,ref in SNAPS:
        p=tmp/(ref+'.json'); data=load(p)
        records={v['cveID']:v for v in data['vulnerabilities']}
        assert len(records)==len(data['vulnerabilities'])==data['count']
        item={'label':label,'commit_prefix':ref,'catalog_version':data['catalogVersion'],'released_utc':data.get('dateReleased'),'count':data['count'],'sha256':sha(p),'git_blob_sha1':hashlib.sha1(b'blob '+str(p.stat().st_size).encode()+b'\0'+p.read_bytes()).hexdigest(),'url':f'https://github.com/cisagov/kev-data/blob/{ref}/known_exploited_vulnerabilities.json'}
        if prev is not None:
            before,last=prev;added=sorted(records.keys()-before.keys());removed=sorted(before.keys()-records.keys())
            revised=[{'id':k,'fields':{f:{'before':before[k].get(f),'after':records[k].get(f)} for f in sorted(set(before[k])|set(records[k])) if before[k].get(f)!=records[k].get(f) or (f in before[k])!=(f in records[k])}} for k in sorted(records.keys()&before.keys()) if records[k]!=before[k]]
            trans.append({'from':last['label'],'to':label,'before_count':last['count'],'after_count':item['count'],'added':added,'removed':removed,'revised':revised,'count_triggered_full_refresh':item['count']!=last['count'],'new_id_only_misses_revisions':len(revised),'new_id_only_misses_removals':len(removed)})
        items.append(item);prev=(records,item)
    assert (len(trans[1]['added']),len(trans[1]['revised']),len(trans[3]['added']),len(trans[3]['removed']))==(2,2,10,2)
    return {'method':'Exact bytes retrieved from five pinned mirror commits through the GitHub contents API; blob SHA-1 verified during retrieval. Replayed offline; no deployed importer tested.','archive_sha256':sha(archive),'snapshots':items,'transitions':trans}
def build_data():
    assert sha(OLD_JSON)=='e906c14f1413302ff0f7156931885a401ce64d8ad90b60b09129d0d5285c9bbb'
    assert sha(OLD_PDF)=='9cc82c99f73acce5f0cf7ba6e3af53e80239f71b0606774b1fc8f34592cd4938'
    d=load(OLD_JSON); old_version=d['dataset_version']; history=copy.deepcopy(d['edition_reconciliation'])
    d.update(dossier_version='3.1',dataset_version='0.9.1',previous_dataset_version=old_version,as_of='2026-12-20',language='en')
    d['edition_date']='2026-12-21'
    d['edition_reconciliation']['v3_0_record']=history
    d['edition_reconciliation']['companion_pdf']={'filename':NEW_PDF.name,'manifest':MANIFEST.name,'hash_location':'Pair manifest, avoiding a circular digest'}
    d['edition_reconciliation']['supersedes_pdf']={'filename':OLD_PDF.name,'sha256':sha(OLD_PDF)}
    d['edition_reconciliation']['supersedes_json']={'filename':OLD_JSON.name,'sha256':sha(OLD_JSON)}
    oldlinks=load(INPUT/'legacy-source-links.json')
    d['edition_reconciliation']['legacy_link_recovery']={k:v for k,v in oldlinks.items() if k!='links'}
    # Preserve the old crosswalk and attach the complete recoverable URLs to each canonical ID.
    translations={'Beide':'Both historical editions','Alleen PDF':'PDF only in historical crosswalk','Alleen JSON':'JSON only in historical crosswalk','Alleen legacy':'Legacy only in historical crosswalk','PDF, verwant aan JSON':'PDF; related to JSON'}
    bases={'Alle PDF-links gelijk of aanwezig in JSON':'All PDF links match or are present in JSON','Geen gelijkwaardige JSON-bron':'No equivalent JSON source','Geen gelijke titel of volledige linkset in v1.7':'No identical title or complete link set in v1.7','Zelfstandige bron; ander detailniveau':'Separate source; different granularity','Geen gelijkwaardige PDF-indexregel':'No equivalent PDF index row'}
    sources=d['canonical_sources']
    for cid,s in sources.items():
        historical=s.get('relation_status'); basis=s.get('comparison_basis')
        if historical in translations:s['relation_status']=translations[historical]
        if basis in bases:s['comparison_basis']=bases[basis]
        legacy=oldlinks['links'].get(s.get('pdf_id'),[])
        j=d['sources'].get(s.get('json_id'),{})
        s['source_urls']=ordered(s.get('source_urls',[])+legacy+urls(j))
        s['source_url_status']='Recovered from historical source register; not necessarily re-retrieved' if s['source_urls'] else 'No direct URL retained; see member IDs, document identity or archived case data'
    for s in sources.values():
        members=s.get('member_ids',[])
        if members:s['source_urls']=ordered(s['source_urls']+[u for m in members for u in sources[m].get('source_urls',[])])
    # Pilot archives are the original CI tarballs; use the repository's replay verifier.
    from fetch_ci_pilot import verify
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td);d['edition_3_1_replay']={'kev':kev_replay(tmp/'kev'),'pilots':[],'recheck_index':{}}
        rep=d['edition_3_1_replay'];case_map={c['id']:c for c in d['cases']}
        for run,stamp,expected,role in RUNS:
            arc=INPUT/f'pilot-{run}.tgz';assert sha(arc)==expected
            dest=tmp/str(run);extract(arc,dest);runroot=dest/'sil-pilot';checked=verify(runroot)
            assert len(checked)==2 and all(r['head_matches_result'] and not r['bad_captures'] for r in checked)
            a=load(runroot/(stamp+'-ngbse')/'result.json');b=load(runroot/(stamp+'-notes')/'result.json')
            reg={'ci_run':run,'role':role,'archive':arc.name,'sha256':expected,'reference_window':a['window'],'verification':checked,
                 'comparison':load(runroot/'comparison.json'),'ngbse_counts':a['counts'],'notes_counts':b['counts'],'stop_reason':a['stop_reason'],'budget':a['budgets'],'model':a['model'],
                 'new_current_findings':a['categories']['new_current_findings'],'candidate_findings':a['categories']['candidate_findings'],'model_change_candidates':a['categories']['model_change_candidates'],'limitations':a['categories']['limitations'],'new_parties_and_relations':a['categories']['new_parties_and_relations'],'reproduction':a['reproduction'],'notes_reproduction':b['reproduction']}
            rep['pilots'].append(reg)
            for typ in ('new_current_findings','candidate_findings'):
                for f in reg[typ]:
                    cid=f"SRC-F{run}-{f['id'].rsplit('-',1)[-1]}"
                    f['canonical_source_id']=cid
                    sources[cid]={'title':f['event'].split(': ')[0]+'; '+typ.replace('_',' '),'source_urls':f['source_urls'],'kind':'ci_revision','ci_run':run,'archive':arc.name,'finding_id':f['id'],'review_level':f['review']['level']}

            for i,c in enumerate(a['reproduction'],1):
                cid=f'SRC-R{run}-{i:02d}';c=copy.deepcopy(c);c['ci_run']=run;c['run_id']=a['run_id'];c['canonical_source_id']=cid
                # Primary Apache predicate was insufficient; retain but do not use as confirmation.
                if c['case']=='SIL-004' and c.get('channel')=='web-document' and role=='primary':
                    c['validation_disposition']='superseded_by_section_bounded_supplementary_check'
                else:c['validation_disposition']='recorded_pipeline_result'
                source_urls=[c['url']] if c.get('url') else []
                if c['case']=='SIL-010':source_urls += [v['url'] for v in load(runroot/(stamp+'-ngbse')/'captures'/'manifest.json') if 'api.first.org' in v['url'] and 'CVE-2026-48710' in v['url']]
                sources[cid]={'title':c['register_claim'],'kind':'ci_recheck','source_urls':ordered(source_urls),'source_url_status':'Captured in referenced CI run (if retrieved); see status and archive','ci_run':run,'archive':arc.name,'recheck_status':c['status'],'capture':c.get('capture',c.get('raw_sha256'))}
                rep['recheck_index'].setdefault(c['case'],[]).append(c)
                case_map[c['case']]['canonical_source_ids'].append(cid)
            sources[f'SRC-RUN-{run}']={'title':f'NGBSE SIL pilot {role}, GitHub Actions {run}','source_urls':[f'https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/{run}'],'kind':'verified_ci_archive','archive':arc.name,'sha256':expected}
        rep['limits']=['Not independent validation. No BALLM live call; no Exa/Firecrawl call.','Primary Apache page check matched tokens across the whole page, not the relevant section; superseded by the supplementary section-bounded predicate.','A failed intermediate run 50693990344 is excluded; failure was in report finalization.','Supplementary GitHub requests hit rate limits; missing representation is not refutation.','Runs are separate windows with repeated sources; do not add findings or infer NGBSE superiority.']
        # Each snapshot becomes a traceable source; preserve older case observations.
        for i,s in enumerate(rep['kev']['snapshots'],1):
            cid=f'SRC-KEV31-{i:02d}';sources[cid]={'title':f"KEV pinned mirror snapshot {s['label']}",'source_urls':[s['url']],'sha256':s['sha256'],'kind':'pinned_capture','archive':'kev-snapshots.tgz'}
            case_map['SIL-001']['canonical_source_ids'].append(cid)
        case_map['SIL-001']['extension_december_transitions']['v3_1_replay']=rep['kev']
        case_map['SIL-001']['extension_december_transitions']['pdf_observations_v1_8']['verification']='Historical statement; exact five pinned mirror snapshots fetched and replayed in v3.1, see v3_1_replay.'
        for c in d['cases']:c['evidence_label_v3_1']=LABELS[c['id']]
        case_map['SIL-010']['cve_id']='CVE-2026-48710'
        case_map['SIL-010']['metrics']['dated_series']={'old_last_observed':'2026-09-02','new_first_observed':'2026-10-25','intermediate':[{'date':'2026-09-03','epss':0.11042},{'date':'2026-09-04','epss':0.36257},{'date':'2026-09-24','epss':0.07056}],'age_days_since_old_last_observed_at_2026_10_30':(date(2026,10,30)-date(2026,9,2)).days}
        case_map['SIL-010']['limitations'].append('Dated FIRST history rechecked, not a deployed policy outcome; falling score and alias relationships in replay synthetic. ADR-022 documents read-time resolution, not full-system validation.')
        for id,extra in {'SIL-010':['SRC-P61','SRC-P62','SRC-P63','SRC-P64'],'STUDY-001':['SRC-P57','SRC-P58','SRC-P59','SRC-P60'],'TRACE-001':['SRC-J73'],'SIL-009':['SRC-P72'],'SIL-011':['SRC-P65','SRC-P66'],'SIL-012':['SRC-P67','SRC-P68'],'SIL-013':['SRC-P69','SRC-P70']}.items():
            case_map[id]['canonical_source_ids']=ordered(case_map[id]['canonical_source_ids']+extra)
        d['comparisons_outside_case_count']=[{'title':'Defender ASR shortcut recovery (January 2023)','canonical_source_ids':['SRC-P71','SRC-L01','SRC-L02'],'evidence_label':'Vendor-documented incident; not CVE propagation'}]
        # Make one case-placement map authoritative for functional relevance. Keep older crosswalk immutable in history.
        nodes=d['chain_model']['nodes']; placements=d['chain_model']['case_placements']
        for n in nodes:
            n['case_ids']=sorted(k for k,v in placements.items() if n['id'] in v.get('nodes',[]))
            n['coverage']='case_relevant_not_stage_wide_validation' if n['case_ids'] else 'not_directly_tested_as_stage'
        for stage in d['edition_reconciliation']['stages']:
            n=next(n for n in nodes if n['id']==stage['id'])
            stage.update(pdf_case_links=n['case_ids'],json_case_links=n['case_ids'],resolution='Aligned to case placement map for relevance only; no stage-wide validation')
        d['edition_reconciliation']['stage_mapping_rule']='The existing case_placements map is authoritative for display and inverse lookup; historical differences retained under v3_0_record. Functional relevance is not proof of failure.'
        d['edition_reconciliation']['evidence_limits']+=rep['limits']
        d['maintainer_note']='v3.1 preserves v3.0 records and historic provenance; adds replay evidence and edition corrections. See manifest and limitations.'
    assert all(cid in sources for c in d['cases'] for cid in c['canonical_source_ids'])
    assert all(cid in sources for s in sources.values() for cid in s.get('member_ids',[]))
    return d

def build_pdf(d):
    import fitz
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, Flowable
    from reportlab.pdfgen import canvas
    fontdir=next(p for p in (Path('/usr/share/fonts/truetype/liberation2'),Path('/usr/share/fonts/truetype/liberation')) if (p/'LiberationSans-Regular.ttf').is_file())
    for name,file in [('Sans','LiberationSans-Regular.ttf'),('SansBold','LiberationSans-Bold.ttf'),('SansItalic','LiberationSans-Italic.ttf')]:pdfmetrics.registerFont(TTFont(name,str(fontdir/file)))
    pdfmetrics.registerFontFamily('Sans',normal='Sans',bold='SansBold',italic='SansItalic',boldItalic='SansBold')
    navy=colors.HexColor('#172A3C'); teal=colors.HexColor('#167B83'); orange=colors.HexColor('#C15B35'); ink=colors.HexColor('#253949'); muted=colors.HexColor('#56707F'); soft=colors.HexColor('#EEF4F5'); rule=colors.HexColor('#CAD9DF')
    W,H=A4; M=52; CW=W-2*M
    styles={
     'title':ParagraphStyle('title',fontName='SansBold',fontSize=34,leading=38,textColor=navy,spaceAfter=12),
     'h1':ParagraphStyle('h1',fontName='SansBold',fontSize=23,leading=27,textColor=navy,spaceAfter=13,keepWithNext=True),
     'h2':ParagraphStyle('h2',fontName='SansBold',fontSize=14,leading=18,textColor=teal,spaceBefore=10,spaceAfter=6,keepWithNext=True),
     'body':ParagraphStyle('body',fontName='Sans',fontSize=10.6,leading=14.5,textColor=ink,spaceAfter=8),
     'small':ParagraphStyle('small',fontName='Sans',fontSize=9,leading=12,textColor=muted,spaceAfter=6),
     'label':ParagraphStyle('label',fontName='SansBold',fontSize=9,leading=12,textColor=orange,spaceAfter=9),
     'cell':ParagraphStyle('cell',fontName='Sans',fontSize=9.6,leading=13,textColor=ink),
     'head':ParagraphStyle('head',fontName='SansBold',fontSize=9.6,leading=13,textColor=colors.white),
     'source':ParagraphStyle('source',fontName='Sans',fontSize=9,leading=12,textColor=ink,spaceAfter=4),
    }
    story=[]; src=fitz.open(OLD_PDF); cases={c['id']:c for c in d['cases']}
    def P(s,style='body',raw=False):return Paragraph(s if raw else escape(str(s)),styles[style])
    def add(s,st='body',raw=False):story.append(P(s,st,raw))
    def h(s):add(s,'h2')
    def start(k,title,break_=True):
        if break_:story.append(PageBreak())
        add(k.upper(),'label');add(title,'h1')
    def B(page,i):
        b=src[page-1].get_text('dict')['blocks'][i];return ' '.join(''.join(x['text'] for x in l['spans']).strip() for l in b['lines']).strip()
    def paras(page,*ids):
        for i in ids:add(B(page,i))
    def refs(ids):
        add('Evidence register: '+', '.join(ids),'small')
    def case(cid,page,indices):
        c=cases[cid];h(cid+'  |  '+c['title']);add(c['evidence_label_v3_1'],'label')
        paras(page,*indices);refs(c['canonical_source_ids'])
    def table(headers,rows,widths=None):
        data=[[P(x,'head') for x in headers]]+[[P(x,'cell') for x in r] for r in rows]
        t=Table(data,colWidths=widths or [CW/len(headers)]*len(headers),repeatRows=1,hAlign='LEFT')
        t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),navy),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,soft]),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),8),('RIGHTPADDING',(0,0),(-1,-1),8),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),('LINEBELOW',(0,0),(-1,0),1,teal)]))
        story.extend([t,Spacer(1,10)])
    class RouteFigure(Flowable):
        def __init__(self,rows):
            super().__init__();self.rows=rows;self.width=CW-12;self.height=47*len(rows)+5
        def draw(self):
            c=self.canv;g=14;w=(self.width-2*g)/3
            for i,row in enumerate(self.rows):
                y=self.height-44-i*47
                for j,content in enumerate(row):
                    x=j*(w+g);c.setFillColor(soft if j!=1 else colors.HexColor('#DCECED'));c.setStrokeColor(rule)
                    c.roundRect(x,y,w,42,5,fill=1,stroke=1)
                    c.setFillColor(teal if j==1 else navy);c.rect(x+5,y+5,3,32,fill=1,stroke=0)
                    para=P(content,'cell');_,ph=para.wrap(w-23,40);para.drawOn(c,x+13,y+(42-ph)/2)
                    if j<2:
                        a=x+w+2;b=x+w+g-2;mid=y+21;c.setStrokeColor(teal);c.setLineWidth(1)
                        c.line(a,mid,b,mid);c.line(b-4,mid+3,b,mid);c.line(b-4,mid-3,b,mid)
    def diagram(rows,caption):
        story.extend([RouteFigure(rows),Spacer(1,6)]);add(caption,'small')
    add('EAI  /  NGBSE  /  SECURITY RESEARCH','label');story.append(Spacer(1,36))
    add('Security Information<br/>Loss','title',True);add('From vulnerability discovery to verified security outcomes','h2')
    story.append(Spacer(1,22));add('Research dossier 3.1  |  Technical review draft','label')
    add('A chain-wide study of record changes, conflicts, propagation, processing and recovery.','body')
    story.append(Spacer(1,22))
    diagram([['Discovery and validation','Registration and enrichment','Distribution and ingestion'],['Remediation development','Release and delivery','Asset matching'],['Assessment and decision','Instruction and execution','Verification and reassessment']], 'Functional routes may branch, converge and repeat. The figure is not a universal sequence.')
    story.append(Spacer(1,16));add('13 case studies  /  1 comparative study  /  1 cross-consumer trace','h2')
    add('Evidence cutoff: 20 December 2026 UTC. Edition: 21 December 2026. Author-side checks and preserved evidence; not peer reviewed or independently replicated.','small')
    start('Overview','Abstract')
    paras(2,3,4,5)
    h('What changed in edition 3.1')
    add('Two preserved NGBSE CI runs have been replayed and their capture hashes verified. Five pinned CISA KEV snapshots were fetched and compared again; source links and version metadata have been reconciled. This edition does not turn a reported consequence into an observed outcome.')
    table(['Reading guide','Subject'],[['01–02','Research design and reference model'],['03–04','Discovery, validation, publication and scoring'],['05–06','Transfer, ingestion, applicability and policy'],['07–08','Instruction, delivery and verification'],['09–10','Comparative study and synthesis'],['11','NGBSE pilot and targeted rechecks'],['Appendices','Hypotheses, stage crosswalk, evidence and source register']],[100,CW-100])
    start('01 / Research design','Research question and method')
    paras(3,3,4);table(['Evidence type','Interpretation'],[['Preserved source observation','Recorded content and provenance'],['Author-run replay','Behavior under defined conditions'],['External test or report','Documented test or reported experience; independence varies'],['Modeled consumer','Consequence of an explicit hypothetical rule'],['Unresolved conflict','Competing representations; correctness and cause unknown']],[155,CW-155])
    paras(3,12,13,14)
    start('02 / Reference model','The information and software routes')
    paras(4,3)
    diagram([['N01–03 Discover / validate','N05–08 Register / enrich','N09 Distribute / ingest'],['N04 Develop / test fix','N14 Release / deliver','N10 Match assets'],['N11–12 Assess / decide','N13 / N15 Instruct / execute','N16–17 Verify / reassess']],B(4,13))
    table(['Function','Purpose'],[[n['id']+' '+n['name'],n['scope']] for n in d['chain_model']['nodes'][:9]],[158,CW-158])
    start('02 / Reference model continued','Functions and verified outcomes')
    table(['Function','Purpose'],[[n['id']+' '+n['name'],n['scope']] for n in d['chain_model']['nodes'][9:]],[158,CW-158]);paras(5,11)
    start('03 / Origin and scope','Discovery, validation and source maintenance')
    paras(6,3);case('SIL-003',6,[5]);case('SIL-004',6,[8]);case('SIL-006',6,[11]);paras(6,13)
    start('04 / Representation','Publication, enrichment and scoring')
    case('SIL-009',7,[4])
    table(['Recorded date','Representation','Value'],[['25 Aug 2023','GitHub vector','9.8'],['5 Sep 2023','NVD revised vector','3.3'],['21 Mar 2024','GitHub label / vector','LOW / 9.8'],['14 Oct 2026','GitHub label / vector','LOW / 9.8']],[112,CW-212,100]);paras(7,11)
    start('05 / Transfer','Distribution, ingestion and persistence')
    case('SIL-001',8,[4,6])
    table(['Measure','Count'],[['Field edits','104'],['Whitespace-only edits','92'],['Other field edits','12'],['Unique revised CVE IDs','85'],['CSV/JSON pairs with membership differences','2'],['Pairs differing only in whitespace','1']],[CW-75,75])
    table(['Modeled import rule','Divergent snapshots (out of 42)'],[['New IDs only','39'],['Version-triggered','5'],['Count-triggered','4'],['Count or version','2'],['Full refresh','0']],[CW-170,170]);add(B(8,20),'small')
    start('05 / Transfer continued','Revisions, removals and alert persistence')
    add(B(9,3).replace('are retained observations, not freshly replayed here.', 'have been rechecked against the five pinned mirror snapshots in this edition.'))
    table(['Transition','Added','Revised','Removed','Count'],[[f"{x['from'][5:]} to {x['to'][5:]}",str(len(x['added'])),str(len(x['revised'])),str(len(x['removed'])),f"{x['before_count']} → {x['after_count']}"] for x in d['edition_3_1_replay']['kev']['transitions']],[110,65,65,68,CW-308])
    add('Exact pinned snapshot replay, not an observed deployed importer. The full per-ID changes, URLs, source times and hashes are in the JSON.','small')
    h(B(9,4));paras(9,5,6)
    diagram([['Catalog: 13 Oct due date','Refreshed data: 13 Oct','Open issue: 2 Oct due date']],B(9,10))
    case('SIL-011',9,[12])
    start('06 / Applicability','Asset matching and policy evaluation')
    case('SIL-007',10,[4]);case('SIL-008',10,[7])
    diagram([['10 Jun: CNA revision','27 Jul: NVD CPE event','24 Aug: Wazuh report'],['13 Aug: CNA revision','15 Sep: curator PR','20 Sep: Grype scan report']],B(10,15))
    h('TRACE-001  |  Cross-consumer trace');add(LABELS['TRACE-001'],'label');paras(10,16);refs(cases['TRACE-001']['canonical_source_ids'])
    start('06 / Policy continued','A reproduced policy mechanism')
    case('SIL-010',11,[4]);add('CVE-2026-48710. FIRST historical time series confirms the earlier and later values, with three intervening changes.','body')
    table(['Recorded score date','EPSS'],[['2 Sep 2026 (last old value)','0.02099'],['3 Sep','0.11042'],['4 Sep','0.36257'],['24 Sep','0.07056'],['25 Oct (first later value)','0.70288']],[CW-90,90])
    add('At the reported 30 October observation, the date on which the old score was last observed was 58 days earlier. Actual cache staleness duration was not measured. The series verifies score revision, not a decision or operational outcome.')
    table(['Replay condition','NVD only','GHSA only','Both'],[['Baseline 0.02099','0','0','0'],['Rise to 0.70288','1','0','1'],['Fresh GHSA control','—','1','—'],['Synthetic fall to 0.10','0','1','—']],[CW-195,65,65,65])
    add('Counts are violations of EPSS > 0.4. The falling score and alias relationships are synthetic. Version 5 documents read-time alias resolution (SRC-P64); full-system behavior remains untested.');paras(11,19)
    start('07 / Instructions and action','From guidance to recovery')
    case('SIL-002',12,[4])
    table(['Requirement','Decision guide','Hunting guide recovery'],[['Update coverage','Names both 8 and 10 December updates','Names one CVE associated with 8 December'],['Restart and verification','Asks whether server restarted; check last boot time','Does not explicitly mention restart or boot-time check'],['Credential recovery','Ties replacement to end of access; coordinate web farm','Calls for replacement; does not explicitly state those conditions']],[110,(CW-110)/2,(CW-110)/2])
    paras(12,14,15);h('Document identity');add(B(12,17),'small');add(B(12,18),'small');add(B(12,19),'small');add(B(12,20),'small');add(B(12,21),'small')
    start('07 / Software delivery','The fix and the information travel separately')
    case('SIL-005',13,[4])
    diagram([['Upstream fix: available','Downstream delivery: incomplete','Device: still vulnerable'],['Upstream information: published','Downstream bulletin: CVE absent','Causal link: unresolved']],B(13,12))
    h('Separate comparison: Defender recovery');paras(13,13,14);refs(['SRC-P71','SRC-L01','SRC-L02'])
    start('08 / Verification','Finding lifecycle and derived state')
    case('SIL-012',14,[4]);case('SIL-013',14,[7])
    diagram([['Suppression saved','Audit view updated','Dashboard old count'],['Second scan: 142 findings','Reimport: reported closure','Active state: 1 finding']],B(14,14));paras(14,15)
    start('09 / Comparative study','Advisory labels and scoring semantics')
    h('STUDY-001');add(LABELS['STUDY-001'],'label');paras(15,3)
    table(['Stratum','Sample','Excluded','Match','Diff.'],[['Unreviewed Nov','100','25','68','7'],['Unreviewed Dec','100','23','62','15'],['Reviewed Nov','100','25','74','1'],['Reviewed Dec','100','29','71','0'],['Older Aug 2023','100','1','84','15']],[CW-240,60,60,60,60]);paras(15,10,11);refs(cases['STUDY-001']['canonical_source_ids'])
    start('10 / Synthesis','Where information changes and persists')
    table(['Mechanism','Evidence across cases'],[['Loss / discrepancy','003 range difference relative to code research; 002 instruction difference; 011 reported feeder failure. No established causal loss in all cases.'],['Propagation','Revision transfer observed (001); inherited error lineage remains limited.'],['Amplification','No verified shared-origin decision multiplier.'],['Accumulation','Combined effects not established.'],['Persistence','Earlier alert text (001); correction paths (007/008); isolated alias state (010).'],['Recovery','Reported scanner and metric recovery; external device tests; Defender comparison.']],[115,CW-115]);paras(16,10);h(B(16,11));paras(16,12)
    start('10 / Research priorities','From representation to verified outcome')
    table(['Research gap','Decisive next test'],[['Discovery / reporting','Follow a selected disclosure from technical evidence to published scope.'],['Source maintenance','Trace release-to-record reconciliation with actual workflow evidence.'],['Distribution','Obtain recipient ingestion logs and compare complete record revisions.'],['Matching / assessment','Rebuild historical scanner databases; run full Dependency-Track versions with controlled fixtures.'],['Instruction / execution','Compare IIS recovery checklists and redacted operator verification records.'],['Verification / reassessment','Run minimal SARIF and metrics tests; trace actual reopened decisions and verified asset states.']],[150,CW-150]);paras(17,10);h('Conclusion');paras(17,12)
    start('11 / NGBSE live evidence','Two verified pilots')
    add('Both CI tarballs were reconstructed from their printed base64 logs and SHA-256 values. The native Ledger replayed both arms of each run; captured original response bodies match their manifests. The primary run retains more checks; the supplementary run supplies the stricter Apache predicate.')
    pilots=d['edition_3_1_replay']['pilots']
    table(['Measure','Primary NGBSE / notes','Supplementary NGBSE / notes'],[[k.replace('_',' '),f"{pilots[0]['ngbse_counts'][k]} / {pilots[0]['notes_counts'][k]}",f"{pilots[1]['ngbse_counts'][k]} / {pilots[1]['notes_counts'][k]}"] for k in ('new_current_findings','candidate_findings','confirmed_prior_findings','new_parties_and_relations','open_questions','negative_results','limitations')],[CW-230,115,115])
    for p in pilots:
        h(f"CI {p['ci_run']}  |  {p['role']}")
        add(' / '.join(f"{r['run']}: {r['events']} journal events, {r['captures']} capture hashes checked" for r in p['verification']),'small')
        add('Archive SHA-256: '+p['sha256'],'small');refs([f"SRC-RUN-{p['ci_run']}"])
    add('Findings are dated representation changes, not established losses or verified consequences. The two arms share mechanisms; the windows are close and not independent. No superiority or prevalence claim.')
    start('11 / Case rechecks','Targeted evidence and negative checks')
    rows=[]
    for cid,entries in d['edition_3_1_replay']['recheck_index'].items():
        for r in entries:
            if r['validation_disposition'].startswith('superseded'):status='Superseded: section not bounded'
            else:status=r['status'].replace('_',' ')
            rows.append([cid,r['register_claim'],str(r['ci_run'])+' / '+status])
    table(['Case','Predicate / registered claim','Run and result'],rows,[66,CW-186,120])
    add('The supplementary case checks that the 2.12.3 fixed-version statement is inside the CVE-2021-45046 section. No deployed scanner, recovery or production outcome was tested. Missing GitHub retrieval in the supplementary run is not refutation.','small')
    start('11 / Live findings','Recent revisions are not necessarily loss')
    for i,p in enumerate(pilots):
        if i: start('11 / Live findings continued','Supplementary revision checks')
        h(f"{p['role'].title()} run  |  {p['ci_run']}")
        rows=[]
        for typ in ('new_current_findings','candidate_findings'):
            for f in p[typ]:
                ident=f['event'].split(': ')[0].replace(' revised','')
                fields=', '.join(x.replace('_',' ') for x in f['observed_change'])
                status='Current' if typ=='new_current_findings' else 'Candidate'
                rows.append([ident+' / '+f['canonical_source_id'],f['event_date'][:10],status+'; '+fields])
        table(['Advisory / source ID','UTC event date','Recorded change'],rows,[146,88,CW-234])
        add('All listed records have the review level observed_information_difference. Current entries had a fresh event, a comparison and a counter-check; candidates lacked at least one of these. See the register and JSON for exact source versions and evidence pointers.','small')
    for lim in d['edition_3_1_replay']['limits']:add(lim,'small')
    start('Appendix A / Evidence','Hypotheses, provenance and reproducibility')
    table(['ID','Hypothesis / current evidence'],[[x['id'],x['claim']+' '+x['status'].replace('_',' ')+'.'] for x in d['research_hypotheses']],[50,CW-50])
    add('The original PDF and JSON remain immutable. The new JSON retains original claims, evidence boundaries and aliases, adds verified CI and KEV data, and identifies the companion manifest. All hashes and archives are recorded in the manifest.')
    add('Companion evidence register SHA-256: '+sha(NEW_JSON),'small')
    start('Appendix B / Reference model','Functional case placements')
    table(['Function','Case relevance'],[[n['id']+' '+n['name'],', '.join(n['case_ids']) or 'Not directly tested'] for n in d['chain_model']['nodes']],[180,CW-180])
    add('These are functional placements, not evidence that every stage failed. Previous differences between stage lists are retained in the JSON history.','small')
    start('Appendix C / Source register','Canonical source register')
    add('Source identifiers reconcile the historical PDF and JSON. Multiple links, mirrored records and grouped identifiers do not establish independent evidence. Historical URLs are retained without claiming new retrieval. CI links identify the preserved archive; source captures and entry predicates are in the JSON.')
    for cid,s in sorted(d['canonical_sources'].items()):
        parts=[f'<b>{escape(cid)}</b> &nbsp; {escape(s["title"])}']
        links=s.get('source_urls',[])
        if links:
            parts.append(' '.join(f'<link href="{escape(u,{"\"":"&quot;"})}" color="#167B83"><u>record {i}</u></link>' for i,u in enumerate(links,1)))
        else:parts.append(escape('See companion evidence register; no direct URL retained.'))
        if s.get('member_ids'):parts.append('Members: '+escape(', '.join(s['member_ids'])))
        story.append(KeepTogether([P('<br/>'.join(parts),'source',True),Spacer(1,4)]))
    def header(c,doc):
        c.setFillColor(navy);c.rect(0,H-8,W,8,fill=1,stroke=0)
        c.setFont('SansBold',8);c.setFillColor(muted);c.drawString(M,H-30,'EAI     /     SECURITY INFORMATION LOSS')
        c.setStrokeColor(rule);c.line(M,40,W-M,40)
        c.setFont('Sans',8);c.drawString(M,26,'RESEARCH DOSSIER 3.1   |   TECHNICAL REVIEW DRAFT');c.drawRightString(W-M,26,str(doc.page))
    class InvariantCanvas(canvas.Canvas):
        def __init__(self,*args,**kwargs):kwargs['invariant']=1;super().__init__(*args,**kwargs)
    doc=SimpleDocTemplate(str(NEW_PDF),pagesize=A4,leftMargin=M,rightMargin=M,topMargin=55,bottomMargin=57,title='Security Information Loss | Research dossier 3.1',author='EAI / NGBSE',subject='Security information transfer, revision and verification',creator='NGBSE SIL dossier builder 3.1',pageCompression=1)
    old_epoch=os.environ.get('SOURCE_DATE_EPOCH')
    os.environ['SOURCE_DATE_EPOCH']=str(int(datetime.fromisoformat(d['edition_date']).replace(tzinfo=timezone.utc).timestamp()))
    try:
        doc.build(story,onFirstPage=header,onLaterPages=header,canvasmaker=InvariantCanvas)
    finally:
        if old_epoch is None: os.environ.pop('SOURCE_DATE_EPOCH',None)
        else: os.environ['SOURCE_DATE_EPOCH']=old_epoch
    src.close()

def validate(d):
    import fitz
    pdf=fitz.open(NEW_PDF); text='\n'.join(p.get_text() for p in pdf)
    assert all(c['id'] in text for c in d['cases'])
    assert 'RESEARCH DOSSIER 3.0' not in text and 'CVE-2026-48710' in text
    assert sha(NEW_JSON) in text.replace('\n','')
    assert all(cid in text for cid in d['canonical_sources'])
    assert all(n['case_ids']==next(s['pdf_case_links'] for s in d['edition_reconciliation']['stages'] if s['id']==n['id']) for n in d['chain_model']['nodes'])
    links=[x.get('uri') for p in pdf for x in p.get_links() if x.get('uri')]
    expected=set(u for s in d['canonical_sources'].values() for u in s.get('source_urls',[]))
    assert expected<=set(links), f'missing PDF URI annotations: {expected-set(links)}'
    result={'pdf_pages':len(pdf),'case_count':len(d['cases']),'canonical_sources':len(d['canonical_sources']),'unique_source_urls':len(expected),'pdf_uri_annotations':len(links)}
    pdf.close();return result

def main():
    d=build_data();write(NEW_JSON,d);build_pdf(d);check=validate(d)
    m={'dossier_version':'3.1','evidence_cutoff_utc':'2026-12-20','edition_date':'2026-12-21','files':{p.name:{'sha256':sha(p),'bytes':p.stat().st_size} for p in [OLD_JSON,OLD_PDF,NEW_JSON,NEW_PDF,Path(__file__),*sorted(INPUT.iterdir())] if p.is_file()},'checks':check,'independent_replication':False}
    write(MANIFEST,m);print(json.dumps(check,indent=2))
if __name__=='__main__':main()
