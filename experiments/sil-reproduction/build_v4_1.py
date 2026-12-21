#!/usr/bin/env python3
"""Build dossier 4.1 from the published 4.0 files.

4.1 corrects 4.0 and changes nothing else. The 4.0 PDF and JSON are hash-checked inputs and are
never written. The PDF is edited at the level of its text operations, so the 4.0 layout, diagrams
and typography stay identical except for the corrected strings listed in CHANGES. No text in this
script is evidence: every correction cites the register entry or document it rests on.

    python experiments/sil-reproduction/build_v4_1.py

Requires pypdf and ReportLab (only to obtain an embedded DejaVu Sans Mono subset for the code block
that 4.0 set in non-embedded Courier). No network or model calls.
"""
from __future__ import annotations

import copy
import hashlib
import io
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

V40_PDF = HERE / "Security_Information_Loss_v4.0_EN.pdf"
V40_PDF_SHA = "8cb8b3842e6f818c6db50aedbbad953c058e0361bf8d0387ba857973554455f7"
V40_JSON = HERE / "Security_Information_Loss_v4.0_EN.json"
V40_JSON_SHA = "ab7e53fbb7b6b69c87167a5d45336644a7db0aac9681422be82cb6c9c664b5d7"
REGISTER = HERE / "Security-Information-Loss-evidence-v3.1.json"
REGISTER_SHA = "f9fda2a55096b6f52466b3ba843e2ea7b15dc5965e9b001f0ee80147a44d3374"
REGISTER_PDF = HERE / "Security_Information_Loss_v3.1_EN.pdf"
REGISTER_PDF_SHA = "87c4287fe11b555ada8eceaf3492d4307a4acff559c062b18a965b81a0ac139f"
PIN_COMMIT = "313ed46e7ee1fb6c353c1d571dc5227467b2ed5c"  # main when 4.0 was published; holds both 3.1 files
BLOB = f"https://github.com/E-AI-MODEL/NGBSE20.3/blob/{PIN_COMMIT}/experiments/sil-reproduction/"
V17_PDF_SHA = "4ac2323e013d27d3a0611b05c21fdbdf26995a5c6127f9130902b59970b616a9"

OUT_PDF = HERE / "Security_Information_Loss_v4.1_EN.pdf"
OUT_JSON = HERE / "Security_Information_Loss_v4.1_EN.json"
OUT_MANIFEST = HERE / "Security-Information-Loss-v4.1-manifest.json"
MONO = Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf")
MONO_BOLD = Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf")

NOT_OBSERVED = ["SRC-R50695253679-02", "SRC-R50695253679-03"]
CLASSIFICATION_NOTE = ("A loss form names the kind of change a finding concerns. The evidence status of each "
                       "finding says how far loss is established: a third-party report, a hypothesis or a modeled "
                       "import does not establish it. TRACE-001 compares two findings and carries no form of its own.")
ABSTRACT_OLD = "but two earlier GitHub alerts still showed the former date"
ABSTRACT_NEW = "but two earlier GitHub issues still showed the former date"

