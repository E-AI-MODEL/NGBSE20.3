import io
import os
import tarfile
import unittest
import importlib.util
from pathlib import Path
spec=importlib.util.spec_from_file_location("archive_audit",Path(__file__).resolve().parents[1]/"research/ai-facing-information-integrity/archive_audit.py")
module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
audit,capture_hashes,chain_errors,digest,canonical,links_summary,safe_name=(getattr(module,x) for x in ("audit","capture_hashes","chain_errors","digest","canonical","links_summary","safe_name"))


def tar_members(items):
    out=io.BytesIO()
    with tarfile.open(fileobj=out,mode='w:gz') as t:
        for name,value in items:
            info=tarfile.TarInfo(name); info.size=len(value);t.addfile(info,io.BytesIO(value))
    return out.getvalue()


class OfflineAuditTests(unittest.TestCase):
    def test_hash_verification_and_missing(self):
        manifest={'a':{'sha256':digest(b'a'),'size':1},'b':{'sha256':digest(b'b'),'size':1},'c':{'sha256':digest(b'c'),'size':1}}
        _,r=capture_hashes(tar_members([('a',b'a'),('b',b'x'),('extra',b'e')]),manifest)
        self.assertEqual((r['matching_paths'],r['mismatching_paths'],r['missing_manifest_paths'],r['unlisted_paths']),(1,1,1,1))

    def test_no_traversal_and_duplicate(self):
        for name in ('../a','/a','a\\b'):
            with self.assertRaises(ValueError):safe_name(name)
        with self.assertRaises(ValueError):capture_hashes(tar_members([('a',b'a'),('a',b'b')]),{})

    def test_no_symlinks(self):
        out=io.BytesIO()
        with tarfile.open(fileobj=out,mode='w:gz') as t:
            info=tarfile.TarInfo('link');info.type=tarfile.SYMTYPE;info.linkname='/not-read';t.addfile(info)
        with self.assertRaises(ValueError):capture_hashes(out.getvalue(),{})

    def test_native_chain_algorithm_rejects_tampering(self):
        event={'seq':1,'id':'event','kind':'fixture','recorded_at':'2030-01-01T00:00:00+00:00','payload':{'x':1},'prev_hash':'0'*64}
        row={**event,'event_id':event['id'],'payload':canonical(event['payload']),'digest':digest(('NGBSE-ledger-v1:'+canonical(event)).encode())}
        del row['id'];self.assertEqual(chain_errors([row]),0)
        self.assertEqual(chain_errors([{**row,'payload':'{"x":2}'}]),1)

    def test_link_dedup_without_releasing_urls(self):
        pairs=[('a',{'url':'private','http':200}),('a',{'url':'private','http':403})]
        self.assertEqual(links_summary(pairs),{'rows':2,'unique_host_url_pairs':1,'http_counts':{'200':1,'403':1}})
        self.assertNotIn('private',str(links_summary(pairs)))

    @unittest.skipUnless(os.environ.get('NGBSE_AUDIT_ARCHIVE'),'private original archive not provided')
    def test_private_original(self):
        r=audit(os.environ['NGBSE_AUDIT_ARCHIVE'],os.environ.get('NGBSE_AUDIT_NATIVE_REPO'),os.environ.get('NGBSE_AUDIT_NATIVE_REF'))
        self.assertTrue(r['archive']['expected_sha_match']); self.assertEqual(r['sources']['distinct_hostname_strings'],266)
        self.assertEqual(r['sources']['llms_txt_hash_matching_captures'],87);self.assertEqual(r['sources']['llms_full_observed'],37)
        self.assertEqual(r['summary_links']['rows'],565);self.assertEqual(r['sweep_logs']['rows'],672)
        self.assertEqual(r['captures']['matching_paths'],240);self.assertEqual(r['captures']['missing_manifest_paths'],204)
        self.assertEqual(r['experiments']['main'],12);self.assertEqual(r['experiments']['recovery'],12)
        self.assertEqual(r['validation']['historical_pass_labels'],11);self.assertEqual(r['journals']['cryptographic_chain_pass'],37)
        self.assertTrue(r['journals']['export_exact'])
        if os.environ.get('NGBSE_AUDIT_NATIVE_REPO'):
            self.assertEqual(r['journals']['native_typed_replay_pass'],37)


if __name__=='__main__':unittest.main()
