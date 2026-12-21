"""Dossier 4.1 against its inputs: 4.0 (unchanged), the pinned 3.1 register and its own manifest.

Standard library only; PDF checks run when pypdf is installed and are skipped otherwise.
"""
import hashlib
import json
import re
import unittest
from pathlib import Path

DIR = Path(__file__).resolve().parents[1] / "experiments" / "sil-reproduction"
M40 = DIR / "Security-Information-Loss-v4.0-manifest.json"
M41 = DIR / "Security-Information-Loss-v4.1-manifest.json"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


@unittest.skipUnless(M41.is_file(), "dossier 4.1 not built")
class Dossier41Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = json.loads(M41.read_text())
        cls.pdf = DIR / "Security_Information_Loss_v4.1_EN.pdf"
        cls.json_path = DIR / cls.m["pdf_embedded_file"]
        cls.j = json.loads(cls.json_path.read_text())
        cls.reg = json.loads((DIR / cls.j["evidence_register"]["file"]).read_text())["canonical_sources"]

    def test_hashes_and_unchanged_inputs(self):
        for name, entry in self.m["files"].items():
            self.assertEqual(sha(DIR / name), entry["sha256"], name)
        for name, digest in self.m["inputs"].items():
            self.assertEqual(sha(DIR / name), digest, name)
        for name, entry in json.loads(M40.read_text())["files"].items():
            self.assertEqual(sha(DIR / name), entry["sha256"], f"4.0 file {name} changed")
        self.assertEqual(sha(DIR / self.j["evidence_register"]["file"]), self.j["evidence_register"]["sha256"])

    def test_every_source_id_resolves_and_supports(self):
        index = {s["id"] for s in self.j["source_index"]}
        used = {s for f in self.j["findings"] for s in f["source_ids"]}
        self.assertEqual(index, used)
        for sid in used:
            self.assertIn(sid, self.reg, sid)
            if self.reg[sid].get("kind") == "ci_recheck":
                self.assertEqual(self.reg[sid].get("recheck_status"), "confirmed", f"{sid} cited but not confirmed")
        find = {f["id"]: f for f in self.j["findings"]}
        self.assertNotIn("SRC-P72", find["SIL-009"]["source_ids"])

    def test_categories_and_statuses_are_defined(self):
        types = {t["id"] for t in self.j["loss_types"]}
        for f in self.j["findings"]:
            self.assertIn(f["loss_type"], types, f["id"])
            self.assertIn(f["evidence_status"], self.j["evidence_statuses"], f["id"])
        find = {f["id"]: f for f in self.j["findings"]}
        self.assertEqual(find["TRACE-001"]["loss_type"], "comparison")
        self.assertEqual(find["SIL-006"]["evidence_status"], "hypothesis_with_historical_observations")
        self.assertEqual(len({c["id"] for c in self.j["changes_from_4_0"]}), len(self.j["changes_from_4_0"]))

    def test_wording_and_pins(self):
        text = json.dumps({k: v for k, v in self.j.items() if k != "changes_from_4_0"}, ensure_ascii=False)
        self.assertNotIn("GitHub alerts", text)
        refs = {r["id"]: r for r in self.j["references"]}
        for rid in ("NG1", "NG11"):
            self.assertIn(self.j["evidence_register"]["commit"], refs[rid]["url"])
            self.assertNotIn("/main/", refs[rid]["url"])
            self.assertEqual(sha(DIR / refs[rid]["url"].rsplit("/", 1)[1]), refs[rid]["sha256"])

    def test_pdf_matches_json(self):
        try:
            from pypdf import PdfReader
        except ImportError:
            self.skipTest("pypdf not installed")
        r = PdfReader(str(self.pdf))
        self.assertEqual(len(r.pages), self.m["pdf_pages"])
        self.assertEqual(r.attachments[self.json_path.name][0], self.json_path.read_bytes())
        pages = [re.sub(r"\s+", " ", p.extract_text() or "") for p in r.pages]
        for i, page in enumerate(pages, 1):
            self.assertIn("RESEARCH DOSSIER 4.1", page, i)
            self.assertNotIn("GitHub alerts", page, i)
        for f in self.j["findings"]:
            self.assertIn("Source IDs: " + ", ".join(f["source_ids"]), pages[f["pdf_page"] - 1], f["id"])
        uris = set()
        for p in r.pages:
            for font in p["/Resources"]["/Font"].values():
                desc = font.get_object().get("/FontDescriptor")
                self.assertIsNotNone(desc)
                self.assertTrue(any(k in desc.get_object() for k in ("/FontFile", "/FontFile2", "/FontFile3")))
            for a in p.get("/Annots") or []:
                A = a.get_object().get("/A")
                if A is not None:
                    uris.add(str(A.get_object()["/URI"]))
        refs = {r_["id"]: r_["url"] for r_ in self.j["references"]}
        self.assertIn(refs["NG1"], uris)
        self.assertIn(refs["NG11"], uris)
        self.assertFalse(any("/tree/main/" in u or "v3.1_EN.pdf" in u and "/main/" in u for u in uris))


if __name__ == "__main__":
    unittest.main()
