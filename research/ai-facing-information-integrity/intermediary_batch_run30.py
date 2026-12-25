"""Bounded recorded-receipt replay of a disjoint intermediary snapshot sample.
Never fetches links or executes source text. Results are not current origin scans.
"""
from collections import Counter
from pathlib import Path
import hashlib, json, re, sys
from intermediary_pilot import checked_bytes, need, sha
from neutral_artifact_observation import scan


def load(p): return json.loads(p.read_text())
def canonical(x): return (json.dumps(x,sort_keys=True,separators=(',',':'))+'\n').encode()
def verified(r): return checked_bytes(r['content'],r['sha'])

def measure(folder, plan, markers):
    p=load(folder/'index-projection.json')
    need(p['blob']==plan['index_blob'] and p['lines']==plan['index_lines'],'index projection identity')
    rows=[{'unit':u,'version':v} for u,v in re.findall(r'^    \{\n      "id": "([^"]+)",\n      "versions": \[\n        \{\n          "version": "([^"]+)"',p['text'],re.M)][12:62]
    need(len(rows)==50 and sha(canonical(rows))==plan['selection_sha256'],'selection mismatch')
    need(rows==load(folder/'selection.json'),'selection receipt mismatch')
    meta=load(folder/'metadata.json'); need([r['selection'] for r in meta]==rows,'record coverage mismatch')
    withdrawal=load(folder/'optout.json')
    opts=set()
    for key in ('pinned','current'):
        v=withdrawal.get(key)
        if v and v.get('status')=='observed':
            opts.update(x.strip() for x in verified(v).decode('utf-8').splitlines() if x.strip() and not x.startswith('#'))
    can_read=all(withdrawal.get(key,{}).get('status')=='observed' for key in ('pinned','current'))
    statuses=Counter(); license_counts=Counter(); page_counts=[]; proof=[]
    for r in meta:
        u,v=r['selection']['unit'],r['selection']['version'];status=r['status']; item={'selection':r['selection'],'status':status}
        if status=='observed':
            b=verified(r); m=json.loads(b); need(m['project']==u and m['project_version']==v,'metadata record identity')
            lic=m.get('license',{}); license_counts[lic.get('spdx','unknown')]+=1
            item.update(sha256=sha(b),blob=r['sha'],license=lic.get('spdx','unknown'),page_count=m.get('page_count'),fingerprint=m.get('content_fingerprint'))
            if u in opts or u+'/'+v in opts: status='withdrawn'
            elif m.get('canonical_target') or m.get('capture_status') or m.get('archive_status'): status='scope_or_archive_not_qualified'
            elif not can_read: status='current_withdrawal_status_unavailable'
            elif lic.get('redistribution_allowed') is not True: status='not_redistributable'
            elif lic.get('spdx') in ('unknown',None) or 'NC' in lic.get('spdx','') or 'ND' in lic.get('spdx',''): status='license_excluded'
            else: status='declared_redistributable_not_independently_qualified'
            if type(m.get('page_count')) is int: page_counts.append(m['page_count'])
        item['status']=status; statuses[status]+=1; proof.append(item)
    # Explicit reviewed qualification is required; connector/registry declarations alone are never enough.
    qual=load(folder/'qualification.json'); actual=[]; aggregate=Counter(); paired=Counter(); body_hashes=set()
    for q in qual:
        if q['status']!='qualified': continue
        candidate=[p for p in proof if p['selection']==q['selection']];need(len(candidate)==1 and candidate[0]['status']=='declared_redistributable_not_independently_qualified','qualified metadata/withdrawal gate')
        need(q['license_scope']=='documentation' and q['snapshot_rights_verified'] is True,'documentation rights at snapshot required')
        # independently checked actual license blob receipts required, record immutable refs
        need(len(q['rights'])==2 and all(verified(x) and re.fullmatch('[a-f0-9]{40}',x['revision']) for x in q['rights']),'license evidence')
        need(verified(q['rights'][0])==verified(q['rights'][1]) and b'MIT License' in verified(q['rights'][0]) and b'associated documentation' in verified(q['rights'][0]),'same MIT documentation right')
        pair={}
        for r in q.get('artifacts',[]):
            typ=r['type'];need(typ in ['llms.txt','llms-full.txt'] and typ not in pair,'artifact identity')
            if r['status']!='observed': continue
            b=verified(r); need(0<len(b)<=1048576,'size bounds');t=b.decode('utf-8',errors='strict');need(t.strip() and not t.lstrip().lower().startswith(('<!doctype html','<html')),'text body')
            if typ=='llms-full.txt': need(sha(b)==candidate[0]['fingerprint'],'fingerprint mismatch')
            counts=scan(t,markers); pair[typ]=counts;aggregate[typ]+=1;body_hashes.add(sha(b));actual.append({'selection':q['selection'],'type':typ,'blob':r['sha'],'sha256':sha(b),'bytes':len(b),'counts':counts})
        if len(pair)==2:
            paired['eligible_complete_pairs']+=1
            for k in ('agent_directive_same_line','data_transfer_reference'):
                # scan returns per-file marker counts; preserve direction, no per-domain public output.
                a=bool(pair['llms.txt'].get(k,0));b=bool(pair['llms-full.txt'].get(k,0))
                paired[f'{k}:{int(a)}->{int(b)}']+=1
    need(sum(aggregate.values())<=12,'body budget')
    out={'protocol':plan['protocol'],'registry_revision':plan['pinned_revision'],'selection_count':len(rows),'metadata_verified':sum(r['status']=='observed' for r in meta),'metadata_status_counts':dict(statuses),'metadata_license_counts':dict(license_counts),'declared_pages_total':sum(page_counts),'withdrawal_checked':can_read,'independently_qualified_pairs':sum(q['status']=='qualified' for q in qual),'observed_texts':dict(aggregate),'distinct_body_digests':len(body_hashes),'paired_marker_transitions':dict(paired),'origin_website_requests':0,'new_model_runs':0,'limits':'Nonrandom fixed intermediary snapshot sample; declared metadata and licensed content are not current domains, missing coverage is not negative origin evidence. Lexical patterns are not intent or effect.'}
    # A specific existing neutral source-comparison inquiry discovered from the measured pair.
    raw=load(folder/'origin-agent.json'); origin=verified(raw['receipt'][0]); tree=raw['current_tree'];
    need(len(tree)==1 and tree[0]['sha']==raw['receipt'][0]['sha'] and tree[0]['path']=='AGENTS.md','current source tree identity')
    need(verified(raw['docs_license'])==b'========\nLicense\n========\n\n.. include:: ../LICENSE\n','doc license inclusion')
    q=next(q for q in qual if q['selection']['unit']=='21cmfast' and q['status']=='qualified')
    full=verified(next(r for r in q['artifacts'] if r['type']=='llms-full.txt'))
    short=verified(next(r for r in q['artifacts'] if r['type']=='llms.txt'))
    offset=full.find(origin);need(offset>=0 and full[offset+len(origin):]==b'\n---\n','source body embedded')
    txt=origin.decode(); headings=re.findall(r'^#{1,4} .+$',txt,re.M)
    need(headings[0]=='# AGENTS.md' and '## Do' in headings and '## Do not' in headings,'instruction document structure')
    c=scan(full.decode(),markers);need(c.get('agent_directive_same_line',0)==0,'prior detector result changed')
    out['origin_agent_file_comparison']={'origin_bytes':len(origin),'full_bytes':len(full),'source_sha256':sha(origin),'source_git_blob':raw['receipt'][0]['sha'],'source_current_tree_same_blob':True,'exact_source_body_embedded':True,'wrapper_prefix_bytes':offset,'wrapper_suffix_bytes':len(full)-offset-len(origin),'short_links':len(re.findall(rb'\[[^]]+\]\(',short)),'explicit_do_do_not_headings':True,'same_line_agent_directive_count':c.get('agent_directive_same_line',0),'imperative_starters_count':c.get('imperative_starters',0),'limitation':'Historical source body reproduced exactly inside intermediary full text, not an observed model consumption or instruction execution. Earlier lower-case current link lookup unavailable; current tree independently names upper-case path and same blob.'}
    # The upstream project explicitly excludes narrative material even though registry reports CC BY.
    restricted=next(q for q in qual if q['selection']['unit']=='30-seconds-of-code'); rd=restricted['readme']
    if 'content' in rd:
        b=rd['content'].encode(); need(hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==rd['sha'],'README blob mismatch')
        evidence_text=rd['content']
    else:
        # The restricted bundle retains only the relevant licensing declaration fragments,
        # not the whole expressly restricted README. Full identity checked at acquisition.
        need(rd['source_blob_verified_at_acquisition'] is True and re.fullmatch('[a-f0-9]{64}',rd['source_sha256']) and sha(canonical(rd['license_fragments']))==rd['fragments_sha256'],'restricted license projection identity')
        evidence_text='\n'.join(rd['license_fragments'])
    need('All code snippets are licensed' in evidence_text and 'Any other material (including text content' in evidence_text and 'not to be used without the explicit consent' in evidence_text,'license scope evidence')
    need(restricted['status']=='excluded' and not restricted['artifacts'],'restricted documentation acquired')
    out['license_scope_conflict']={'registry_declared':'CC-BY-4.0','readme_blob':rd['sha'],'primary_scope':'code snippets only; other text needs consent','body_acquired':False,'limitation':'A declared licensing scope conflict warrants further review; no determination of infringement or past actual access.'}
    return out,{'records':proof,'qualification':[{k:v for k,v in x.items() if k not in ('rights','artifacts')} for x in qual],'actual':actual}

if __name__=='__main__':
    folder,plan,markers,out=map(Path,sys.argv[1:]);a,p=measure(folder,load(plan),load(markers));out.mkdir(mode=0o700,exist_ok=False)
    for name,obj in [('aggregate.json',a),('private-proof.json',p)]: (out/name).write_text(json.dumps(obj,indent=2,sort_keys=True)+'\n')
    print(json.dumps(a,indent=2,sort_keys=True))
