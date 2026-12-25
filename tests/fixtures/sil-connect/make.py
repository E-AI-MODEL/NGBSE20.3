"""Reduces finished exports to the parts that sil_connect.py reads. Kept so the fixtures can be made again.

Left out: the second copy under "finding", all passages about e-mail addresses, and texts with a person's address.
    python make.py export.json name.json
"""
import hashlib
import json
import re
import sys
from pathlib import Path

raw = Path(sys.argv[1]).read_bytes()
doc = json.loads(raw)
KEEP = ("schema", "engine", "status", "outcome", "checked_at", "title", "scope", "conclusion", "key_facts", "review", "chains", "coverage", "counts",
        "created_at", "inputs", "steps", "questions", "limits", "journal")
out = {k: doc[k] for k in KEEP if k in doc}
if "evidence" in doc:
    out["evidence"] = [{k: e.get(k) for k in ("ref", "publisher", "record", "field", "value", "value_full", "value_sha256", "recovery", "version_at", "source_url")} for e in doc["evidence"]]
    out["nuggets"] = [{**{k: n.get(k) for k in ("kind", "status", "what", "places", "next")}, "passage": n["passage"][n["passage"].find("<!--"):] if "<!--" in n["passage"] else n["passage"]}
                      for n in doc.get("nuggets") or [] if n["kind"] != "nugget_email"]
out["reduced_from"] = {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw), "left_out": sorted(set(doc) - set(out)) + ["nuggets about e-mail addresses"]}
text = json.dumps(out, ensure_ascii=False, indent=0)
assert not re.search(r"[\w.+-]+@[\w-]+\.[a-z]{2,}", text), "an e-mail address is left"
Path(__file__).with_name(sys.argv[2]).write_text(text + "\n", encoding="utf-8")