CHANGES = [
    {"id": "C1", "where": "SIL-004, SIL-009 source IDs (PDF p. 9; JSON findings, source_index)",
     "change": "Removed SRC-R50695253679-02 and SRC-R50695253679-03.",
     "basis": "Both have recheck_status not_observed in the 3.1 register: GitHub rate-limited run 50695253679, so the checks did not run. The same statements were checked and confirmed in run 50692925698 (SRC-R50692925698-02 and -03), which stay cited."},
    {"id": "C2", "where": "SIL-009 source IDs (PDF p. 9; JSON findings, source_index)",
     "change": "Removed SRC-P72.",
     "basis": f"Dossier 1.7 (SHA-256 {V17_PDF_SHA[:12]}…) cites S72 as a positive control for Dependabot's withdrawal semantics in finding lifecycles, not for curl severity. The entry stays in the 3.1 register."},
    {"id": "C3", "where": "TRACE-001 category (PDF p. 9; JSON loss_types, findings)",
     "change": "Temporal loss replaced by Comparison, a new class that assigns no loss form.",
     "basis": "The 3.1 register status is multiplier_not_established; TRACE-001 compares SIL-007 and SIL-008."},
    {"id": "C4", "where": "SIL-006 evidence status (PDF p. 7; JSON evidence_statuses, findings)",
     "change": "Historical record inspection replaced by Hypothesis with historical observations.",
     "basis": "The 3.1 register status is hypothesis_with_historical_observations."},
    {"id": "C5", "where": "Loss-form framing (PDF p. 4; JSON classification_note)",
     "change": "The related-observations label reads 'not forms of information loss' instead of 'not proof of information loss', and a note states that the evidence status, not the loss form, says how far loss is established.",
     "basis": "The 4.0 wording implied that the three loss forms are proof of loss, while several are third-party reports, a hypothesis or modeled imports."},
    {"id": "C6", "where": "NG1, NG11 (PDF pp. 6 and 10 link targets; JSON references, evidence_register)",
     "change": f"The source register and the 3.1 PDF are pinned to commit {PIN_COMMIT[:12]} with their SHA-256; 4.0 linked to the moving main branch.",
     "basis": "Source IDs must resolve to one fixed register."},
    {"id": "C7", "where": "SIL-001 wording (PDF pp. 1, 2, 6, 11; JSON cover_trace, abstract)",
     "change": "'GitHub alerts' renamed 'GitHub issues'.",
     "basis": "The 3.1 register records them as open GitHub issues in two related VulnRadar repositories; 'alerts' could be read as Dependabot alerts."},
    {"id": "C8", "where": "SIL-001 source line (PDF p. 6)",
     "change": "Lists SRC-J01 and SRC-KEV31-01 to -05 besides SRC-J36 to J47, as in the JSON.",
     "basis": "4.0 JSON findings[SIL-001].source_ids."},
    {"id": "C9", "where": "SRC-R50692925698-01 (JSON source_notes)",
     "change": "Records that this run tested the Apache page only for two strings anywhere on the page, and that the claim rests on the byte-identical capture checked section by section in SRC-R50695253679-01.",
     "basis": "pilot/PILOT.md; result.json of both runs (raw SHA-256 a5d4c7d7…)."},
    {"id": "C10", "where": "PDF fonts",
     "change": "All fonts are embedded: the code block uses DejaVu Sans Mono instead of Courier, and the unused Helvetica reference is removed.",
     "basis": "pdffonts on the 4.0 PDF."},
]


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def require(cond, msg):
    if not cond:
        raise SystemExit("build_v4_1: " + msg)


