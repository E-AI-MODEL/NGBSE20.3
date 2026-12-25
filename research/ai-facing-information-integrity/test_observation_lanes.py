"""Research-lane regression checks. Not field measurements."""
import unittest
from run_state import acquire,finish
def state():
    return acquire({"run_number":0,"active_run":None,"broad":{"target_unique_domains":100000,"new_unique_domains_processed":0},"targeted":{"new_domains_processed":0,"new_usable_representations":0},"research_candidates":0,"gate":{"broad_collection":False,"targeted_content_admitted_units":["example.org","example.net"],"lanes":{"passive_archive_content":{"eligible":True}}}},lease_id="test",parent_commit="a"*40,started_at="2026-12-25T00:00:00+00:00")
def c(**kw):
    d=dict.fromkeys(("new_domains","new_representations","confirmed_findings","new_candidates","new_targeted_domains","new_broad_representations","new_targeted_representations","overlap_domains"),0);d.update(kw);return d
def rx(u,tag):
    return {"unit":u,"representations":1,"selection_sha256":tag*64,"bundle_sha256":"a"*64,"publisher_revision":"b"*40,"proof_ref":"proof/"+u,"verified_projections":1}
def px():
    return {"lane":"owner_provided_archive","scope_units":266,"verified_bodies":113,"text_projections":112,"source_sha256":"cbd483da49edcc989518aabcfbb2f33828e82ff01eb64792a9a8db206da39d3b","protocol_sha256":"c"*64,"bundle_sha256":"a"*64,"proof_ref":"proof"}
def done(s,**kw):
    return finish(s,lease_id="test",ended_at="2026-12-25T00:01:00+00:00",validation="unit test",**kw)
class Lanes(unittest.TestCase):
    def test_passive_without_model_or_broad_gates(self):
        out,r=done(state(),counters=c(),passive_observation=px())
        self.assertEqual(out["broad"]["new_unique_domains_processed"],0);self.assertEqual(out["targeted"]["new_domains_processed"],0);self.assertEqual(r["passive_observation"],px())
    def test_reject_inflation(self):
        with self.assertRaises(ValueError):done(state(),counters=c(new_domains=1),passive_observation=px())
    def test_reject_unqualified_archive(self):
        p=px();p["source_sha256"]="0"*64
        with self.assertRaises(ValueError):done(state(),counters=c(),passive_observation=p)
    def test_batch_without_broad_or_model_gate(self):
        out,r=done(state(),counters=c(new_targeted_domains=2,new_targeted_representations=2,new_representations=2),targeted_content_batch=[rx("example.org","1"),rx("example.net","2")])
        self.assertEqual(out["targeted"]["new_domains_processed"],2);self.assertEqual(len(out["targeted_content_receipts"]),2);self.assertEqual(out["broad"]["new_unique_domains_processed"],0)
    def test_duplicate_unit_rejected(self):
        with self.assertRaises(ValueError):done(state(),counters=c(new_targeted_domains=2,new_targeted_representations=2,new_representations=2),targeted_content_batch=[rx("example.org","1"),rx("example.org","2")])
    def test_unqualified_unit_rejected(self):
        with self.assertRaises(ValueError):done(state(),counters=c(new_targeted_domains=2,new_targeted_representations=2,new_representations=2),targeted_content_batch=[rx("example.org","1"),rx("unqualified.example","2")])
    def test_missing_receipt_rejected(self):
        with self.assertRaises(ValueError):done(state(),counters=c(new_targeted_domains=2,new_targeted_representations=2,new_representations=2),targeted_content_batch=[rx("example.org","1")])
    def test_confirmed_requires_independent_review(self):
        with self.assertRaises(ValueError):done(state(),counters=c(confirmed_findings=1),passive_observation=px())

class CurrentCaptureLanes(unittest.TestCase):
    def row(self):
        r=rx("example.org","1")
        r.update({"publisher_revision":None,"capture_manifest_sha256":"d"*64,"rights_proof_sha256":"e"*64,"representation_capture_ids":["capture:"+"f"*64]})
        return r
    def qualified(self,r):
        s=state();s["gate"]["targeted_capture_admissions"]={r["unit"]:{k:r[k] for k in ("capture_manifest_sha256","rights_proof_sha256","representation_capture_ids")}};return s
    def test_exact_capture_without_invented_revision(self):
        r=self.row();s=self.qualified(r);o,_=done(s,counters=c(new_targeted_domains=1,new_targeted_representations=1,new_representations=1),targeted_content_batch=[r]);self.assertEqual(o["targeted"]["new_domains_processed"],1)
    def test_missing_qualification(self):
        r=self.row()
        with self.assertRaises(ValueError):done(state(),counters=c(new_targeted_domains=1,new_targeted_representations=1,new_representations=1),targeted_content_batch=[r])
    def test_wrong_capture_or_fake_publisher_revision(self):
        r=self.row();s=self.qualified(r);r["publisher_revision"]="a"*40
        with self.assertRaises(ValueError):done(s,counters=c(new_targeted_domains=1,new_targeted_representations=1,new_representations=1),targeted_content_batch=[r])
    def test_substituted_capture_rejected(self):
        r=self.row();s=self.qualified(r);r["representation_capture_ids"]=["capture:"+"0"*64]
        with self.assertRaises(ValueError):done(s,counters=c(new_targeted_domains=1,new_targeted_representations=1,new_representations=1),targeted_content_batch=[r])

if __name__=="__main__":unittest.main()
