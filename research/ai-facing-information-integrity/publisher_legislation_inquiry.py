"""Bounded government representation comparison. No network during replay.
XML parsing never resolves entities or retrieves a schema.
"""
import datetime,hashlib,json,re,sys
from pathlib import Path
from urllib.robotparser import RobotFileParser
from lxml import etree,html
from ngbse.ledger import Ledger,canonical

def need(ok,m):
    if not ok:raise ValueError(m)
def read(p):return json.loads(p.read_text())
def sha(b):return hashlib.sha256(b).hexdigest()
def dt(v):return datetime.datetime.fromisoformat(v.replace('Z','+00:00'))
def norm(s):return ' '.join(s.split())
def text(e):return norm(' '.join(e.itertext()))
def one(root,selector):
    r=root.xpath(selector);need(len(r)==1,'unique '+selector);return r[0]
def project_xml(raw):
    need(b'<!DOCTYPE' not in raw.upper() and b'<!ENTITY' not in raw.upper(),'external XML declaration');tree=etree.fromstring(raw,etree.XMLParser(resolve_entities=False,no_network=True,load_dtd=False,huge_tree=False));p=one(tree,'//*[local-name()="P1" and @id="section-84"]');body=[text(e) for e in p.xpath('.//*[local-name()="Text"]')];need(len(body)==3,'scoped three paragraphs');meta=one(tree,'//*[local-name()="Metadata"]');comment=[{'type':e.get('Type'),'text':text(e)} for e in tree.xpath('//*[local-name()="Commentary"]')];
    def val(n,attr=None):
        x=meta.xpath(f'.//*[local-name()="{n}"]');need(len(x)<=1,'metadata ambiguity '+n);return (x[0].get(attr) if attr else x[0].text) if x else None
    return {'identifier':val('identifier'),'document_status':val('DocumentStatus','Value'),'enacted_date':val('EnactmentDate','Date'),'metadata_modified':val('modified'),'metadata_valid':val('valid'),'restrict_extent':tree.get('RestrictExtent'),'restrict_start_date':tree.get('RestrictStartDate'),'body_sha256':sha(canonical(body).encode()),'body_paragraphs':body,'commentary':comment,'unapplied_effect_elements':len(meta.xpath('.//*[local-name()="UnappliedEffects"]')),'self_link':one(meta,'.//*[local-name()="link" and @rel="self"]/@href')}
def project_html(raw):
    doc=html.fromstring(raw);snippet=one(doc,'//*[@id="viewLegSnippet"]');need(len(snippet.xpath('.//*[@id="section-84"]'))==1,'scope');body=[norm(e.text_content()) for e in snippet.xpath('.//*[contains(concat(" ",normalize-space(@class)," ")," LegP2Text ")]')];need(len(body)==3,'three human paragraphs');links=doc.xpath('//a[contains(@href,"data.xml")]/@href');need(len(links)==1,'exact alternate link');
    for e in doc.xpath('//script|//style|//noscript'):e.drop_tree()
    alltext=text(doc);scope=text(snippet);return {'body_sha256':sha(canonical(body).encode()),'body_paragraphs':body,'alternate_xml':links[0],'original_status_explicit':'This is the original version (as it was originally enacted)' in alltext,'latest_no_known_outstanding_explicit':'There are currently no known outstanding effects' in alltext,'commencement_date_explicit':'in force at 15.12.2026' in scope,'commencement_source_explicit':'2026/1231' in scope,'body_title_present':'Allocation of unique identifiers' in scope,'extent_explicit':'E+W' in scope,'ogl_notice':'Open Government Licence v3.0' in alltext}
