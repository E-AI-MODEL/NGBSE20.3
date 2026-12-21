"""Edition integrity checks; source verification is additionally run by the builder."""
import hashlib
import json
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1] / "experiments" / "sil-reproduction"
NEW = HERE / "Security-Information-Loss-evidence-v3.1.json"

def read(path):
    return json.loads(path.read_bytes())

@unittest.skipUnless(NEW.is_file(), "SIL 3.1 dossier not present")
class TestSILRegister(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read(NEW)
        cls.old = read(HERE / "Security-Information-Loss-evidence-v3.0 2.json")
        cls.manifest = read(HERE / "Security-Information-Loss-v3.1-manifest.json")

    def test_release_integrity(self):
        self.assertEqual(self.data["dossier_version"], "3.1")
        self.assertFalse(self.manifest["independent_replication"])
        for name, metadata in self.manifest["files"].items():
            path = HERE / name
            if not path.exists():
                path = HERE / "v3.1-inputs" / name
            self.assertEqual(path.stat().st_size, metadata["bytes"], name)
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),
                             metadata["sha256"], name)
        self.assertEqual(self.manifest["checks"]["case_count"], 15)

    def test_preserve_ids_and_resolve_links(self):
        sources = self.data["canonical_sources"]
        self.assertTrue(set(self.old["canonical_sources"]).issubset(sources))
        self.assertEqual({x["id"] for x in self.data["cases"]},
                         {x["id"] for x in self.old["cases"]})
        for case in self.data["cases"]:
            self.assertIn("evidence_label_v3_1", case)
            self.assertTrue(set(case["canonical_source_ids"]).issubset(sources))
        for source in sources.values():
            self.assertTrue(set(source.get("member_ids", [])).issubset(sources))
        node_map = {n["id"]: n["case_ids"] for n in self.data["chain_model"]["nodes"]}
        for stage in self.data["edition_reconciliation"]["stages"]:
            self.assertEqual(node_map[stage["id"]], stage["pdf_case_links"])
            self.assertEqual(stage["pdf_case_links"], stage["json_case_links"])

    def test_pilot_evidence_and_limits(self):
        replay = self.data["edition_3_1_replay"]
        primary, supplementary = replay["pilots"]
        self.assertEqual([x["ci_run"] for x in replay["pilots"]],
                         [50692925698, 50695253679])
        self.assertEqual([primary["ngbse_counts"]["new_current_findings"],
                          supplementary["ngbse_counts"]["new_current_findings"]], [9, 5])
        verifications = primary["verification"] + supplementary["verification"]
        self.assertEqual(sum(v["captures"] for v in verifications), 433)
        self.assertTrue(all(v["head_matches_result"] and not v["bad_captures"]
                            for v in verifications))
        apache = replay["recheck_index"]["SIL-004"]
        self.assertTrue(any(x["validation_disposition"].startswith("superseded") for x in apache))
        epss = next(x for x in self.data["cases"] if x["id"] == "SIL-010")
        self.assertEqual(epss["cve_id"], "CVE-2026-48710")
        self.assertEqual(epss["metrics"]["dated_series"]["old_last_observed"], "2026-09-02")

    def test_pinned_kev_transitions(self):
        transitions = self.data["edition_3_1_replay"]["kev"]["transitions"]
        self.assertEqual([(len(t["added"]), len(t["revised"]), len(t["removed"])) for t in transitions],
                         [(11, 2, 0), (2, 2, 0), (25, 0, 0), (10, 0, 2)])

    def test_exact_companion_navigation(self):
        pdf = self.data["edition_reconciliation"]["companion_pdf"]
        checks = self.manifest["checks"]
        self.assertEqual(pdf["editorial_revision"], "3.1-r3")
        self.assertEqual(self.manifest["editorial_revision"], pdf["editorial_revision"])
        self.assertEqual(set(pdf["case_entry_pages"]), {c["id"] for c in self.data["cases"]})
        self.assertEqual(set(pdf["canonical_source_pages"]), set(self.data["canonical_sources"]))
        for key in ("case_entry_pages", "canonical_source_pages", "section_entry_pages", "loss_form_entry_pages"):
            for name, page in pdf[key].items():
                self.assertIsInstance(page, int, name)
                self.assertTrue(1 <= page <= checks["pdf_pages"], name)
        sections = pdf["section_entry_pages"]
        order = ["01 / THE SECURITY CHAIN", "02 / LOSS FORMS", "02 / MECHANISMS", "02 / EVIDENCE AND METHOD", "11 / NGBSE LIVE EVIDENCE"]
        self.assertEqual([sections[x] for x in order], sorted(sections[x] for x in order))
        self.assertEqual(min(pdf["canonical_source_pages"].values()), sections["APPENDIX C / SOURCE REGISTER"])
        self.assertEqual(checks["mapped_case_entries"], len(pdf["case_entry_pages"]))
        self.assertEqual(checks["mapped_canonical_source_entries"], len(pdf["canonical_source_pages"]))
        self.assertEqual(checks["verified_internal_source_targets"] + checks["verified_internal_case_targets"], checks["pdf_internal_goto_annotations"])
        self.assertEqual(checks["verified_internal_case_targets"], 15)
        self.assertEqual(set(pdf["loss_form_entry_pages"]), {"temporal", "semantic", "instruction", "representation", "delivery"})
        self.assertEqual(checks["mapped_loss_forms"], 5)
        self.assertEqual(set(pdf["loss_form_entry_pages"].values()), {sections["02 / LOSS FORMS"]})

    def test_loss_form_crosswalk_without_evidence_promotion(self):
        framework = self.data["analytical_framework"]
        model = framework["loss_form_model"]
        cases = {c["id"]: c for c in self.data["cases"]}
        index = model["case_crosswalk"]
        forms = {f["id"]: f for f in model["forms"]}
        self.assertEqual(set(index), set(cases))
        self.assertEqual(set(forms), {"temporal", "semantic", "instruction", "representation", "delivery"})
        self.assertEqual(forms["representation"]["kind"], "adjacent_discrepancy")
        self.assertEqual(forms["delivery"]["kind"], "adjacent_software_state")
        self.assertEqual(set(f["name"] for f in model["dimensions"]), {x["name"] for x in framework["dimensions"]})
        for name, row in index.items():
            self.assertIn(row["form_id"], forms)
            self.assertEqual(row["original_category"], cases[name]["category"])
            self.assertEqual(row["evidence_status"], cases[name]["status"])
            self.assertEqual(row["evidence_label"], cases[name]["evidence_label_v3_1"])
            self.assertTrue(set(row["related_form_ids"]).issubset(forms))
            self.assertNotIn(row["form_id"], row["related_form_ids"])
        for f in forms.values():
            self.assertEqual(set(f["primary_case_ids"]), {cid for cid, v in index.items() if v["form_id"] == f["id"]})
            self.assertEqual(set(f["related_case_ids"]), {cid for cid, v in index.items() if f["id"] in v["related_form_ids"]})

    def test_pilot_revisions_are_research_targets(self):
        model = self.data["analytical_framework"]["loss_form_model"]
        index = model["pilot_revision_crosswalk"]
        expected = {}
        for pilot in self.data["edition_3_1_replay"]["pilots"]:
            for bucket in ("new_current_findings", "candidate_findings"):
                for f in pilot[bucket]:
                    expected[f["canonical_source_id"]] = (pilot["ci_run"], bucket, f)
        self.assertEqual(set(index), set(expected))
        self.assertEqual(self.manifest["checks"]["mapped_pilot_revision_entries"], len(index))
        for cid, (run, bucket, f) in expected.items():
            row = index[cid]
            self.assertIn(cid, self.data["canonical_sources"])
            self.assertEqual(row["ci_run"], run)
            self.assertEqual(row["bucket"], bucket)
            self.assertEqual(row["role"], "investigation_target_not_loss")
            self.assertEqual(row["review_level"], f["review"]["level"])
            self.assertEqual(row["review_level"], "observed_information_difference")
            self.assertEqual(row["observed_fields"], list(f["observed_change"]))
            self.assertEqual(row["form_id"], "semantic" if "affected_db_specific" in f["observed_change"] else "representation")
