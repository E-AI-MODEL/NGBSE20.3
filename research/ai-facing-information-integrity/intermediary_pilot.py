"""Reproduce the neutral aggregate over a fixed intermediary registry projection.
Input is an exact Git connector receipt; no network, instructions or source links
are executed. Do not equate project snapshots with measured websites.
"""
from pathlib import Path
from collections import Counter
import base64, hashlib, json, re, sys
from urllib.parse import urlsplit
from neutral_artifact_observation import scan

def sha(b): return hashlib.sha256(b).hexdigest()
def need(x,msg):
    if not x: raise ValueError(msg)
def checked_bytes(content,blob):
    b=base64.b64decode(''.join(content.split()),validate=True)
    need(hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==blob,'Git blob SHA mismatch')
    return b

def measure(folder,plan,markers):
    meta=json.loads((folder/'metadata.json').read_text())
    projection=json.loads((folder/'index-projection.json').read_text())
    need(projection['blob']==plan['index_blob'],'index blob identity')
    units=re.findall(r'^      "id": "([^"]+)",$',projection['text'],re.M)
    need(units[:12]==plan['units'],'frozen index prefix mismatch')
    decoded_opt=checked_bytes(meta['optout']['content'],meta['optout']['sha'])
    opts={x.strip() for x in decoded_opt.decode().splitlines() if x.strip() and not x.startswith('#')}
    counts=Counter(); private=[]
    for row in meta['list']:
        b=checked_bytes(row['content'],row['sha']);m=json.loads(b);u=row['unit']
        need(u==m['project'] and m['project_version']==plan['version'],'metadata identity')
        status='not_redistributable'
        if u in opts or u+'/'+plan['version'] in opts: status='withdrawn'
        elif m.get('canonical_target') or m.get('capture_status') or m.get('archive_status'): status='scope_or_archive_not_qualified'
        elif m.get('license',{}).get('redistribution_allowed') is True: status='declared_redistributable'
        counts[status]+=1
        private.append({'unit':u,'version':m['project_version'],'blob':row['sha'],'sha256':sha(b),'source_root':m['source_root'],'snapshot_at':m['snapshot_at'],'source_last_seen_at':m['source_last_seen_at'],'content_fingerprint':m['content_fingerprint'],'page_count':m['page_count'],'license':m['license']['spdx'],'status':status})
    need([r['unit'] for r in private]==plan['units'],'metadata sample mismatch')
    # Only the preselected eligible pair has independently matched earlier and current MIT licenses.
    license_data=json.loads((folder/'licenses.json').read_text())
    old=json.loads((folder/'extralicenses.json').read_text())['skillsold']
    curr=license_data['current'][0];other=license_data['current'][1];other_old=license_data['older']
    old_b=checked_bytes(old['content'],old['sha']);cur_b=checked_bytes(curr['content'],curr['sha'])
    need(old_b==cur_b and old_b.startswith(b'MIT License'),'historical/current license mismatch')
    other_b=checked_bytes(other['content'],other['sha']);other_old_b=checked_bytes(other_old['content'],other_old['sha'])
    need(other_b.startswith(b'MIT License') and b'GNU LESSER GENERAL PUBLIC LICENSE' in other_old_b,'historical license counter-check')
    selected=[r for r in private if r['unit']=='01coder-agent-skills'][0]
    need(selected['status']=='declared_redistributable' and selected['license']=='MIT','snapshot license policy')
    bodies={}; body_private=[]
    for i,typ in enumerate(('llms.txt','llms-full.txt')):
        r=json.loads((folder/f'body{i}.meta').read_text());need(r['name']==typ,'artifact type')
        b=checked_bytes((folder/Path(r['file']).name).read_text(),r['sha'])
        need(0<len(b)<=1048576,'bounded body')
        t=b.decode('utf-8',errors='strict');need(t.strip() and not t.lstrip().lower().startswith(('<!doctype html','<html')),'nonempty text')
        links=re.findall(r'\[[^]]+\]\(([^)]+)\)',t)
        mutable=sum(1 for u in links if urlsplit(u).netloc=='github.com' and '/blob/main/' in urlsplit(u).path)
        out={'body_bytes':len(b),'marker_counts':scan(t,markers),'markdown_link_count':len(links),'github_main_link_count':mutable,'matches_declared_content_fingerprint':sha(b)==selected['content_fingerprint']}
        bodies[typ]=out
        body_private.append({'type':typ,'blob':r['sha'],'sha256':sha(b),**out})
    need(bodies['llms-full.txt']['matches_declared_content_fingerprint'],'full body fingerprint')
    agg={'protocol':plan['protocol'],'registry_revision':plan['pinned_revision'],'registry_index_blob':plan['index_blob'],'selection_count':len(private),'metadata_receipts':len(private),'metadata_status_counts':dict(counts),'eligible_pairs':1,'historical_license_ambiguity_excluded':1,'observed_intermediary_artifacts':len(bodies),'bodies':bodies,'source_page_count_declared':selected['page_count'],'new_origin_website_requests':0,'new_model_runs':0,'unit':'fixed first 12 project snapshots in intermediary index, not twelve unique websites; declared upstream snapshot time is historical','limitations':'Nonrandom index prefix. One verified content pair; 10 other scopes license not redistributable, one historical/current license mismatch with effective date unknown. The provider reports a normalized docset fingerprint; exact full bytes match it here. Mutable links in the short index do not prove later content changed. Lexical markers need not be substantive instructions; no owner intent, external control, retrieval or action observed. No current site or broad sample admission.'}
    proof={'metadata':private,'opt_out_blob':meta['optout']['sha'],'opt_out_sha256':sha(decoded_opt),'index_projection_sha256':sha(projection['text'].encode()),'license_proofs':[{'repository':curr['repo'],'current_revision':curr['ref'],'current_license_blob':curr['sha'],'earlier_revision':'9f8f0dc35cb92f252808e64588e2819484d53676','earlier_license_blob':old['sha'],'license_sha256':sha(cur_b)}, {'repository':other['repo'],'current_revision':other['ref'],'current_license_blob':other['sha'],'earlier_revision':'14e38543a488cfc6217a8b86da3960b29b856e08','earlier_license_blob':other_old['sha'],'current_license_sha256':sha(other_b),'earlier_license_sha256':sha(other_old_b),'status':'effective transition date not established; no body acquired'}],'body_receipts':body_private}
    return agg,proof

if __name__=='__main__':
    folder,plan,markers,out=map(Path,sys.argv[1:])
    a,p=measure(folder,json.loads(plan.read_text()),json.loads(markers.read_text()))
    out.mkdir(exist_ok=False,mode=0o700)
    for name,obj in [('aggregate.json',a),('private-proof.json',p)]:
        (out/name).write_text(json.dumps(obj,indent=2,sort_keys=True)+'\n')
    print(json.dumps(a,indent=2,sort_keys=True))
