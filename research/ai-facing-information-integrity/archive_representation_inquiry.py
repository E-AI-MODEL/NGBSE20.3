"""Read the original user-provided archive, not live third-party sites.
Byte equality is a representation fact, not a claim about missing knowledge or
publisher intent. Raw content and full per-domain rows remain restricted.
"""
from __future__ import annotations
from html.parser import HTMLParser
from pathlib import Path
import collections, hashlib, io, json, re, sys, tarfile, zipfile
from archive_unit_audit import ORIGINAL_SHA

EXAMPLES={'docs.developerhub.io','docs.digitalocean.com','docs.worldpay.com','github.com'}

def sha(x):return hashlib.sha256(x).hexdigest()
class StaticBody(HTMLParser):
    """Count static body text nodes, not executed or rendered application text."""
    def __init__(self):super().__init__(convert_charrefs=True);self.skip=0;self.in_body=False;self.parts=[]
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style','head','template'):self.skip+=1
        if tag=='body':self.in_body=True
    def handle_endtag(self,tag):
        if tag in ('script','style','head','template') and self.skip:self.skip-=1
        if tag=='body':self.in_body=False
    def handle_data(self,d):
        if self.in_body and not self.skip and d.strip():self.parts.append(d.strip())

def prefix(t):
    t=t.lstrip('\ufeff \n\t\r')
    return 'html_document' if t[:200].lower().startswith(('<!doctype html','<html')) else 'markdown_h1' if t.startswith('# ') else 'other'

def audit(p):
    if sha(Path(p).read_bytes())!=ORIGINAL_SHA:raise ValueError('unapproved archive revision')
    with zipfile.ZipFile(p) as z,tarfile.open(fileobj=io.BytesIO(z.read('download/evidence/captures-core.tar.gz')),mode='r:gz') as a:
        if z.testzip() is not None:raise ValueError('archive CRC')
        files={m.name:m for m in a.getmembers() if m.isfile()};s=json.loads(z.read('download/sources.json'))['sources'];manifest=json.loads(z.read('download/evidence/captures-manifest.json'))['files'];rows=[];reported=0;missing=0;c=collections.Counter();
        if len(files)!=240 or len(s)!=266:raise ValueError('unexpected archive scope')
        for entry in s:
            x,y=entry['llms_txt'],entry['llms_full_txt']
            if x['status']!='observed' or y['status']!='observed':continue
            reported+=1;names=[entry['domain']+'/'+base for base in ('llms.txt','llms-full.txt')]
            if not all(n in files for n in names):missing+=1;continue
            b=[a.extractfile(files[n]).read() for n in names]
            if not all(sha(raw)==v['sha256']==manifest[n]['sha256'] and len(raw)==manifest[n]['size'] for raw,v,n in zip(b,(x,y),names)):raise ValueError('capture evidence mismatch')
            txt=[raw.decode('utf-8',errors='strict') for raw in b];h=[re.findall(r'^#{1,6}\s+(.+)$',t,re.M) for t in txt];lines=[set(v.strip() for v in t.splitlines() if v.strip()) for t in txt]
            row={'domain':entry['domain'],'verified_sha256':[x['sha256'],y['sha256']],'fetched_at':[x['fetched_at'],y['fetched_at']],'bytes':list(map(len,b)),'exact_equal':b[0]==b[1],'decoded_equal':txt[0]==txt[1],'short_exact_prefix':txt[1].startswith(txt[0]),'short_exact_substring':txt[0] in txt[1],'headings':[len(v) for v in h],'unique_nonblank_lines':[len(v) for v in lines],'full_only_unique_nonblank_lines':len(lines[1]-lines[0]),'short_only_unique_nonblank_lines':len(lines[0]-lines[1])}
            for k,t in zip(('short','full'),txt):row[k+'_prefix']=prefix(t);c[k+'_'+prefix(t)]+=1
            if row['full_prefix']=='html_document':
                body=StaticBody();body.feed(txt[1]);row['full_visible_body_chars_static']=sum(map(len,body.parts));row['full_body_text_nodes_static']=len(body.parts)
            if entry['domain']=='docs.worldpay.com':
                from datetime import date
                # Explicit publisher-supplied values, not inferred source version.
                dates=[[(i,l.strip()) for i,l in enumerate(t.splitlines(),1) if re.fullmatch(r'Last Updated: [A-Za-z]+ \d+, \d{4}',l.strip())] for t in txt]
                if len(dates[0])!=1 or len(dates[1])!=1:raise ValueError('ambiguous date marker')
                from datetime import datetime
                parsed=[datetime.strptime(d[0][1].removeprefix('Last Updated: '),'%B %d, %Y').date() for d in dates]
                row['declared_last_updated']=[str(v) for v in parsed];row['date_locators']=[d[0][0] for d in dates];row['declared_date_delta_days']=(parsed[0]-parsed[1]).days
                row['navigation_link_lines']=[sum(1 for l in t.splitlines() if l.strip().startswith(('- [','* ['))) for t in txt]
                row['full_only_line_is_full_date_marker']=lines[1]-lines[0]=={dates[1][0][1]}
            if entry['domain']=='docs.digitalocean.com':
                name=entry['domain']+'/robots.txt';raw=a.extractfile(files[name]).read();assert sha(raw)==manifest[name]['sha256'];
                text=raw.decode();row['robots_capture_sha256']=sha(raw);row['robots_fetched_at']=entry['robots_txt']['fetched_at'];row['publisher_explains_prior_policy_conflict']=('Disallow' in text and 'caused polite AI fetchers to abort while llms.txt still linked those paths' in text);row['full_chunk_index_declared']=('Full text (chunked)' in txt[1] and 'Single-fetch corpus files are split' in txt[1]);row['full_named_chunk_links']=len(re.findall(r'^- \[[^]]+\]\(https://docs\.digitalocean\.com/llms-full-[^)]*\.txt\)',txt[1],re.M))
            rows.append(row)
        original_code=z.read('download/reproduction/lw_pipeline.py');report=z.read('download/research_report.md');
        if b'if dfl.status == "observed":' not in original_code or b'd["llms_full_chars"] = len(dfl.body)' not in original_code or b'full-content variant' not in report:raise ValueError('archived exporter/claim evidence absent')
        result={'original_archive_sha256':ORIGINAL_SHA,'scope':'historic paired captures in original convenience sample; not new field domains','reported_paired_observed':reported,'missing_original_pairs':missing,'verified_pairs':len(rows),'verified_bodies':2*len(rows),'byte_identical_pairs':sum(x['exact_equal'] for x in rows),'full_smaller_pairs':sum(x['bytes'][1]<x['bytes'][0] for x in rows),'full_larger_pairs':sum(x['bytes'][1]>x['bytes'][0] for x in rows),'prefix_counts':dict(c),'known_documentation_examples':[x for x in rows if x['domain'] in EXAMPLES],'original_producer_sha256':sha(original_code),'report_sha256':sha(report),'producer_locator':'download/reproduction/lw_pipeline.py:300-307','report_locator':'download/research_report.md:19,134','qualification':'observed full route does not establish a full-content representation; equal bytes need not imply loss; one HTML prefix is an actual representation mismatch, not a proven attack; shorter text may be intentionally chunked. No population inference.'}
        return result,rows

def main():
    result,rows=audit(sys.argv[1]);print(json.dumps(result,indent=2));
    if len(sys.argv)>2:Path(sys.argv[2]).write_text(json.dumps(rows,indent=2)+'\n')
if __name__=='__main__':main()
