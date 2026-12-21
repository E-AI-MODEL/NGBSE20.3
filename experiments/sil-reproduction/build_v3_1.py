"""Rebuild SIL 3.1 from immutable v3.0 and verified historical artifacts.

Run from repository root: python experiments/sil-reproduction/build_v3_1.py
Requires PyMuPDF, ReportLab and DejaVu Sans/Serif fonts. No network or model calls.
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
# The five legacy labels distinguish possible forms of loss from adjoining discrepancies.
# These mappings are analytical indexing only, never additional findings.
FORMS=[
 ('temporal','Temporal loss','A recipient retains an outdated version or receives a relevant revision late.','loss_candidate'),
 ('semantic','Semantic loss','The information changes in meaning, scope or applicability.','loss_candidate'),
 ('instruction','Instruction loss','An action, prerequisite, condition or verification step is missing or distorted.','loss_candidate'),
 ('representation','Representation divergence','Records disagree; the correct value or authority may remain unresolved.','adjacent_discrepancy'),
 ('delivery','Delivery gap','A fix is available upstream but absent from the relevant downstream software or device.','adjacent_software_state')]
# Keep the original case.category, status, observations, limits and evidence label immutable.
# Each primary assignment expresses the question addressed, not a proven loss.
FORM_CASES={
 'SIL-001':('temporal','modeled and observed representations','Modeled importer delay; earlier alert text observed, reliance unknown.'),
 'SIL-002':('instruction','observed document difference','Recovery conditions and command defect; operator outcome unknown.'),
 'SIL-003':('semantic','external code-based reference','Affected interval differs from published per-version research.'),
 'SIL-004':('representation','unresolved conflict','Fixed version differs by one release; technical boundary unresolved.'),
 'SIL-005':('delivery','external device tests','Fixes absent from devices; causal link to missing CVE bulletin information unproven.'),
 'SIL-006':('temporal','hypothesis','Source-release reconciliation is a hypothesis, not a demonstrated missing control.'),
 'SIL-007':('temporal','observed history; reported consumer','Source/CPE revision interval established; scanner classification reported.'),
 'SIL-008':('temporal','observed history; reported consumer','Curator record retained earlier state; gate effects reported for a batch.'),
 'SIL-009':('representation','observed discrepancy','Two publications reproduce the same label/vector difference; shared infrastructure possible.'),
 'SIL-010':('temporal','author-run component replay','Stale seeded alias produced different threshold results; production behavior unmeasured.'),
 'SIL-011':('temporal','reported feeder behavior','Fresh artifact reported to contain stale vulnerability data.'),
 'SIL-012':('representation','reported derived-state difference','Suppression state and aggregate display reported inconsistent.'),
 'SIL-013':('semantic','reported identity mismatch','Finding identity and lifecycle counts reported inconsistent; operational effect unknown.'),
 'STUDY-001':('representation','comparative sample','Label/base-band differences; none establishes a missed update.'),
 'TRACE-001':('temporal','cross-case comparison','Separate revision events; no verified common-origin multiplier.')}
DIMENSION_EVIDENCE=[
 ('Loss','Difference against a relevant reference.','SIL-003: external affected-range research; SIL-002: instruction differences.'),
 ('Propagation','The same discrepancy is carried through a verified relation.','SIL-001: revision transfer observed; inherited error lineage remains limited.'),
 ('Amplification','One origin has multiple attributable downstream effects.','TRACE-001 / SIL-009: shared origin or independent decisions not established.'),
 ('Accumulation','A separate discrepancy combines with an inherited one.','No combined causal effect established in the cases.'),
 ('Persistence','A discrepancy survives time or a relevant correction.','SIL-001: earlier alert text; SIL-007/008: recorded correction paths; SIL-010: isolated stale alias.'),
 ('Recovery','A recipient corrects, blocks or reassesses the discrepancy.','SIL-007/008/012: reported recovery; separate Defender comparison.')]
def loss_form_model(d):
    cases={c['id']:c for c in d['cases']}
    assert set(FORM_CASES)==set(cases)
    form_ids={f[0] for f in FORMS}
    assert all(f[0] in form_ids for f in FORM_CASES.values())
    case_index={cid:{'form_id':form,'role':role,'rationale':note,'original_category':cases[cid]['category'],'evidence_status':cases[cid]['status'],'evidence_label':cases[cid]['evidence_label_v3_1']} for cid,(form,role,note) in FORM_CASES.items()}
    secondary={'SIL-001':['representation'],'SIL-007':['semantic'],'SIL-008':['semantic'],'SIL-010':['semantic']}
    for cid,row in case_index.items():row['related_form_ids']=secondary.get(cid,[])
    pilot_index={}
    for pilot in d['edition_3_1_replay']['pilots']:
        for bucket in ('new_current_findings','candidate_findings'):
            for f in pilot[bucket]:
                fields=list(f['observed_change'])
                form='semantic' if 'affected_db_specific' in fields else 'representation'
                pilot_index[f['canonical_source_id']]={'form_id':form,'role':'investigation_target_not_loss','observed_fields':fields,'ci_run':pilot['ci_run'],'bucket':bucket,'review_level':f['review']['level']}
    return {'version':'1.0','basis':'Five original labels in original_report.extracted_pages (pages 1–4); analytical crosswalk against preserved case categories, evidence and limits.','scope':'Analytical classification for navigation and research questions; does not promote any evidence status. Representation divergence and delivery gaps are neighboring phenomena, not automatically information loss. Primary tags are non-exclusive; related tags indicate additional relevance.','forms':[{'id':i,'name':n,'description':desc,'kind':kind,'primary_case_ids':[c for c,v in case_index.items() if v['form_id']==i],'related_case_ids':[c for c,v in case_index.items() if i in v['related_form_ids']]} for i,n,desc,kind in FORMS],
            'case_crosswalk':case_index,'pilot_revision_crosswalk':pilot_index,
            'dimensions':[{'name':name,'short_definition':desc,'evidence_summary':summary} for name,desc,summary in DIMENSION_EVIDENCE]}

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
    current_amp=d['analytical_framework']['amplification_metrics']
    prior_reason=current_amp['reason']
    current_amp['reason']='No verified multi-consumer causal lineage and complete eligible denominator across the thirteen case studies, comparative study and cross-consumer trace.'
    d['analytical_framework']['loss_form_model']=loss_form_model(d)
    d['edition_reconciliation']['editorial_revision']={
        'identifier':'3.1-r3','scope':'General chain problem first; explicit loss forms, mechanisms, case and pilot revision crosswalks, illustrations and companion navigation. Evidence records and historical references preserved.',
        'prior_editorial_revision':'3.1-r2',
        'prior_editorial_pdf_sha256':'0167f9f60c5727f39dc9434fefdefc34c9907610e4ae385c30c0c82bc05858f8',
        'prior_editorial_json_sha256':'e0bbcc8bf8858343e751ca625590cc325bdf3ecbf2ca06d47b2390e7c6332000',
        'previous_amplification_reason':prior_reason,
        'previous_pdf_sha256':'5401270847d37a7f3ceaba6b08ff9609a4e7d09a8e723a8ef808874b02ba9d3c',
        'previous_evidence_json_sha256':'17669df7888c72c49594e31634cd55149be5ca1beb6f25bd5ac3597301d0298c'
    }
    d['edition_reconciliation']['companion_pdf'].update(editorial_revision='3.1-r3',page_numbering='One-based page numbers in this exact companion PDF. Historical original_pdf_pages refer to prior evidence, not this map.',case_entry_pages={},canonical_source_pages={},section_entry_pages={},loss_form_entry_pages={})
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
    fontdir=Path('/usr/share/fonts/truetype/dejavu')
    for name,file in [('Sans','DejaVuSans.ttf'),('SansBold','DejaVuSans-Bold.ttf'),('SansItalic','DejaVuSans-Oblique.ttf'),('Serif','DejaVuSerif.ttf'),('SerifBold','DejaVuSerif-Bold.ttf'),('SerifItalic','DejaVuSerif-Italic.ttf'),('SerifBoldItalic','DejaVuSerif-BoldItalic.ttf')]:
        pdfmetrics.registerFont(TTFont(name,str(fontdir/file)))
    pdfmetrics.registerFontFamily('Sans',normal='Sans',bold='SansBold',italic='SansItalic',boldItalic='SansBold')
    pdfmetrics.registerFontFamily('Serif',normal='Serif',bold='SerifBold',italic='SerifItalic',boldItalic='SerifBoldItalic')
    navy=colors.HexColor('#1f2633'); blue=colors.HexColor('#1f3a68'); orange=colors.HexColor('#e8593a'); ink=navy; muted=colors.HexColor('#7a8290'); rule=colors.HexColor('#dce1e8')
    W,H=A4; M=89; CW=W-2*M-12
    styles={
     'title':ParagraphStyle('title',fontName='SansBold',fontSize=28,leading=32.8,textColor=navy,spaceAfter=9,keepWithNext=True),
     'subtitle':ParagraphStyle('subtitle',fontName='SerifItalic',fontSize=14,leading=19,textColor=blue,spaceAfter=12,keepWithNext=True),
     'h1':ParagraphStyle('h1',fontName='SansBold',fontSize=16,leading=19.5,textColor=navy,spaceAfter=10,keepWithNext=True),
     'h2':ParagraphStyle('h2',fontName='SansBold',fontSize=12.4,leading=16.1,textColor=navy,spaceBefore=11,spaceAfter=6,keepWithNext=True),
     'body':ParagraphStyle('body',fontName='Serif',fontSize=10.5,leading=15.0,textColor=ink,spaceAfter=9,allowWidows=0,allowOrphans=0),
     'lead':ParagraphStyle('lead',fontName='Serif',fontSize=11.5,leading=16.1,textColor=blue,spaceAfter=11,allowWidows=0,allowOrphans=0),
     'small':ParagraphStyle('small',fontName='Sans',fontSize=8.1,leading=11.4,textColor=muted,spaceAfter=7),
     'caption':ParagraphStyle('caption',fontName='SerifItalic',fontSize=8.8,leading=12.2,textColor=blue,spaceAfter=8),
     'label':ParagraphStyle('label',fontName='SerifItalic',fontSize=9.0,leading=12.5,textColor=blue,spaceAfter=8,keepWithNext=True),
     'section':ParagraphStyle('section',fontName='SansBold',fontSize=7.8,leading=10.2,textColor=muted,spaceAfter=4,keepWithNext=True),
     'cell':ParagraphStyle('cell',fontName='Serif',fontSize=9.0,leading=12.2,textColor=ink),
     'head':ParagraphStyle('head',fontName='SansBold',fontSize=8.2,leading=11,textColor=blue),
     'source':ParagraphStyle('source',fontName='Sans',fontSize=8.2,leading=11.3,textColor=ink,spaceAfter=3),
    }
    story=[]; src=fitz.open(OLD_PDF); cases={c['id']:c for c in d['cases']}
    model=d['analytical_framework']['loss_form_model']; forms={f['id']:f for f in model['forms']}
    def P(s,style='body',raw=False):return Paragraph(s if raw else escape(str(s)),styles[style])
    def add(s,st='body',raw=False):story.append(P(s,st,raw))
    def h(s):add(s,'h2')
    def start(k,title,break_=True):
        if k.startswith('Appendix C'):story.append(PageBreak())
        else:story.append(Spacer(1,11))
        story.append(RedMark());add(k.upper(),'section');add(title,'h1')
    def B(page,i):
        b=src[page-1].get_text('dict')['blocks'][i];return ' '.join(''.join(x['text'] for x in l['spans']).strip() for l in b['lines']).strip()
    def paras(page,*ids):
        for i in ids:add(B(page,i))
    def refpara(ids):
        return P('Evidence register: '+', '.join(f'<link href="#{escape(cid)}" color="#1f3a68">{escape(cid)}</link>' for cid in ids),'small',True)
    def refs(ids):
        story.append(refpara(ids))
    def case_heading(cid,title=None):
        return P(f'<a name="{escape(cid)}"/>'+escape(cid+('  |  '+title if title else '')),'h2',True)
    def case_label(cid):
        item=model['case_crosswalk'][cid]; c=cases[cid]
        return P(forms[item['form_id']]['name']+' / '+c['evidence_label_v3_1'],'label')
    def case(cid,page,indices):
        c=cases[cid]
        items=[case_heading(cid,c['title']),case_label(cid)]
        items.extend(P(B(page,i)) for i in indices)
        items.append(refpara(c['canonical_source_ids']))
        # Keep a direct section heading with its first case, and the case with its evidence.
        if story and isinstance(story[-1],Paragraph) and story[-1].style.name=='h1':
            prefix=[]
            while story and (isinstance(story[-1],RedMark) or (isinstance(story[-1],Paragraph) and story[-1].style.name in ('h1','section'))):
                prefix.insert(0,story.pop())
            items=prefix+items
        story.append(KeepTogether(items))
    def table(headers,rows,widths=None):
        data=[[P(x,'head') for x in headers]]+[[P(x,'cell') for x in r] for r in rows]
        t=Table(data,colWidths=widths or [CW/len(headers)]*len(headers),repeatRows=1,hAlign='LEFT')
        t.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),3),('RIGHTPADDING',(0,0),(-1,-1),6),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),('LINEBELOW',(0,0),(-1,0),.9,blue),('LINEBELOW',(0,1),(-1,-1),.38,rule)]))
        if len(rows)<=7:
            items=[t,Spacer(1,11)]
            prefix=[]
            while story and (isinstance(story[-1],RedMark) or (isinstance(story[-1],Paragraph) and story[-1].style.name in ('h1','h2','section'))):
                prefix.insert(0,story.pop())
            story.append(KeepTogether(prefix+items))
        else:story.extend([t,Spacer(1,11)])
    # Editorial line art: the same dark blue and coral as the reference essay.
    # A red mark denotes the actual missing or conflicting element, not a verdict.
    class RedMark(Flowable):
        def __init__(self):super().__init__();self.width=31;self.height=11;self.keepWithNext=True
        def draw(self):
            c=self.canv;c.setStrokeColor(orange);c.setLineWidth(2.6);c.line(0,5,30,5)
    class Art(Flowable):
        def __init__(self,kind,rows=None):
            super().__init__();self.kind=kind;self.rows=rows or [];self.width=CW
            self.height={'cover':152,'routes':204,'comparison':125,'bar':139,'epss':177,'instructions':153,'chain':338,'kevfork':201,'aliasfork':208,'evidence':64,'pilotflow':94,'lossforms':440,'mechanisms':228}.get(kind,110+max(0,len(self.rows)-1)*84)
        def label(self,s,x,y,w=100,colour=None,sz=8.2):
            st=ParagraphStyle('fig',fontName='Sans',fontSize=sz,leading=sz+2.6,textColor=colour or blue,alignment=1)
            p=Paragraph(escape(str(s)),st);_,h=p.wrap(w,100);p.drawOn(self.canv,x-w/2,y-h)
        def pen(self,red=False,weight=1.15):
            c=self.canv;c.setLineWidth(weight);c.setStrokeColor(orange if red else blue);c.setFillColor(orange if red else blue)
        def line(self,x,y,x2,y2,red=False,dash=False,arrow=False):
            c=self.canv;self.pen(red);c.setDash(2.8,2.2) if dash else c.setDash();c.line(x,y,x2,y2);c.setDash()
            if arrow:
                import math
                a=math.atan2(y2-y,x2-x)
                for da in (-.48,.48):c.line(x2,y2,x2-5*math.cos(a+da),y2-5*math.sin(a+da))
        def dot(self,x,y,r=3.1,red=False,fill=True):
            self.pen(red);self.canv.circle(x,y,r,stroke=1,fill=int(fill))
        def doc(self,x,y,redline=False,stack=False):
            c=self.canv;self.pen()
            if stack:
                for off in (9,5):c.rect(x-17+off,y-24+off,34,48,stroke=1,fill=0)
            c.setFillColor(colors.white);c.roundRect(x-19,y-25,35,48,1.3,fill=1,stroke=1)
            for i,l in enumerate((21,21,21,14)):
                self.pen(redline and i==2);c.line(x-12,y+13-i*10,x-12+l,y+13-i*10)
        def db(self,x,y,red=False):
            c=self.canv;self.pen(red);c.ellipse(x-19,y+13,x+19,y+26,stroke=1,fill=0)
            c.line(x-19,y+19,x-19,y-23);c.line(x+19,y+19,x+19,y-23)
            for yy in (5,-9,-23):c.arc(x-19,y+yy-6,x+19,y+yy+6,180,180)
        def display(self,x,y,red=False,number=None):
            c=self.canv;self.pen(red);c.roundRect(x-24,y-17,48,35,2,stroke=1,fill=0);c.line(x,y-17,x,y-25);c.line(x-12,y-25,x+12,y-25)
            if number is not None:
                c.setFont('SansBold',12);c.drawCentredString(x,y-4,str(number))
            else:
                for i,l in enumerate((17,27,21)):c.line(x-15,y+9-i*9,x-15+l,y+9-i*9)
        def box(self,x,y,red=False):
            c=self.canv;self.pen(red);c.rect(x-17,y-15,34,30,stroke=1,fill=0);c.line(x-17,y+15,x,y+24);c.line(x+17,y+15,x,y+24);c.line(x,y+24,x,y-4);c.line(x-17,y-15,x,y-4);c.line(x+17,y-15,x,y-4)
        def check(self,x,y,red=False):
            self.pen(red);c=self.canv;c.circle(x,y,18,stroke=1,fill=0);c.line(x-9,y,x-2,y-7);c.line(x-2,y-7,x+10,y+8)
        def circlecross(self,x,y,red=True):
            self.pen(red);c=self.canv;c.circle(x,y,8,stroke=1,fill=0);c.line(x-3.5,y-3.5,x+3.5,y+3.5);c.line(x-3.5,y+3.5,x+3.5,y-3.5)
        def draw(self):
            c=self.canv;w=self.width;cols=[w*.16,w*.50,w*.84]
            if self.kind=='cover':
                c.setStrokeColor(rule);c.setLineWidth(.55);c.rect(0,10,w,self.height-14,stroke=1,fill=0)
                y=94;self.doc(cols[0],y,redline=True,stack=True);self.db(cols[1],y)
                self.display(cols[2],y)
                self.line(cols[0]+28,y,cols[1]-27,y,dash=True,arrow=True)
                self.line(cols[1]+27,y,cols[2]-27,y,dash=True,arrow=True)
                self.dot((cols[1]+cols[2])/2,y,4.2,True)
                self.label('Source information',cols[0],48,112);self.label('Transfer / processing',cols[1],48,121);self.label('Recipient representation',cols[2],48,106)
                self.label('At a handoff, meaning, completeness or currency can change.',w/2,24,w-15,muted,7.8)
            elif self.kind=='lossforms':
                # Five rows use a visual example, a definition and direct links to matching case entries.
                # All symbols depict possible mechanisms, not observations.
                def mini_doc(x,y,lines,red_at=()):
                    self.pen();c.roundRect(x-14,y-20,28,40,1.3,fill=0,stroke=1)
                    for i,l in enumerate(lines):
                        self.pen(i in red_at,1.4);c.line(x-9,y+10-i*9,x-9+l,y+10-i*9)
                def leftpara(raw,x,y,width,sz=8.3,colour=None,bold=False):
                    sty=ParagraphStyle('figureText',fontName='SansBold' if bold else 'Sans',fontSize=sz,leading=sz+3,textColor=colour or blue)
                    p=Paragraph(raw,sty);_,h=p.wrap(width,100);p.drawOn(c,x,y-h);return y-h
                for i,f in enumerate(model['forms']):
                    top=self.height-4-i*87; y=top-34; x0=31;x1=96
                    left,right=('Publication A','Publication B') if f['id']=='representation' else ('Upstream','Device') if f['id']=='delivery' else ('Reference','Recipient')
                    self.label(left,x0,top-1,65,muted,6.8);self.label(right,x1,top-1,65,muted,6.8)
                    if f['id']=='temporal':
                        mini_doc(x0,y,[16,12,17],(1,));mini_doc(x1,y,[16,17,17])
                        self.line(x0+17,y,x1-17,y,dash=True,arrow=True)
                        self.dot((x0+x1)/2,y,3.8,True)
                        self.label('v2',x0,y-23,50,orange,7.2);self.label('v1',x1,y-23,50,orange,7.2)
                    elif f['id']=='semantic':
                        for j,x in enumerate((x0,x1)):
                            self.line(x-16,y-7,x+16,y-7);self.line(x-16,y-10,x-16,y-4);self.line(x+16,y-10,x+16,y-4)
                            self.line(x-12,y+5,x+(3 if j==0 else 13),y+5,red=j==1)
                            self.dot(x-12,y+5,2,j==1);self.dot(x+(3 if j==0 else 13),y+5,2,j==1)
                        self.line(x0+19,y,x1-20,y,arrow=True)
                        self.label('Affected range',x0,y-19,64,blue,6.7);self.label('Broader range',x1,y-19,64,orange,6.7)
                    elif f['id']=='instruction':
                        mini_doc(x0,y,[16,16,14]);mini_doc(x1,y,[16,16])
                        self.line(x0+17,y,x1-17,y,arrow=True)
                        self.pen(True,1.25);c.setDash(2,2);c.line(x1-9,y-8,x1+5,y-8);c.setDash()
                        self.label('3 steps',x0,y-23,60,blue,7.0);self.label('2 steps',x1,y-23,60,orange,7.0)
                    elif f['id']=='representation':
                        mini_doc(x0,y,[16,17,12]);mini_doc(x1,y,[16,7,12],(1,))
                        self.line(x0+17,y,x1-17,y,dash=True)
                        self.circlecross((x0+x1)/2,y)
                        self.label('Record A',x0,y-23,66,blue,7.0);self.label('Record B',x1,y-23,66,orange,7.0)
                    else:
                        self.box(x0,y);self.display(x1,y,True);self.line(x0+22,y,x1-25,y,dash=True);self.circlecross((x0+x1)/2,y)
                        self.label('Fix available',x0,y-29,66,blue,6.9);self.label('Fix absent',x1,y-29,66,orange,6.9)
                    x=144; ww=w-x-3
                    bottom=leftpara(escape(f['name']),x,top-2,ww,10.5,navy,True)
                    bottom=leftpara(escape(f['description']),x,bottom-3,ww,8.4)
                    # Direct link on every primary case ID; retain original evidence ladder.
                    links=', '.join(f'<link href="#{escape(cid)}" color="#1f3a68"><u>{escape(cid)}</u></link>' for cid in f['primary_case_ids'])
                    bottom=leftpara('Cases: '+links,x,bottom-4,ww,7.25)
                    assert bottom>=top-84, f['name']
                    if i<4:c.setStrokeColor(rule);c.setLineWidth(.55);c.line(0,top-85,w,top-85)
            elif self.kind=='mechanisms':
                # Schematic mechanisms, not six established outcomes. Red dots identify discrepancies.
                for i,(name,desc,_) in enumerate(DIMENSION_EVIDENCE):
                    j=i%3;k=i//3; x=w*(j+.5)/3; top=self.height-k*114-5; y=top-32
                    a=x-32;b=x;c0=x+32
                    if name=='Loss':
                        self.dot(a,y,5);self.dot(c0,y,5,True);self.line(a+7,y,c0-7,y,arrow=True)
                    elif name=='Propagation':
                        for xx in (a,b,c0):self.dot(xx,y,5,True)
                        self.line(a+7,y,b-7,y,arrow=True);self.line(b+7,y,c0-7,y,arrow=True)
                    elif name=='Amplification':
                        self.dot(a,y,5,True)
                        for yy in (y+15,y-15):self.dot(c0,yy,5,True);self.line(a+7,y,c0-7,yy,arrow=True)
                    elif name=='Accumulation':
                        self.dot(a,y+13,5,True);self.dot(a,y-13,5,True)
                        self.line(a+6,y+13,b-6,y,arrow=True);self.line(a+6,y-13,b-6,y,arrow=True)
                        self.dot(b,y,5,True);self.dot(c0-5,y+5,4,True);self.dot(c0+5,y-5,4,True);self.line(b+8,y,c0-12,y,arrow=True)
                    elif name=='Persistence':
                        for xx in (a,b,c0):self.dot(xx,y,5,True)
                        self.line(a+7,y,b-7,y,dash=True,arrow=True);self.line(b+7,y,c0-7,y,dash=True,arrow=True)
                        self.label('time',b,y-10,52,muted,6.7)
                    elif name=='Recovery':
                        self.dot(a,y,5,True);self.line(a+7,y,c0-18,y,arrow=True);self.check(c0,y)
                    self.label(name,x,top-63,w/3-14,navy,8.6)
                    self.label(desc,x,top-79,w/3-15,muted,7.3)
            elif self.kind=='routes':
                # Two routes are shown separately, since software and advisory information do not necessarily travel together.
                y1=167;y2=83
                self.doc(cols[0],y1);self.db(cols[1],y1);self.display(cols[2],y1)
                self.box(cols[0],y2);self.box(cols[1],y2);self.check(cols[2],y2)
                for y in (y1,y2):
                    self.line(cols[0]+27,y,cols[1]-27,y,arrow=True)
                    self.line(cols[1]+27,y,cols[2]-27,y,arrow=True)
                self.label('Discover / validate',cols[0],y1-28,115,sz=7.7)
                self.label('Register / enrich',cols[1],y1-28,115,sz=7.7)
                self.label('Distribute / ingest',cols[2],y1-28,115,sz=7.7)
                self.label('Develop / test fix',cols[0],y2-28,115,sz=7.7)
                self.label('Release / deliver',cols[1],y2-28,115,sz=7.7)
                self.label('Verify / reassess',cols[2],y2-28,115,sz=7.7)
                self.label('Assess, decide, instruct, execute and match assets across both routes.',w/2,14,w-12,muted,7.8)
            elif self.kind=='chain':
                # Directed functional map, not a claim that one recipient traverses every node.
                # Place the information and fix routes on separate rows; converge at the asset.
                x0=w*.13; x1=w*.43; x2=w*.73; right=w-7
                def node(x,y,t,sub,kind='doc',red=False):
                    self.pen(red);c.setFillColor(colors.white)
                    c.roundRect(x-53,y-22,106,44,4,fill=1,stroke=1)
                    self.label(t,x,y+14,100,orange if red else blue,8.0)
                    self.label(sub,x,y-2,100,muted,6.8)
                node(w/2,305,'Discovery / reporting','N01-N03 · validate scope')
                node(x0+10,235,'Record / enrich','N05-N08')
                node(x2,235,'Develop / test fix','N04')
                self.line(w/2-30,283,x0+10,258,arrow=True)
                self.line(w/2+30,283,x2,258,arrow=True)
                node(x0+10,165,'Distribute / ingest','N09')
                node(x2,165,'Release / deliver','N14')
                self.line(x0+10,213,x0+10,188,arrow=True)
                self.line(x2,213,x2,188,arrow=True)
                node(w/2,98,'Match assets / assess','N10-N11')
                self.line(x0+10,143,w/2-40,121,arrow=True)
                self.line(x2,143,w/2+40,121,arrow=True)
                # Show local operational sequence as a row, not a single merged stage.
                xs=[w*.14,w*.50,w*.82]
                for x,t,sub in zip(xs,['Decide / instruct','Execute','Verify / reassess'],['N12-N13','N15','N16-N17']):
                    node(x,29,t,sub)
                self.line(w/2-40,76,xs[0],52,arrow=True)
                self.line(xs[0]+53,29,xs[1]-53,29,arrow=True)
                self.line(xs[1]+53,29,xs[2]-53,29,arrow=True)
                # Feedback may trigger reconsideration/re-ingestion; dashed to indicate optional path.
                self.line(xs[2]+53,29,right,29,dash=True)
                self.line(right,29,right,305,dash=True)
                self.line(right,305,w/2+54,305,dash=True,arrow=True)
                c.setFont('Sans',7.0);c.setFillColor(muted);c.drawRightString(right-3,293,'feedback')
                self.dot(x0+10,199,3.8,True)
                self.dot(w/2-57,128,3.8,True)
                self.label('Information route',x0+10,278,108,blue,7.6)
                self.label('Software route',x2,278,108,blue,7.6)
            elif self.kind=='kevfork':
                # A modeled importer, not observed production behavior.
                self.doc(w*.50,162,redline=True)
                self.label('KEV revision · count 1,815 unchanged',w*.50,131,w-6,blue,8)
                self.label('Existing field: Unknown → Known',w*.50,119,w-6,orange,8)
                self.line(w*.5-12,106,w*.24,79,arrow=True)
                self.line(w*.5+12,106,w*.76,79,arrow=True)
                self.db(w*.24,55)
                self.db(w*.76,55,True)
                self.label('Full refresh',w*.24,23,w*.45,blue,8)
                self.label('Count-triggered refresh',w*.76,23,w*.45,blue,8)
                self.label('Known',w*.24,11,w*.45,blue,8)
                self.label('Old value retained: Unknown',w*.76,11,w*.47,orange,7.5)
            elif self.kind=='aliasfork':
                self.doc(w*.50,173)
                self.label('Seeded alias relationship',w*.50,143,w-4,blue,8)
                self.line(w*.5-16,130,w*.23,104,arrow=True)
                self.line(w*.5+16,130,w*.77,104,arrow=True)
                self.db(w*.23,79);self.db(w*.77,79,True)
                self.label('NVD record: 0.70288',w*.23,48,w*.46,blue,8)
                self.label('GHSA alias: 0.02099',w*.77,48,w*.46,orange,8)
                self.line(w*.23,35,w*.23,25,arrow=True)
                self.line(w*.77,35,w*.77,25,arrow=True)
                self.label('1 policy violation',w*.23,14,w*.47,orange,8)
                self.label('0 policy violations',w*.77,14,w*.47,blue,8)
            elif self.kind=='evidence':
                # Distinguish observation from escalating claims. Dotted lines indicate further evidence required.
                labs=[('Recorded','difference'),('Relevant','loss'),('Consequence','/ decision'),('Action /','verified outcome')]
                xx=[w*(.125+.25*i) for i in range(4)]
                for i,(x,lab) in enumerate(zip(xx,labs)):
                    self.dot(x,49,6,i>0,fill=(i==0))
                    self.label(' '.join(lab),x,31,w*.24,orange if i>0 else blue,7.7)
                for i in range(3):self.line(xx[i]+8,49,xx[i+1]-8,49,dash=True,arrow=True)
            elif self.kind=='pilotflow':
                xs=[w*.12,w*.37,w*.63,w*.88]
                self.doc(xs[0],57);self.db(xs[1],57);self.doc(xs[2],57,True);self.check(xs[3],57)
                for i in range(3):self.line(xs[i]+26,57,xs[i+1]-26,57,dash=i==2,arrow=True)
                for x,t in zip(xs,('Discover identifiers','Capture and hash','Compare versions','Review evidence')):self.label(t,x,24,w*.24,blue,7.2)
                self.dot((xs[2]+xs[3])/2,57,3.1,True)
            elif self.kind=='comparison':
                self.doc(w*.23,85);self.doc(w*.77,85,redline=True)
                self.line(w*.33,85,w*.67,85,dash=True);self.circlecross(w*.50,85)
                self.label('NVD revised score: 3.3',w*.23,51,w*.42)
                self.label('GitHub label: LOW; vector: 9.8',w*.77,51,w*.42,orange)
                self.label('Different published representations; correctness and cause not resolved.',w/2,22,w-12,muted,7.7)
            elif self.kind=='bar':
                labels=[('New IDs only',39),('Version-triggered',5),('Count-triggered',4),('Count or version',2),('Full refresh',0)]
                x0=136;span=w-x0-32
                c.setFont('Sans',8.4)
                for i,(name,v) in enumerate(labels):
                    y=114-i*22;self.pen();c.setFont('Sans',8.4);c.drawRightString(x0-10,y-3,name)
                    c.setStrokeColor(rule);c.line(x0,y,x0+span,y)
                    self.pen(v>0);c.setLineWidth(3.2)
                    if v:c.line(x0,y,x0+span*v/42,y);self.dot(x0+span*v/42,y,2.5,v>0)
                    else:self.dot(x0,y,2.7,False,False)
                    c.setFont('SansBold',8.7);c.drawString(x0+span*v/42+7,y-3,str(v))
                c.setFont('Sans',7.4);c.setFillColor(muted);c.drawString(x0,7,'0');c.drawRightString(x0+span,7,'42 snapshots')
            elif self.kind=='epss':
                x0=35;x1=w-25;y0=33;y1=139
                c.setFont('Sans',7.7)
                for val in (0,.4,.8):
                    y=y0+val/.8*(y1-y0);c.setStrokeColor(orange if val==.4 else rule);c.setLineWidth(.8);c.setDash(3,3) if val==.4 else c.setDash();c.line(x0,y,x1,y);c.setDash();c.setFillColor(muted);c.drawRightString(x0-5,y-3,f'{val:.1f}')
                dates=['2 Sep','3 Sep','4 Sep','24 Sep','25 Oct']; values=[.02099,.11042,.36257,.07056,.70288]
                # Equally spaced categorical positions; not a continuous daily curve.
                xx=[x0+20+i*(x1-x0-40)/4 for i in range(5)]
                for i,(x,v,label) in enumerate(zip(xx,values,dates)):
                    y=y0+v/.8*(y1-y0);self.dot(x,y,3.8,v>.4);self.pen(v>.4);c.setFont('SansBold',8);c.drawCentredString(x,y+7,f'{v:.5f}');c.setFont('Sans',8);c.setFillColor(muted);c.drawCentredString(x,16,label)
                self.label('Recorded dates (not equally spaced in time)',w/2,11,w-10,muted,7.2)
            elif self.kind=='instructions':
                for x in (w*.25,w*.75):self.doc(x,108)
                self.label('Decision guide',w*.25,75,w*.42);self.label('Hunting guide recovery',w*.75,75,w*.42)
                for i,(left,right) in enumerate((('Both updates named','One CVE named'),('Check last boot time','Restart check not explicit'),('Recovery conditions stated','Conditions not explicit'))):
                    y=43-i*17;self.dot(w*.04,y,2.2);self.pen();c.setFont('Sans',7.2);c.drawString(w*.04+8,y-2,left)
                    self.pen(True);x=w*.55;c.line(x-2.6,y-2.6,x+2.6,y+2.6);c.line(x-2.6,y+2.6,x+2.6,y-2.6);c.setFont('Sans',7.2);c.drawString(x+9,y-2,right)
                self.line(w*.35,108,w*.65,108,dash=True)
            else:
                for i,row in enumerate(self.rows):
                    y=self.height-40-i*84
                    labels=list(row)
                    if 'Catalog:' in labels[0]:
                        self.doc(cols[0],y);self.db(cols[1],y);self.doc(cols[2],y,True)
                    elif 'CNA' in labels[0]:
                        for j,x in enumerate(cols):self.dot(x,y,5,j==2,False)
                    elif labels[0].startswith('Upstream'):
                        self.box(cols[0],y) if i==0 else self.doc(cols[0],y)
                        self.box(cols[1],y,True) if i==0 else self.doc(cols[1],y,True)
                        self.display(cols[2],y,i==0) if i==0 else self.circlecross(cols[2],y)
                    elif labels[0].startswith('Suppression') or labels[0].startswith('Second scan'):
                        self.doc(cols[0],y);self.db(cols[1],y);self.display(cols[2],y,True,'1' if i else None)
                    else:
                        self.doc(cols[0],y);self.db(cols[1],y);self.display(cols[2],y,True)
                    for j in (0,1):self.line(cols[j]+28,y,cols[j+1]-28,y,dash=j==1,arrow=True)
                    for j,s in enumerate(row):self.label(s,cols[j],y-29,w/3-9,orange if j==2 else blue,7.7)
    def figure(kind,caption=None,rows=None,heading=None):
        items=([P(heading,'h2')] if heading else [])+[Spacer(1,8),Art(kind,rows),Spacer(1,6)]
        if caption:items.append(P(caption,'caption'))
        story.append(KeepTogether(items));story.append(Spacer(1,6))
    def diagram(rows,caption):
        figure('routes' if rows[0][0].startswith('N01') else 'flow',caption,rows)
    story.append(Spacer(1,16))
    add('Security Information<br/>Loss','title',True)
    add('How security information changes between discovery and verified outcome','subtitle')
    add('Research dossier 3.1  |  Technical review draft','section')
    add('A vulnerability may be identified, described and fixed before the organizations that use the affected software can act. Researchers, vendors, advisory services, threat feeds and scanners exchange information about the same issue. The receiving security team must determine which assets are affected, what action is necessary and whether it worked. A field can change meaning along the way. A prerequisite can disappear. An earlier version can remain in use after the source has been corrected.','lead')
    figure('cover')
    add('Security Information Loss (SIL) concerns the accuracy, completeness, applicability and currency of security-relevant facts and instructions as they cross technical and organizational boundaries. An observed difference is a reason to investigate. A legitimate revision, a scope difference or an unavailable source is not proof of loss.')
    add('Evidence cutoff: 20 December 2026 UTC. Edition: 21 December 2026. Thirteen case studies, one comparative study and one cross-consumer trace. Author-side research; not peer reviewed or independently replicated.','small')
    start('01 / The security chain','From discovery to verified security state')
    paras(4,3)
    figure('chain','Seventeen functions grouped by the information route, software route and local action. The solid arrows show possible handoffs, the dashed arrow a possible feedback path; red marks indicate places to test, not demonstrated failures.')
    add('Researchers and vendors establish scope and disclose evidence. Advisory registers, aggregators and threat feeds publish and enrich records; scanners match them to assets. Security teams assess, prioritize, coordinate and verify action. The information route can be current while software delivery is incomplete. A fix can reach a device while a recipient retains an earlier advisory. Both routes meet at the asset and its assessment. Verification may trigger reassessment or correction.')
    add('The full function definitions and case placements are in Appendix B.','small')
    start('02 / Loss forms','Five forms of loss and discrepancy')
    add('The first three forms describe ways in which data or instructions may lose accuracy, meaning or currency. Representation divergence and delivery gaps are related phenomena; they require separate evidence before attributing information loss.')
    figure('lossforms','Illustrative handoffs. Red marks the differing, missing or outdated element. Case links identify the primary research question, not a confirmed loss in every case. The categories can overlap.')
    start('02 / Mechanisms','How discrepancies travel and persist')
    add('A discrepancy at one point can enter later representations, combine with a new discrepancy or remain after correction. Each mechanism needs its own evidence.')
    figure('mechanisms','Schematic possibilities. A branching arrow indicates a test for attributable effects, not a measured multiplier.')
    table(['Mechanism','Evidence across cases'],[[n,e] for n,_,e in DIMENSION_EVIDENCE],[110,CW-110])
    add('The distinctive research question is how the same field or instruction changes across source, recipient, local decision and verified outcome. A discrepancy identified in two tools may come from independent revision events or shared data. Counting both as independent effects would overstate what has been demonstrated.')
    start('02 / Evidence and method','Following the same fact')
    add('Tracking a field and version across source records, recipient representations and policy evaluations helps locate where a revision is transferred, missed or retained. The approach also follows the software route to the device where the evidence permits.')
    add('The unit of analysis is a security-relevant field or instruction, its source version, the recipient representation and the observation time. For software delivery the relevant fix and device or package state are included. A case may span several functions without demonstrating the causal relation between all of them.')
    figure('evidence','Evidence must be established separately at each step. An observed discrepancy alone does not establish a downstream decision or outcome.')
    add('Cases were selected for their mechanisms, not sampled to estimate prevalence. Observation times are distinct from source edit, ingestion and recovery times. Shared records are not independent confirmations. A discrepancy is assessed against a relevant reference, accounting for scoring semantics, applicability and document purpose.')
    add('Evidence types: preserved source observations, author-run replays, external tests or reports, modeled consumers and unresolved conflicts. Those categories mark the evidential limits of each case.')
    paras(3,13,14)
    start('03 / Origin and scope','Discovery, validation and source maintenance')
    paras(6,3);case('SIL-003',6,[5]);case('SIL-004',6,[8]);case('SIL-006',6,[11]);paras(6,13)
    start('04 / Representation','Publication, enrichment and scoring')
    case('SIL-009',7,[4])
    figure('comparison','Published scoring representations may disagree; the drawing does not determine which score is correct.')
    table(['Recorded date','Representation','Value'],[['25 Aug 2023','GitHub vector','9.8'],['5 Sep 2023','NVD revised vector','3.3'],['21 Mar 2024','GitHub label / vector','LOW / 9.8'],['14 Oct 2026','GitHub label / vector','LOW / 9.8']],[112,CW-212,100]);paras(7,11)
    start('05 / Transfer','Distribution, ingestion and persistence')
    case('SIL-001',8,[4,6])
    figure('kevfork','Modeled rules for the 8 December field revision. The count-triggered rule waits for a count change; a full refresh takes the new value. The comparison is not an observed deployed importer.')
    add('The 42-snapshot reconstruction found 104 field edits: 92 whitespace-only and 12 other edits, across 85 unique revised CVE IDs. Two CSV/JSON pairs differed in membership and one differed only in whitespace.')
    figure('bar',B(8,20),heading='Divergent snapshots under five modeled import rules')
    start('05 / Transfer continued','Revisions, removals and alert persistence')
    add(B(9,3).replace('are retained observations, not freshly replayed here.', 'were verified against five pinned mirror snapshots.'))
    table(['Transition','Added','Revised','Removed','Count'],[[f"{x['from'][5:]} to {x['to'][5:]}",str(len(x['added'])),str(len(x['revised'])),str(len(x['removed'])),f"{x['before_count']} → {x['after_count']}"] for x in d['edition_3_1_replay']['kev']['transitions']],[110,65,65,68,CW-308])
    add('Exact pinned snapshot replay, not an observed deployed importer. The full per-ID changes, URLs, source times and hashes are in the JSON.','small')
    h(B(9,4));paras(9,5,6)
    diagram([['Catalog: 13 Oct due date','Refreshed data: 13 Oct','Open issue: 2 Oct due date']],B(9,10))
    case('SIL-011',9,[12])
    start('06 / Applicability','Asset matching and policy evaluation')
    case('SIL-007',10,[4]);case('SIL-008',10,[7])
    diagram([['10 Jun: CNA revision','27 Jul: NVD CPE event','24 Aug: Wazuh report'],['13 Aug: CNA revision','15 Sep: curator PR','20 Sep: Grype scan report']],B(10,15))
    story.extend([case_heading('TRACE-001','Cross-consumer trace'),case_label('TRACE-001')]);paras(10,16);refs(cases['TRACE-001']['canonical_source_ids'])
    start('06 / Policy continued','A reproduced policy mechanism')
    case('SIL-010',11,[4]);add('CVE-2026-48710. FIRST historical time series confirms the earlier and later values, with three intervening changes.','body')
    figure('epss','Five points from the verified FIRST series. Spacing here is categorical, not an elapsed-time axis; the dashed line is the replay policy threshold.')
    figure('aliasfork','Rising-score condition in the isolated component replay (EPSS > 0.4). The seeded alias relationship and policy configuration are test conditions, not measurements of deployed policy behavior.')
    add('At the reported 30 October observation, the date on which the old score was last observed was 58 days earlier. Actual cache staleness duration was not measured. The series verifies score revision, not a decision or operational outcome.')
    table(['Replay condition','NVD only','GHSA only','Both'],[['Baseline 0.02099','0','0','0'],['Rise to 0.70288','1','0','1'],['Fresh GHSA control','—','1','—'],['Synthetic fall to 0.10','0','1','—']],[CW-195,65,65,65])
    add('The counts show violations of EPSS > 0.4. The falling score and alias relationships are synthetic. Version 5 documents read-time alias resolution (SRC-P64). We have not tested full-system behavior.');paras(11,19)
    start('07 / Instructions and action','From guidance to recovery')
    case('SIL-002',12,[4])
    figure('instructions','Document comparison: the three differences recorded in the recovery guidance. The drawing does not establish that an operator missed a step.')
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
    story.extend([case_heading('STUDY-001'),case_label('STUDY-001')]);paras(15,3)
    table(['Stratum','Sample','Excluded','Match','Diff.'],[['Unreviewed Nov','100','25','68','7'],['Unreviewed Dec','100','23','62','15'],['Reviewed Nov','100','25','74','1'],['Reviewed Dec','100','29','71','0'],['Older Aug 2023','100','1','84','15']],[CW-240,60,60,60,60]);paras(15,10,11);refs(cases['STUDY-001']['canonical_source_ids'])
    start('10 / Synthesis','Where information changes and persists')
    add('The cases locate discrepancies and corrections at specific positions in the chain. Source revisions, reports of consumer behavior and controlled replays address different questions. None establishes a complete causal path to a compromised system. The mechanism comparison above records both findings and unresolved links.')
    paras(16,10);h(B(16,11));paras(16,12)
    start('10 / Research priorities','From representation to verified outcome')
    table(['Research gap','Decisive next test'],[['Discovery / reporting','Follow a selected disclosure from technical evidence to published scope.'],['Source maintenance','Trace release-to-record reconciliation with actual workflow evidence.'],['Distribution','Obtain recipient ingestion logs and compare complete record revisions.'],['Matching / assessment','Rebuild historical scanner databases; run full Dependency-Track versions with controlled fixtures.'],['Instruction / execution','Compare IIS recovery checklists and redacted operator verification records.'],['Verification / reassessment','Run minimal SARIF and metrics tests; trace actual reopened decisions and verified asset states.']],[150,CW-150]);paras(17,10);h('Conclusion');paras(17,12)
    start('11 / NGBSE live evidence','Two verified pilots')
    add('The searches identify recent source revisions and follow references to alternate representations. The comparison records specific changed fields, positive controls and unresolved gaps. The two preserved pilots supply dated checks; they do not establish superiority over ordinary notes.')
    figure('pilotflow','The pilot follows a candidate from identifier discovery to preserved source, version comparison and review. A failed retrieval stays an access gap; model output is not evidence.')
    pilots=d['edition_3_1_replay']['pilots']
    table(['Measure','Primary NGBSE / notes','Supplementary NGBSE / notes'],[[k.replace('_',' '),f"{pilots[0]['ngbse_counts'][k]} / {pilots[0]['notes_counts'][k]}",f"{pilots[1]['ngbse_counts'][k]} / {pilots[1]['notes_counts'][k]}"] for k in ('new_current_findings','candidate_findings','confirmed_prior_findings','new_parties_and_relations','open_questions','negative_results','limitations')],[CW-230,115,115])
    for p in pilots:
        h(f"CI {p['ci_run']}  |  {p['role']}")
        add(' / '.join(f"{r['run']}: {r['events']} journal events, {r['captures']} capture hashes checked" for r in p['verification']),'small')
        add('Archive SHA-256: '+p['sha256'],'small');refs([f"SRC-RUN-{p['ci_run']}"])
    add('Both arms use some of the same mechanisms and ran within close, non-independent windows. The findings establish dated differences in representations. They do not establish information loss, verified consequences, prevalence or superiority.')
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
                form=model['pilot_revision_crosswalk'][f['canonical_source_id']]['form_id']
                question='Semantic scope' if form=='semantic' else 'Representation'
                rows.append([ident+' / '+f['canonical_source_id'],f['event_date'][:10],status+'; '+question+'; '+fields])
        table(['Advisory / source ID','UTC event date','Recorded change'],rows,[146,88,CW-234])
        add('The form labels identify fields to investigate (semantic scope or representation), not demonstrated loss. All listed records have the review level observed_information_difference. Current entries had a fresh event, a comparison and a counter-check; candidates lacked at least one of these. See the register and JSON for exact source versions and evidence pointers.','small')
    for lim in d['edition_3_1_replay']['limits']:add(lim,'small')
    start('Appendix A / Evidence','Hypotheses, provenance and reproducibility')
    table(['ID','Hypothesis / current evidence'],[[x['id'],x['claim']+' '+x['status'].replace('_',' ')+'.'] for x in d['research_hypotheses']],[50,CW-50])
    add('Evidence provenance: both CI archives were recovered from their printed bytes and verified against their recorded SHA-256 values. Four journals replayed and 433 capture hashes matched. Five pinned CISA KEV snapshots were retrieved and replayed offline. The companion JSON records the original evidence, prior editions, case and source locations and the manifest; archive hashes and reproduction instructions are in V3.1-RELEASE.md.')
    add('Companion evidence register SHA-256: '+sha(NEW_JSON),'small')
    start('Appendix B / Reference model','Functional case placements')
    table(['Function / purpose','Case relevance'],[[n['id']+' '+n['name']+' - '+n['scope'],', '.join(n['case_ids']) or 'Not directly tested'] for n in d['chain_model']['nodes']],[CW-110,110])
    add('These are functional placements, not evidence that every stage failed. Previous differences between stage lists are retained in the JSON history.','small')
    start('Appendix C / Source register','Canonical source register')
    add('Source identifiers reconcile the historical PDF and JSON. Multiple links, mirrored records and grouped identifiers do not establish independent evidence. Historical URLs are retained without claiming new retrieval. CI links identify the preserved archive; source captures and entry predicates are in the JSON.')
    for cid,s in sorted(d['canonical_sources'].items()):
        parts=[f'<a name="{escape(cid)}"/><b>{escape(cid)}</b> &nbsp; {escape(s["title"])}']
        links=s.get('source_urls',[])
        if links:
            parts.append(' '.join(f'<link href="{escape(u,{"\"":"&quot;"})}" color="#1f3a68"><u>record {i}</u></link>' for i,u in enumerate(links,1)))
        else:parts.append(escape('See companion evidence register; no direct URL retained.'))
        if s.get('member_ids'):parts.append('Members: '+escape(', '.join(s['member_ids'])))
        story.append(KeepTogether([P('<br/>'.join(parts),'source',True),Spacer(1,2)]))
    def header(c,doc):
        c.setFont('SansBold',7);c.setFillColor(muted);c.drawString(M+6,H-36,'SECURITY INFORMATION LOSS')
        c.setStrokeColor(rule);c.setLineWidth(.6);c.line(M+6,H-44,W-M-6,H-44)
        c.setFillColor(orange);c.circle(W-M-6,H-34,3,stroke=0,fill=1)
        c.setFillColor(navy);c.setFont('Serif',9);c.drawCentredString(W/2,30,str(doc.page))
    class InvariantCanvas(canvas.Canvas):
        def __init__(self,*args,**kwargs):kwargs['invariant']=1;super().__init__(*args,**kwargs)
    doc=SimpleDocTemplate(str(NEW_PDF),pagesize=A4,leftMargin=M,rightMargin=M,topMargin=62,bottomMargin=54,title='Security Information Loss | Research dossier 3.1',author='EAI / NGBSE',subject='Security information transfer, revision and verification',creator='NGBSE SIL dossier builder 3.1-r3',pageCompression=1)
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
    assert 'what changed in' not in text.lower()
    assert text.index('THE SECURITY CHAIN') < text.index('LOSS FORMS') < text.index('MECHANISMS') < text.index('EVIDENCE AND METHOD') < text.index('NGBSE LIVE EVIDENCE')
    assert 'CISA' not in pdf[0].get_text()
    assert all(n['id'] in text for n in d['chain_model']['nodes'])
    assert sha(NEW_JSON) in text.replace('\n','')
    assert all(cid in text for cid in d['canonical_sources'])
    assert all(n['case_ids']==next(s['pdf_case_links'] for s in d['edition_reconciliation']['stages'] if s['id']==n['id']) for n in d['chain_model']['nodes'])
    links=[x.get('uri') for p in pdf for x in p.get_links() if x.get('uri')]
    expected=set(u for s in d['canonical_sources'].values() for u in s.get('source_urls',[]))
    assert expected<=set(links), f'missing PDF URI annotations: {expected-set(links)}'
    result={'pdf_pages':len(pdf),'case_count':len(d['cases']),'canonical_sources':len(d['canonical_sources']),'unique_source_urls':len(expected),'pdf_uri_annotations':len(links)}
    pdf.close();return result

def pdf_navigation(d):
    import fitz
    with fitz.open(NEW_PDF) as pdf:
        pages=[p.get_text() for p in pdf]
    cases={}
    for c in d['cases']:
        cid=c['id']; pat=re.compile(r'^'+re.escape(cid)+r'(?:\s*\||\s*$)',re.M)
        matches=[i+1 for i,t in enumerate(pages) if pat.search(t)]
        assert matches,cid
        cases[cid]=matches[0]
    start=next(i for i,t in enumerate(pages) if 'Canonical source register' in t and 'APPENDIX C' in t)
    sources={}
    for cid in d['canonical_sources']:
        pat=re.compile(r'^'+re.escape(cid)+r'(?:\s|$)',re.M)
        matches=[i+1 for i,t in enumerate(pages) if i>=start and pat.search(t)]
        assert matches,cid
        sources[cid]=matches[0]
    sections={}
    for i,t in enumerate(pages,1):
        for line in t.splitlines():
            if re.match(r'^(?:0[1-9]|1[01]) / [A-Z]',line) or re.match(r'^APPENDIX [ABC] /',line):
                sections.setdefault(line,i)
    form_pages={}
    for f in d['analytical_framework']['loss_form_model']['forms']:
        matches=[i+1 for i,t in enumerate(pages) if re.search(r'^'+re.escape(f['name'])+r'$',t,re.M)]
        assert matches,f['id']
        form_pages[f['id']]=matches[0]
    return {'case_entry_pages':cases,'canonical_source_pages':sources,'section_entry_pages':sections,'loss_form_entry_pages':form_pages}

def main():
    d=build_data()
    # First composition establishes actual page positions; second composition embeds the final JSON digest.
    write(NEW_JSON,d);build_pdf(d)
    companion=d['edition_reconciliation']['companion_pdf']
    companion.update(pdf_navigation(d))
    write(NEW_JSON,d);build_pdf(d)
    assert all(companion[k]==v for k,v in pdf_navigation(d).items())
    check=validate(d)
    import fitz
    with fitz.open(NEW_PDF) as pdf:
        check['pdf_internal_goto_annotations']=sum(1 for p in pdf for link in p.get_links() if link.get('kind')==fitz.LINK_GOTO)
        assert check['pdf_internal_goto_annotations']>0
        # Resolve the source label under every direct internal annotation.
        resolved=0; case_resolved=0; linked_cases=set()
        for p in pdf:
            for link in p.get_links():
                if link.get('kind')!=fitz.LINK_GOTO:continue
                assert 0<=link['page']<len(pdf)
                label=p.get_textbox(link['from']).strip().rstrip(',')
                matched=[cid for cid in companion['canonical_source_pages'] if cid==label]
                if matched:
                    assert link['page']+1==companion['canonical_source_pages'][matched[0]],label
                    resolved+=1
                elif label in companion['case_entry_pages']:
                    assert link['page']+1==companion['case_entry_pages'][label],label
                    linked_cases.add(label);case_resolved+=1
                else:raise AssertionError(f'Unresolved internal link: {label!r}')
        assert resolved+case_resolved==check['pdf_internal_goto_annotations']
        assert linked_cases==set(companion['case_entry_pages'])
        check['verified_internal_source_targets']=resolved
        check['verified_internal_case_targets']=case_resolved
        check['mapped_loss_forms']=len(companion['loss_form_entry_pages'])
        check['mapped_pilot_revision_entries']=len(d['analytical_framework']['loss_form_model']['pilot_revision_crosswalk'])
        check['mapped_case_entries']=len(companion['case_entry_pages'])
        check['mapped_canonical_source_entries']=len(companion['canonical_source_pages'])
    m={'dossier_version':'3.1','editorial_revision':'3.1-r3','evidence_cutoff_utc':'2026-12-20','edition_date':'2026-12-21','files':{p.name:{'sha256':sha(p),'bytes':p.stat().st_size} for p in [OLD_JSON,OLD_PDF,NEW_JSON,NEW_PDF,Path(__file__),*sorted(INPUT.iterdir())] if p.is_file()},'checks':check,'independent_replication':False}
    write(MANIFEST,m);print(json.dumps(check,indent=2))
if __name__=='__main__':main()