# ------------------------------------------------------------------------------------- JSON
def build_json(v40, register):
    j = copy.deepcopy(v40)
    j["dossier_version"] = "4.1"
    j["edition_date"] = "2026-12-21"
    cs = register["canonical_sources"]
    find = {f["id"]: f for f in j["findings"]}

    for sid in NOT_OBSERVED:
        require(cs[sid].get("recheck_status") == "not_observed", f"{sid} is not recorded as not_observed")
    for fid in ("SIL-004", "SIL-009"):
        find[fid]["source_ids"] = [s for s in find[fid]["source_ids"] if s not in NOT_OBSERVED]
    find["SIL-009"]["source_ids"].remove("SRC-P72")

    j["loss_types"].append({"id": "comparison", "label": "Comparison",
                            "definition": "Two findings are compared. A comparison assigns no loss form of its own.",
                            "class": "comparison"})
    find["TRACE-001"]["loss_type"] = "comparison"
    j["evidence_statuses"].pop("historical_inspection")
    j["evidence_statuses"]["hypothesis_with_historical_observations"] = "Hypothesis with historical observations"
    find["SIL-006"]["evidence_status"] = "hypothesis_with_historical_observations"
    j["classification_note"] = CLASSIFICATION_NOTE

    j["cover_trace"]["stages"][2]["name"] = "GitHub issues"
    j["cover_trace"]["limit"] = "Two earlier GitHub issues retained the former date. Human reassessment was not observed."
    paras = j["abstract"]["paragraphs"]
    require(sum(ABSTRACT_OLD in p for p in paras) == 1, "abstract sentence not found once")
    j["abstract"]["paragraphs"] = [p.replace(ABSTRACT_OLD, ABSTRACT_NEW) for p in paras]

    refs = {r["id"]: r for r in j["references"]}
    refs["NG1"]["url"] = BLOB + REGISTER.name
    refs["NG1"]["sha256"] = REGISTER_SHA
    refs["NG11"]["url"] = BLOB + REGISTER_PDF.name
    refs["NG11"]["sha256"] = REGISTER_PDF_SHA
    j["evidence_register"] = {"file": REGISTER.name, "sha256": REGISTER_SHA, "commit": PIN_COMMIT,
                              "url": refs["NG1"]["url"],
                              "rule": "Every source ID in this file resolves in canonical_sources of this register."}
    j["source_notes"] = {"SRC-R50692925698-01": (
        "In run 50692925698 the predicate only tested that 'CVE-2021-45046' and '2.12.3' occur somewhere on the page. "
        "The page bytes are identical in run 50695253679 (raw SHA-256 a5d4c7d73df97da272dbace268f7602fbda2c6960256126f558d07789fa8e3f6), "
        "where a section-bounded predicate matched '2.12.3 (for Java 7)' inside the CVE-2021-45046 section (SRC-R50695253679-01).")}

    used = [s for f in j["findings"] for s in f["source_ids"]]
    j["source_index"] = [s for s in j["source_index"] if s["id"] in set(used)]
    for s in used:
        require(s in cs, f"{s} does not resolve in the register")
        if cs[s].get("kind") == "ci_recheck":
            require(cs[s].get("recheck_status") == "confirmed", f"{s} is cited but its re-check is {cs[s].get('recheck_status')}")
    j["supersedes"] = {"pdf": {"file": V40_PDF.name, "sha256": V40_PDF_SHA},
                       "json": {"file": V40_JSON.name, "sha256": V40_JSON_SHA}}
    j["changes_from_4_0"] = CHANGES
    return j