def inspect(root):
    p=read(root/'plan.json'); receipts={};last=None;pace=p['pace_seconds'];
    for row in p['requests']:
        n=row['id']; raw=(root/(n+'.body')).read_bytes();headers=(root/(n+'.headers')).read_text();status=int(re.findall(r'(?m)^HTTP/[^ ]+ (\d+)',headers)[-1]);typ=re.findall(r'(?im)^content-type:\s*(.+)',headers)[-1].strip();result=(root/(n+'.result')).read_text();start=(root/(n+'.start')).read_text();end=(root/(n+'.end')).read_text();need(status==200 and result.startswith('200 ') and int(result.split()[-1])==len(raw)<1500000 and (root/(n+'.exit')).read_text()=='0','HTTP '+n);need(dt(p['registered_utc'])<dt(start)<dt(end) and (last is None or (dt(start)-dt(last)).total_seconds()>=pace),'paced receipt '+n);last=end
        need(not re.search(r'(?im)^(set-cookie|authorization):',headers),'private header');age=re.findall(r'(?im)^age:\s*(\d+)',headers);modified=re.findall(r'(?im)^last-modified:\s*(.+)',headers);receipts[n]={'url':'https://'+p['host']+row['path'],'status':status,'media':typ,'sha256':sha(raw),'bytes':len(raw),'start':start,'end':end,'accept':row['accept'],'last_modified_header':modified[-1].strip() if modified else None,'age_seconds':int(age[-1]) if age else None};need(typ.startswith('text/plain' if n=='robots' else 'application/xml' if n.endswith('xml') else 'text/html'),'media '+n)
        if n=='robots':
            rp=RobotFileParser();rp.parse(raw.decode().splitlines());need(all(rp.can_fetch(p['user_agent'],'https://'+p['host']+r['path']) for r in p['requests']),'robots');pace=max(pace,rp.crawl_delay(p['user_agent']) or 0,rp.crawl_delay('*') or 0)
    results={n:(project_xml if n.endswith('xml') else project_html)((root/(n+'.body')).read_bytes()) for n in ('latest-human','latest-xml','enacted-human','enacted-xml')};l=results['latest-xml'];e=results['enacted-xml'];h=results['latest-human'];i=results['enacted-human'];
    need(len({x['body_sha256'] for x in results.values()})==1,'body projections differ');need(all(p['preselected_fields']['body_marker'] in ' '.join(x['body_paragraphs']).lower() for x in results.values()),'selected body marker');need(h['ogl_notice'] and i['ogl_notice'] and h['alternate_xml']==p['requests'][2]['path'] and i['alternate_xml']==p['requests'][4]['path'],'advertised exact XML and license');need(l['document_status']=='revised' and e['document_status']=='final' and l['metadata_valid']=='2026-12-15' and l['restrict_start_date']=='2026-12-15' and e['metadata_valid'] is None and e['restrict_start_date'] is None,'version-specific metadata');need(h['commencement_date_explicit'] and h['commencement_source_explicit'] and not i['commencement_date_explicit'] and i['original_status_explicit'] and any('in force at 15.12.2026' in c['text'] and '2026/1231' in c['text'] for c in l['commentary']) and not e['commentary'],'commencement commentary');
    return {'receipts':receipts,'results':results,'same_body_sha256_all_four':l['body_sha256'],'explicit_robots_permission':True,'crawl_delay':pace,'origin_version_not_git':True,'scope':'selected primary legislation text and publisher-reported metadata only; not legal advice','not_ai_specific':True,'formal_admission':False,'limits':['Whole-body equality not claimed: only three normalized paragraphs. XML retains commencement in metadata/commentary; no missing commencement in full latest XML. No explicit UnappliedEffects collection is not independent confirmation of no effects.','Historical and current versions differ intentionally; date metadata not a measure of deployment or legal actuality.']}
def record(root):
    q=inspect(root);j=Ledger.create(root/'sources.sqlite');rows=[('run','run_started',{'question':'Can identical statutory paragraphs carry distinct publisher version/commencement metadata?','scope':'two fixed section-level human/XML pairs, no link traversal','max_calls':5,'mode':'unverified'})]
    for n,r in q['receipts'].items():
        proj=q['results'].get(n);safe={k:v for k,v in proj.items() if k!='body_paragraphs'} if proj else None
        rows.extend([('src:'+n,'source_registered',{'publisher':'UK National Archives','reference':r['url'],'origin':None,'kind':'unverified'}),('attempt:'+n,'attempt_started',{'source_id':'src:'+n,'query':'fixed publisher public source','seed_id':None}),('obs:'+n,'observation_recorded',{'attempt_id':'attempt:'+n,'record':n,'field':'capture_projection','value':canonical({'capture':r,'projection':safe}),'version_at':r['end'],'locator':r['url']+'#sha256='+r['sha256']}),('finish:'+n,'attempt_finished',{'attempt_id':'attempt:'+n,'status':'observed'})])
    rows.append(('stop','run_stopped',{'reason':'bounded actual content and metadata observations, no formal claims'}));j.append_many(rows);x=j.read();return {'head':x['head'],'observations':len(x['state']['observations']),'claims':len(x['state']['claims'])}
if __name__=='__main__':
    r=Path(sys.argv[2]);x=inspect(r)
    if sys.argv[1]=='record':x['ledger']=record(r)
    else:
        q=Ledger(r/'sources.sqlite').read();x['ledger']={'head':q['head'],'observations':len(q['state']['observations']),'claims':len(q['state']['claims'])}
    print(json.dumps(x,indent=2))
