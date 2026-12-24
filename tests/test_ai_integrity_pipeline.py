import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import hashlib

from ngbse.ledger import Ledger

path=Path(__file__).resolve().parents[1]/'research'/'ai-facing-information-integrity'/'pipeline.py'
spec=importlib.util.spec_from_file_location('offline_integrity_pipeline',path)
p=importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


class OfflineTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.storage=self.root/'private'
        self.manifest=self.root/'input.json'
        self.data=b'Not an instruction to run. Fixture text only.'
        (self.root/'capture.txt').write_bytes(self.data)

    def row(self, domain='example.org', sample='broad', status='observed'):
        return {'domain':domain,'sample':sample,'url':'https://'+domain.lower().rstrip('.')+'/llms.txt','retrieved_at':'2026-01-01T10:00:00Z','representation':'llms_txt','status':status,'sha256':hashlib.sha256(self.data).hexdigest() if status=='observed' else None,'path':'capture.txt' if status=='observed' else None,'version_at':None}

    def put(self, rows, **kw):
        obj={'schema':1,'mode':'fixture','authorization_ref':'controlled unit test','terms_reviewed':True,'audit_repaired':False,'selection_ref':'explicit fixture list','entries':rows}|kw
        self.manifest.write_text(json.dumps(obj))

    def run_batch(self, **kw):
        return p.batch_run(self.manifest,self.root,self.storage,**kw)

    def test_overlap_negative_and_resume(self):
        self.put([self.row('EXAMPLE.ORG.','broad'),self.row('example.org','targeted'),self.row('other.org',status='no_result')])
        a=self.run_batch(limit=1)
        self.assertEqual((a['new_domains'],a['total_domains'],a['new_ai_representation_captures']),(1,1,1))
        line=json.loads((self.storage/'batches/000001/observations.jsonl').read_text())
        self.assertEqual(line['samples'],['broad','targeted'])
        state=Ledger(self.storage/'batches/000001/journal.sqlite').read()['state']
        self.assertEqual(len(state['observations']),1)
        self.assertEqual(state['claims'],{})
        b=self.run_batch(limit=1)
        self.assertEqual(b['capture_statuses']['no_result'],1)
        self.assertEqual(b['new_ai_representation_captures'],0)
        self.assertEqual(self.run_batch()['total_domains'],2)
        self.assertEqual(len(list((self.storage/'raw').iterdir())),1)

    def test_crash_after_ledger_idempotent(self):
        self.put([self.row()])
        def crash(): raise RuntimeError('simulated crash')
        with self.assertRaises(RuntimeError): self.run_batch(_after_ledger=crash)
        j=Ledger(self.storage/'batches/000001/journal.sqlite')
        head=j.read()['head']
        self.assertFalse((self.storage/'state.json').exists())
        self.assertEqual(self.run_batch()['ledger_head'],head)
        self.assertEqual(self.run_batch()['new_domains'],0)

    def test_hash_failure_repair_retry(self):
        self.put([self.row()])
        (self.root/'capture.txt').write_bytes(b'tampered')
        with self.assertRaisesRegex(ValueError,'hash/size'): self.run_batch()
        self.assertFalse((self.storage/'state.json').exists())
        (self.root/'capture.txt').write_bytes(self.data)
        self.assertEqual(self.run_batch()['new_domains'],1)

    def test_archive_gate_and_manifest_immutability(self):
        self.put([self.row()],mode='archive')
        with self.assertRaisesRegex(ValueError,'gate closed'): self.run_batch()
        self.put([self.row()])
        self.run_batch()
        self.put([self.row(),self.row('new.org')])
        with self.assertRaisesRegex(ValueError,'Frozen'): self.run_batch()

    def test_path_and_url_rejection(self):
        for row in (self.row()|{'path':'../escape'},self.row()|{'url':'https://example.org/a?token=bad'}):
            self.put([row])
            with self.assertRaises(ValueError): self.run_batch()

    def test_limit_and_hostname_not_registrable(self):
        self.put([self.row('a.example.org'),self.row('example.org')])
        with self.assertRaises(ValueError): self.run_batch(limit=501)
        self.assertEqual(self.run_batch()['total_domains'],2)

    def test_parquet(self):
        self.put([self.row()])
        try: import pyarrow.parquet as pq
        except ImportError:
            with self.assertRaisesRegex(RuntimeError,'pyarrow'): self.run_batch(parquet=True)
        else:
            result=self.run_batch(parquet=True)
            self.assertIn('parquet',result['exports'])
            self.assertEqual(pq.read_table(self.storage/'batches/000001/observations.parquet').num_rows,1)

if __name__=='__main__': unittest.main()