# -------------------------------------------------------------------------------------- PDF
def tounicode(font):
    tu = font.get("/ToUnicode")
    m = {}
    if tu is None:
        return m
    data = tu.get_object().get_data().decode("latin-1")
    for blk in re.findall(r"beginbfchar(.*?)endbfchar", data, re.S):
        for a, b in re.findall(r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", blk):
            m[int(a, 16)] = bytes.fromhex(b).decode("utf-16-be")
    for blk in re.findall(r"beginbfrange(.*?)endbfrange", data, re.S):
        for a, b, c in re.findall(r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", blk):
            for i, code in enumerate(range(int(a, 16), int(b, 16) + 1)):
                m[code] = chr(int(c, 16) + i)
    return m


class Font:
    def __init__(self, obj):
        self.obj = obj
        self.decode_map = tounicode(obj)
        self.encode_map = {v: k for k, v in self.decode_map.items()}
        self.first = int(obj.get("/FirstChar", 0))
        self.widths = [float(w) for w in obj.get("/Widths", [])]

    def decode(self, raw):
        return "".join(self.decode_map.get(c, chr(c)) for c in raw)

    def encode(self, text):
        missing = sorted({ch for ch in text if ch not in self.encode_map})
        require(not missing, f"glyphs {missing} not in subset {self.obj['/BaseFont']}")
        return bytes(self.encode_map[ch] for ch in text)

    def width(self, text, size):
        return sum(self.widths[c - self.first] for c in self.encode(text)) / 1000 * size


def mono_fonts(writer):
    """Embedded DejaVu Sans Mono subsets whose ASCII codes are identity, like ReportLab's other subsets."""
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen import canvas
    from pypdf import PdfReader
    pdfmetrics.registerFont(TTFont("SILMono", str(MONO)))
    pdfmetrics.registerFont(TTFont("SILMonoBold", str(MONO_BOLD)))
    buf = io.BytesIO()
    c = canvas.Canvas(buf, invariant=1)
    ascii_ = "".join(chr(i) for i in range(32, 127))
    c.setFont("SILMono", 8.5)
    c.drawString(10, 20, ascii_)
    c.setFont("SILMonoBold", 8.5)
    c.drawString(10, 10, ascii_)
    c.save()
    page = PdfReader(io.BytesIO(buf.getvalue())).pages[0]
    out = {}
    for f in page["/Resources"]["/Font"].values():
        obj = f.get_object()
        name = str(obj["/BaseFont"])
        if "DejaVuSansMono" in name:
            fnt = Font(obj)
            require(all(fnt.encode_map.get(ch) == ord(ch) for ch in ascii_), "mono subset is not ASCII-identity")
            out["bold" if "Bold" in name else "regular"] = writer._add_object(obj.clone(writer))
    require(set(out) == {"regular", "bold"}, "mono subsets missing")
    return out


TEXT_EDITS = {  # page -> [(old line, new line, alignment)]
    1: [("GitHub alerts", "GitHub issues", "left")],
    2: [("published data reflected the change, but two earlier GitHub alerts",
         "published data reflected the change, but two earlier GitHub issues", "left")],
    4: [("RELATED OBSERVATIONS · NOT PROOF OF INFORMATION LOSS", "RELATED OBSERVATIONS · NOT FORMS OF INFORMATION LOSS", "left")],
    6: [("03 / EARLIER GITHUB ALERTS", "03 / EARLIER GITHUB ISSUES", "left"),
        ("Two alerts still showed 2 October", "Two issues still showed 2 October", "left"),
        ("The alerts matched the information available at publication.",
         "The issues matched the information available at publication.", "left"),
        ("alerts were required to update, that they were read after the revision, or that a team",
         "issues were required to update, that they were read after the revision, or that a team", "left"),
        ("Source IDs: SRC-J36–SRC-J47. See SIL-001 in the companion JSON.",
         "Source IDs: SRC-J01, SRC-J36–SRC-J47, SRC-KEV31-01–SRC-KEV31-05. See SIL-001 in the companion JSON.", "left")],
    7: [("Release information ↔ public record maintenance · Historical record inspection",
         "Release information ↔ public record maintenance · Hypothesis with historical observations", "left")],
    9: [("SRC-R50695253679-03, SRC-R50695253679-06", "SRC-R50695253679-06", "left"),
        ("SRC-R50692925698-02, SRC-R50695253679-02, SRC-P72", "SRC-R50692925698-02", "left")],
    11: [("earlier GitHub alerts shown in SIL-001.", "earlier GitHub issues shown in SIL-001.", "left")],
}
FOOTER_OLD, FOOTER_NEW = "RESEARCH DOSSIER 4.0", "RESEARCH DOSSIER 4.1"
URI_EDITS = {
    "https://github.com/E-AI-MODEL/NGBSE20.3/tree/main/experiments/sil-reproduction": BLOB + REGISTER.name,
    "https://github.com/E-AI-MODEL/NGBSE20.3/blob/main/experiments/sil-reproduction/Security_Information_Loss_v3.1_EN.pdf": BLOB + REGISTER_PDF.name,
}


def edit_page(page, pno, reader, writer, mono):
    from pypdf.generic import ByteStringObject, ContentStream, FloatObject, NameObject, NumberObject
    res = page["/Resources"]
    fonts = {str(k): Font(v.get_object()) for k, v in res["/Font"].items() if "/ToUnicode" in v.get_object()}
    cs = ContentStream(page.get_contents(), reader)
    ops = cs.operations
    edits = {old: (new, align) for old, new, align in TEXT_EDITS.get(pno, [])}
    edits[FOOTER_OLD] = (FOOTER_NEW, "left")
    done, font, size, tm_index = set(), None, None, None
    trace_badge = None
    for i, (operands, op) in enumerate(ops):
        if op == b"Tf":
            font, size = str(operands[0]), float(operands[1])
            if font == "/F1":  # an empty BT with no glyphs; point it at an embedded face
                operands[0] = NameObject("/F3+0")
        elif op == b"Tm":
            tm_index = i
        elif op == b"Tj" and font in fonts:
            text = fonts[font].decode(bytes(operands[0].original_bytes if hasattr(operands[0], "original_bytes") else operands[0]))
            if text in edits:
                new, align = edits[text]
                operands[0] = ByteStringObject(fonts[font].encode(new))
                done.add(text)
            if pno == 9 and text == "TRACE-001":
                trace_badge = "next"
            elif trace_badge == "next" and text == "Temporal loss":
                tm = ops[tm_index][0]
                right = float(tm[4]) + fonts[font].width(text, size)
                tm[4] = FloatObject(round(right - fonts[font].width("Comparison", size), 4))
                operands[0] = ByteStringObject(fonts[font].encode("Comparison"))
                trace_badge = "done"
    missing = set(edits) - done
    require(not missing, f"page {pno}: strings not found: {sorted(missing)}")
    require(pno != 9 or trace_badge == "done", "TRACE-001 badge not found")

    if pno == 4:
        ops.extend(note_ops(fonts))
    page.replace_contents(cs)
    if "/F1" in res["/Font"]:
        del res["/Font"][NameObject("/F1")]
    if "/F6" in res["/Font"]:
        res["/Font"][NameObject("/F6")] = mono["regular"]
    if "/F7" in res["/Font"]:
        res["/Font"][NameObject("/F7")] = mono["bold"]
    for a in page.get("/Annots") or []:
        A = a.get_object().get("/A")
        if A is not None and str(A.get_object().get("/URI")) in URI_EDITS:
            from pypdf.generic import TextStringObject
            A.get_object()[NameObject("/URI")] = TextStringObject(URI_EDITS[str(A.get_object()["/URI"])])


def note_ops(fonts):
    """A labelled note below the related observations on page 4, in the page's own faces and colours."""
    from pypdf.generic import ByteStringObject, FloatObject, NameObject, NumberObject
    bold, sans = fonts["/F2+0"], fonts["/F3+0"]
    lines, line, width = [], "", 534.2756 - 61
    for word in CLASSIFICATION_NOTE.split():
        trial = (line + " " + word).strip()
        if sans.width(trial, 7.5) <= width:
            line = trial
        else:
            lines.append(line)
            line = word
    lines.append(line)
    f = FloatObject
    ops = [([f(.839216), f(.870588), f(.909804)], b"RG"), ([f(.7)], b"w"),
           ([], b"n"), ([f(61), f(138.89)], b"m"), ([f(534.2756), f(138.89)], b"l"), ([], b"S"),
           ([f(.741176), f(.25098), f(.176471)], b"rg"), ([], b"BT"),
           ([NumberObject(1), NumberObject(0), NumberObject(0), NumberObject(1), f(61), f(122.09)], b"Tm"),
           ([NameObject("/F2+0"), f(7.8)], b"Tf"), ([ByteStringObject(bold.encode("HOW TO READ THE CATEGORIES"))], b"Tj"),
           ([], b"ET"), ([f(.298039), f(.380392), f(.466667)], b"rg")]
    y = 107.69
    for ln in lines:
        ops += [([], b"BT"), ([NumberObject(1), NumberObject(0), NumberObject(0), NumberObject(1), f(61), f(round(y, 4))], b"Tm"),
                ([NameObject("/F3+0"), f(7.5)], b"Tf"), ([ByteStringObject(sans.encode(ln))], b"Tj"), ([], b"ET")]
        y -= 10.2
    require(y > 52, "classification note runs into the footer")
    return ops


def build_pdf(json_bytes):
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import ArrayObject, ByteStringObject, NameObject
    reader = PdfReader(str(V40_PDF))
    writer = PdfWriter(clone_from=reader)
    mono = mono_fonts(writer)
    for pno, page in enumerate(writer.pages, 1):
        edit_page(page, pno, reader, writer, mono)
        page.compress_content_streams()
    root = writer._root_object
    if "/Names" in root:
        del root[NameObject("/Names")]
    writer.add_attachment(OUT_JSON.name, json_bytes)
    writer.add_metadata({"/Title": "Security Information Loss", "/Subject": str(reader.metadata["/Subject"]),
                         "/Author": "anonymous", "/Creator": "anonymous",
                         "/Producer": "ReportLab PDF Library (4.0 layout); pypdf text corrections by build_v4_1.py",
                         "/CreationDate": str(reader.metadata["/CreationDate"]), "/ModDate": "D:20261221000000+00'00'",
                         "/Keywords": "dossier 4.1"})
    ident = ByteStringObject(hashlib.md5(json_bytes + b"SIL 4.1").digest())
    writer._ID = ArrayObject([ident, ident])
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def verify_pdf(pdf_bytes, json_bytes, j):
    from pypdf import PdfReader
    r = PdfReader(io.BytesIO(pdf_bytes))
    require(len(r.pages) == 12, "page count changed")
    att = r.attachments
    require(list(att) == [OUT_JSON.name] and att[OUT_JSON.name][0] == json_bytes, "embedded JSON differs")
    pages = [re.sub(r"\s+", " ", p.extract_text() or "") for p in r.pages]
    require(not any("GitHub alerts" in p or "4.0" in p.split("RESEARCH DOSSIER")[-1][:5] for p in pages), "old wording left")
    for f in j["findings"]:
        require(f"Source IDs: {', '.join(f['source_ids'])}" in pages[f["pdf_page"] - 1].replace(", \n", ", "),
                f"{f['id']} source IDs differ between PDF and JSON")
    for p in r.pages:
        for font in p["/Resources"]["/Font"].values():
            font = font.get_object()
            desc = font.get("/FontDescriptor")
            require(desc is not None and any(k in desc.get_object() for k in ("/FontFile", "/FontFile2", "/FontFile3")),
                    f"font {font.get('/BaseFont')} not embedded")
    return pages


def main():
    v40_pdf, v40_json, reg = V40_PDF.read_bytes(), V40_JSON.read_bytes(), REGISTER.read_bytes()
    require(sha_bytes(v40_pdf) == V40_PDF_SHA, "4.0 PDF hash mismatch")
    require(sha_bytes(v40_json) == V40_JSON_SHA, "4.0 JSON hash mismatch")
    require(sha_bytes(reg) == REGISTER_SHA, "3.1 register hash mismatch")
    require(sha_bytes(REGISTER_PDF.read_bytes()) == REGISTER_PDF_SHA, "3.1 PDF hash mismatch")
    j = build_json(json.loads(v40_json), json.loads(reg))
    json_bytes = (json.dumps(j, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    pdf_bytes = build_pdf(json_bytes)
    verify_pdf(pdf_bytes, json_bytes, j)
    OUT_JSON.write_bytes(json_bytes)
    OUT_PDF.write_bytes(pdf_bytes)
    manifest = {
        "dossier_version": "4.1", "evidence_cutoff_utc": j["evidence_cutoff_utc"], "language": "en", "pdf_pages": 12,
        "pdf_embedded_file": OUT_JSON.name,
        "files": {OUT_PDF.name: {"sha256": sha_bytes(pdf_bytes), "bytes": len(pdf_bytes)},
                  OUT_JSON.name: {"sha256": sha_bytes(json_bytes), "bytes": len(json_bytes)}},
        "inputs": {V40_PDF.name: V40_PDF_SHA, V40_JSON.name: V40_JSON_SHA, REGISTER.name: REGISTER_SHA,
                   REGISTER_PDF.name: REGISTER_PDF_SHA},
        "builder": {"file": Path(__file__).name, "sha256": sha_bytes(Path(__file__).read_bytes())},
    }
    OUT_MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n")
    print("wrote", OUT_PDF.name, manifest["files"][OUT_PDF.name]["sha256"])
    print("wrote", OUT_JSON.name, manifest["files"][OUT_JSON.name]["sha256"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
