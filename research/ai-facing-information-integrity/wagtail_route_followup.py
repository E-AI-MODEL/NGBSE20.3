"""Reproduce the observed Wagtail route comparison and a local lexical retrieval contrast."""
import hashlib,json,re,sys
from pathlib import Path
from publisher_routes_and_wagtail import read,need,route,MARKERS,mdtext,led,sha,dt,header
from scoped_retrieval import rank
from ngbse.ledger import Ledger

def evaluate(root):
    p=read(root/'plan.json')
    old=(root/'previous-negotiated.body').read_bytes()
    need(sha(old)==p['prior_markdown_sha256'],'prior exact bytes')
    for n,key in [('previous-index.body','prior_index_sha256'),('previous-human.body','prior_human_stored_sha256')]:
        need(sha((root/n).read_bytes())==p[key],'prior route source')
    need(old.count(b'\n## Site Map\n')==1,'one appendix')
    core=old.split(b'\n## Site Map\n',1)[0]+b'\n'
    core_count=len(core.decode().splitlines())
    rec=route(root,p['origin_host'],p['requests'][:2],p['registered_utc'])
    # The third GET returned HTTP 200 but its local body was overwritten after acquisition.
    # Preserve the transport receipt and do not infer content identity from length or old bytes.
    need(not (root/'negotiated.body').exists(),'invalid third body must not enter replay')
    third={'result':(root/'negotiated.result').read_text(),'exit':(root/'negotiated.exit').read_text(),'start':(root/'negotiated.start').read_text(),'end':(root/'negotiated.end').read_text(),'body_status':'lost after local storage error; no comparison'}
    need(all(r['status']==200 for r in rec.values()),'capture status')
    need(third['exit']=='0' and third['result'].split()==['200','https://'+p['origin_host']+p['requests'][2]['path'],'15738'] and (dt(third['start'])-dt(rec['direct']['end'])).total_seconds()>=5 and dt(third['end'])>dt(third['start']),'third transport only')
    th=(root/'negotiated.headers').read_text();need(not re.search(r'(?im)^(set-cookie|authorization):',th),'third headers privacy')
    third['media']=header(th,'content-type')
    third['redacted_headers_sha256']=sha((root/'negotiated.headers').read_bytes())
    need('ai-input=yes' in (root/'robots.body').read_text(),'AI policy')
    bodies={k:(root/(k+'.body')).read_bytes() for k in ('direct',)}
    vals={}
    for k,b in bodies.items():
        m=b.decode();need('CC0 1.0 Universal' in m,'rights')
        vals[k]={'bytes':len(b),'sha256':sha(b),'media':rec[k]['media'],'site_map':m.count('\n## Site Map\n'),'fields':{v:v in mdtext(m.split('## Site Map',1)[0]) for v in MARKERS},'declared_date':re.findall(r'(?m)^last_modified:\s*(.*)$',m),'same_as_previous_negotiated':b==old}
    ua='https://'+p['origin_host']+p['requests'][2]['path'];scores=[]
    for q in p['retrieval']['questions']:
        for arm,b in [('full',old),('core',core)]:
            selected=rank(b,q['query'],ua)
            for k in (1,3):
                ss=selected[:k]
                scores.append({'id':q['id'],'kind':q['kind'],'arm':arm,'k':k,'support':any(q['marker'] in x['text'] for x in ss),'appendix_passages':sum(x['line']>core_count for x in ss),'lines':[{'line':x['line'],'score':x['score'],'sha256':sha(x['text'].encode())} for x in ss]})
    nav=next(q for q in p['retrieval']['questions'] if q['kind']=='navigation'); posthoc=[{'rank':i,'line':x['line'],'score':x['score']} for i,x in enumerate(rank(old,nav['query'],ua),1) if nav['marker'] in x['text']]
    return {'posthoc_navigation_marker_rank':posthoc,'receipts':rec,'representations':vals,'current_negotiated_transport_only':third,'direct_previous_negotiated_exact_equal':bodies['direct']==old,'prior_core_bytes':len(core),'prior_full_bytes':len(old),'retrieval':scores,'limits':'Local deterministic retrieval only, one publisher and selected questions, same prior capture and fixed ranker, no production agent or model output. Navigation control is present only in appendix; direct route and negotiated comparison is current, not a 24h longitudinal result.'}

if __name__=='__main__':
    root=Path(sys.argv[2]); r=evaluate(root)
    if sys.argv[1]=='record':r['ledger']=led(root,r['receipts'],'Wagtail guide')
    else:
        j=Ledger(root/'sources.sqlite').read();r['ledger']={'head':j['head'],'observations':len(j['state']['observations']),'claims':len(j['state']['claims'])}
    print(json.dumps(r,indent=2))
