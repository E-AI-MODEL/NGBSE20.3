"""Read back the actual archived paired comparison and scoped trace bundle."""
from pathlib import Path,PurePosixPath
import hashlib,json,sys,tempfile,zipfile
from ngbse.ledger import Ledger
from archive_representation_inquiry import audit,sha
from archive_date_trace import verify as verify_trace,semantic_date_diagnostic

def check(x,m):
    if not x:raise ValueError(m)
def load(r,n):return json.loads((r/n).read_text())
def verify(archive,bundle):
    with tempfile.TemporaryDirectory() as d,zipfile.ZipFile(bundle) as z:
        names=z.namelist();check(len(names)==len(set(names)) and all(not PurePosixPath(n).is_absolute() and '..' not in PurePosixPath(n).parts for n in names),'bad ZIP');manifest=json.loads(z.read('manifest.json'));check(set(names)==set(manifest)|{'manifest.json'},'member coverage')
        for n,v in manifest.items():raw=z.read(n);check(v=={'bytes':len(raw),'sha256':sha(raw)},'member digest '+n)
        z.extractall(d);r=Path(d);result,rows=audit(archive);check(result==load(r,'archive-comparison.json') and rows==load(r,'verified-pair-rows.json'),'archive replay')
        sources=load(r,'digitalocean-mcp-manifest.json');check(len(sources)==5 and len({x['bundle_path'] for x in sources})==5,'source count')
        for row in sources:
            raw=(r/row['bundle_path']).read_bytes();check(row['bytes']==len(raw) and row['sha256']==sha(raw) and row['git_blob']==hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest(),'Git source mismatch')
        read=lambda p:(r/('digitalocean-mcp-'+p.replace('/','__'))).read_text()
        check('MIT License' in read('LICENSE'),'source license');code=read('pkg/registry/docs/docs_client.go');http=read('pkg/registry/docs/docs_http.go');notes=read('pkg/registry/docs/corpus-search-followup.md');check('It does not search page\n// bodies.' in code and 'results := SearchIndex(index, query)' in http and 'excerpts := h.client.ContentExcerpts(ctx, entries, query)' in http and 'excerpt = e.Description' in http,'ranking/excerpt evidence');check('356 corpus pages not in the index' in notes and '60 index pages not in the corpus' in notes,'publisher report evidence')
        j=Ledger(r/'source-journal.sqlite').read();check(j['head']==load(r,'source-ledger.json')['head'] and len(j['state']['observations'])==9 and not j['state']['claims'],'source ledger');values={o['record']:json.loads(o['value']) for o in j['state']['observations'].values()}
        for e in result['known_documentation_examples']:
            for i,typ in enumerate(('llms.txt','llms-full.txt')):
                x=values[e['domain']+'/'+typ];check(x['captured_sha256']==e['verified_sha256'][i] and x['capture_bytes']==e['bytes'][i] and x['prefix']==e[('short_prefix','full_prefix')[i]],'source projection mismatch');
                if 'declared_last_updated' in e:check(x['declared_last_updated']==e['declared_last_updated'][i] and x['navigation_link_lines']==e['navigation_link_lines'][i],'date/link observation mismatch')
        do=next(x for x in result['known_documentation_examples'] if x['domain']=='docs.digitalocean.com');check(values['digitalocean-robots']['captured_sha256']==do['robots_capture_sha256'] and do['publisher_explains_prior_policy_conflict'],'robots observation mismatch')
        tr=verify_trace(archive,r);check(semantic_date_diagnostic(archive,r)==load(r,'semantic-date-diagnostic.json'),'date normalization replay')
        return {'bundle_sha256':sha(Path(bundle).read_bytes()),'members_verified':len(manifest),'original_pairs_verified':result['verified_pairs'],'original_bodies_verified':result['verified_bodies'],'publisher_git_files_verified':len(sources),'source_observations_verified':len(values),'native_journals_verified':1+tr['native_trace_journals_verified'],**tr}
if __name__=='__main__':print(json.dumps(verify(*map(Path,sys.argv[1:])),indent=2))
