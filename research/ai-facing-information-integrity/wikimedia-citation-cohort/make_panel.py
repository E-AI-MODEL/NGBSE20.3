"""Freeze selection independently of citation outcomes."""
from pathlib import Path
import json, hashlib, unicodedata, sys
HERE=Path(__file__).resolve().parent
def normalized(s):return unicodedata.normalize('NFC',s.replace('_',' ')).strip()
def make(prior,pv_en,pv_fr):
    rows=[];seen=set()
    for r in sorted(prior,key=lambda x:x['title']):
        if r['status']!='same_revision':continue
        proj,page,rev=r['comparison']['article_identity']
        assert proj=='enwiki'
        title=normalized(r['title'])
        assert (proj,title) not in seen;seen.add((proj,title))
        rows.append({'project':proj,'title':title,'cohort':'prior_squad','prior_identity':[proj,page,rev]})
    for lang,raw in [('en',pv_en),('fr',pv_fr)]:
        item=raw['items'][0];assert item['year']=='2026' and item['month']=='12' and item['day']=='01'
        project=lang+'wiki'
        for x in sorted(item['articles'],key=lambda x:(x['rank'],x['article'])):
            title=normalized(x['article'])
            if not title or ':' in title or title in {'Main Page','Wikipédia:Accueil principal','-'} or (project,title) in seen:continue
            seen.add((project,title));rows.append({'project':project,'title':title,'cohort':lang+'_pageviews','rank':x['rank']})
    # Fixed interleaving by SHA, not outcome, with separate known sentinel later.
    return sorted(rows,key=lambda x:hashlib.sha256((x['project']+'\0'+x['title']).encode()).hexdigest())
if __name__=='__main__':
    import argparse
    a=argparse.ArgumentParser();a.add_argument('--out',required=True);a.add_argument('inputs',nargs='+');args=a.parse_args()
    prior=[json.loads(s) for f in args.inputs for s in Path(f).read_text().splitlines()]
    result=make(prior,*[json.loads((HERE/(l+'-pageviews.json')).read_text()) for l in ('en','fr')])
    Path(args.out).write_text(json.dumps(result,ensure_ascii=False,separators=(',',':'))+'\n')
    from collections import Counter
    print(len(result),dict(Counter(x['cohort'] for x in result)))
