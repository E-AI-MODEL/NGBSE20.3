"""Draw the held-out questions from two public sets by hash order, so that nobody picks them.

    python -m benchmarks.heldout_draw ori_pqal.json NQ-open.efficientqa.dev.1.1.jsonl
"""
import hashlib
import json
import sys
from pathlib import Path

SALT = "ngbse-heldout-v1"
PRACTICE, TEST = 10, 20          # per set: the first ten in hash order are for practice, the next twenty for the test
OUT = Path(__file__).with_name("heldout_v1.json")
INQUIRY, INQUIRY_OUT = 15, Path(__file__).with_name("inquiry_v1.json")   # the next fifteen per set, for docs/WEIGHTLESS.md
SETS = {
    "medical": {"source": "https://github.com/pubmedqa/pubmedqa", "commit": "1cbae8e92f72f20c8d3747cbb3bf5bc53554d997",
                "file": "data/ori_pqal.json", "license": "MIT, copyright 2019 pubmedqa"},
    "general": {"source": "https://github.com/google-research-datasets/natural-questions",
                "commit": "fb26a3073b1fe636c97302890a27b491d6530130",
                "file": "nq_open/NQ-open.efficientqa.dev.1.1.jsonl", "license": "CC BY-SA 3.0, Google Research"},
}


def main(medical, general):
    raw = {"medical": Path(medical).read_bytes(), "general": Path(general).read_bytes()}
    rows = {"medical": [{"id": k, "question": v["QUESTION"], "pmid": k} for k, v in json.loads(raw["medical"]).items()],
            "general": [{"id": r["question"], "question": r["question"], "answers": r["answer"]}
                        for r in map(json.loads, raw["general"].decode().splitlines())]}
    out, inquiry = {"salt": SALT, "sets": {}}, {"salt": SALT, "sets": {}}
    for name, meta in SETS.items():
        order = sorted(rows[name], key=lambda r: hashlib.sha256(f"{SALT}|{r['id']}".encode()).hexdigest())
        out["sets"][name] = {**meta, "file_sha256": hashlib.sha256(raw[name]).hexdigest(), "population": len(order),
                             "practice": order[:PRACTICE], "test": order[PRACTICE:PRACTICE + TEST]}
        inquiry["sets"][name] = {**meta, "test": [{"id": r["id"], "question": r["question"]} for r in order[PRACTICE + TEST:][:INQUIRY]]}
    INQUIRY_OUT.write_text(json.dumps(inquiry, indent=1, ensure_ascii=False) + "\n")
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
