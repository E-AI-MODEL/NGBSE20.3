"""Dossier 4.1 against its inputs: 4.0 (unchanged), the pinned 3.1 register, the CI archive of the
added re-checks and its own manifest.

Standard library only; PDF checks run when pypdf is installed and are skipped otherwise.
"""
import hashlib
import importlib.util
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

DIR = Path(__file__).resolve().parents[1] / "experiments" / "sil-reproduction"
M40 = DIR / "Security-Information-Loss-v4.0-manifest.json"
M41 = DIR / "Security-Information-Loss-v4.1-manifest.json"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def builder():
    spec = importlib.util.spec_from_file_location("build_v4_1", DIR / "build_v4_1.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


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
        added = self.j["added_sources"]["sources"]
        for sid in used:
            entry = self.reg.get(sid) or added.get(sid)
            self.assertIsNotNone(entry, sid)
            self.assertFalse(sid in self.reg and sid in added, f"{sid} in both register and added_sources")
            if entry.get("kind") == "ci_recheck":
                self.assertEqual(entry.get("recheck_status"), "confirmed", f"{sid} cited but not confirmed")
        records = {s["id"]: s["record"] for s in self.j["source_index"]}
        for sid in added:
            self.assertIn(sid, used)
            self.assertEqual(records[sid], "NG12")
        find = {f["id"]: f for f in self.j["findings"]}
        self.assertNotIn("SRC-P72", find["SIL-009"]["source_ids"])

    def test_added_sources_replay_from_the_ci_archive(self):
        b = builder()
        arc = self.j["added_sources"]["archive"]
        self.assertEqual(sha(DIR / arc["file"]), arc["sha256"])
        self.assertEqual(self.m["inputs"][arc["file"]], arc["sha256"])
        sys.path.insert(0, str(DIR))
        from fetch_ci_pilot import verify
        with tempfile.TemporaryDirectory() as td:
            b.safe_extract(DIR / arc["file"], td)
            root = Path(td) / "sil-pilot"
            checked = [{k: r[k] for k in ("run", "events", "head_matches_result", "captures", "bad_captures")}
                       for r in verify(root)]
            self.assertEqual(checked, arc["verification"])
            self.assertEqual(sha(Path(td) / arc["report"]["file"]), arc["report"]["sha256"])
            for sid, s in self.j["added_sources"]["sources"].items():
                run = root / s["run_id"]
                row = json.loads((run / "result.json").read_text())["reproduction"][s["reproduction_row"] - 1]
                self.assertEqual((row["identifier"], row["status"], row["checks"]), (s["identifier"], "confirmed", s["checks"]), sid)
                caps = []
                for c in s["captures"]:
                    path = run / "captures" / (c["sha256"] + ".bin")
                    self.assertEqual(sha(path), c["sha256"], sid)
                    caps.append(path.read_bytes())
                exp = b.RECHECK_ROWS[s["reproduction_row"]]
                self.assertEqual(b.recompute(row, exp, caps, s["captures"]), s["recomputed_from_captures"], sid)
        refs = {r["id"]: r for r in self.j["references"]}
        self.assertEqual(refs["NG12"]["url"], arc["report"]["url"])
        self.assertEqual(refs["NG12"]["sha256"], arc["report"]["sha256"])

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
        self.assertIn(refs["NG12"], uris)
        self.assertIn("Evidence through 21 December 2026 UTC", pages[1])
        self.assertFalse(any("/tree/main/" in u or "v3.1_EN.pdf" in u and "/main/" in u for u in uris))


if __name__ == "__main__":
    unittest.main()
