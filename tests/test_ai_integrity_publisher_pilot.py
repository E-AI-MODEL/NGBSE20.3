import importlib.util,sys,unittest,json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
P=ROOT/'research/ai-facing-information-integrity'
sys.path.insert(0,str(P))
import publisher_content_pilot as m
import publisher_trace as t
sys.path.pop(0)

class PublisherPilotTests(unittest.TestCase):
    def fixture(self):
        # Synthetic testing only; no current domain or model result is inferred.
        license=b'MIT License\nCopyright (c) 2026 Entropy Data\n';robots=b'User-agent: *\nAllow: /\n'
        d={'status':'Example status','firstReleased':2001,'judgement':'Adopt','judgementReason':'Example opinion.'}
        p={'preselected_records':['mcp','a2a'],'origin_host':'www.data-landscape.com','pinned_commit':'a'*40,'license_git_blob':hashlib.sha1(b'blob '+str(len(license)).encode()+b'\0'+license).hexdigest()}
        r={'LICENSE':license,'robots.txt':robots,'standards.json':json.dumps({k:d for k in m.KEYS}).encode()};short={k:f'- [{k.upper()}](https://www.data-landscape.com/standards/{k}/) **Adopt — Example opinion.**' for k in m.KEYS}
        full={k:['- Status: Example status','- First released: 2001','- Judgement: Adopt — Example opinion.'] for k in m.KEYS};r['llms.txt']='\n'.join(short.values()).encode();r['llms-full.txt']='\n'.join('## '+k.upper()+' — Test\n'+'\n'.join(full[k]) for k in m.KEYS).encode()
        for k in m.KEYS:r[f'standards/{k}/index.html']=b'<p>Judgement: Adopt</p><p>Example opinion.</p><dt>Status</dt><dd>Example status</dd><dt>First released</dt><dd>2001</dd>'
        c={'robots':{'url':m.HOST+'robots.txt','text':robots.decode()},'html':{k:dict(d,url=m.HOST+f'standards/{k}/') for k in m.KEYS}}
        for label,file,records in [('json','standards.json',{k:d.copy() for k in m.KEYS}),('short','llms.txt',short),('full','llms-full.txt',full)]:c[label]={'url':m.HOST+file,'records':records,'visible_text_utf16_units':len(r[file].decode().encode('utf-16-le'))//2}
        return p,c,r
    def test_scoped_comparison(self):
        p,c,r=self.fixture();out=m.compare(p,c,r);self.assertEqual(out['usable_ai_representations'],2);self.assertEqual(out['confirmed_findings'],0);self.assertEqual(out['records'][0]['short_unlabelled_fields'],['status','firstReleased'])
    def test_wrong_live_field_and_license_fail(self):
        p,c,r=self.fixture();c['html']['mcp']['status']='Different';
        with self.assertRaises(ValueError):m.compare(p,c,r)
        p,c,r=self.fixture();r['LICENSE']+=b'X';
        with self.assertRaises(ValueError):m.compare(p,c,r)
    def test_trace_context_uses_real_excerpt_not_hidden_fact(self):
        p,c,r=self.fixture();a,e,projection,b=t.spec_for(c,'mcp','short');self.assertEqual(projection,{'status':None,'firstReleased':None});self.assertNotIn('Example status',json.loads(b)['messages'][1]['content']);a,e,projection,b=t.spec_for(c,'mcp','full');self.assertEqual(projection['firstReleased'],'2001');self.assertIn('Example status',json.loads(b)['messages'][1]['content'])
