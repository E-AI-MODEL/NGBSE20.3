import hashlib
import json
import re
import unittest
from pathlib import Path

from benchmarks.heldout import DATA, plain, score
from benchmarks.heldout_draw import SALT


class HeldOutTests(unittest.TestCase):
    def test_questions_match_the_fixed_rules_and_do_not_overlap(self):
        text = (Path(__file__).resolve().parents[1] / "docs" / "HELDOUT.md").read_text()
        self.assertIn(hashlib.sha256(DATA.read_bytes()).hexdigest(), text)
        for group in json.loads(DATA.read_text())["sets"].values():
            keys = [hashlib.sha256(f"{SALT}|{c['id']}".encode()).hexdigest() for c in group["practice"] + group["test"]]
            self.assertEqual(keys, sorted(set(keys)))
            self.assertEqual((len(group["practice"]), len(group["test"])), (10, 20))
            self.assertTrue(re.fullmatch(r"[0-9a-f]{40}", group["commit"]))

    def state(self, url, text, hits=()):
        return {"documents": {"d": {"text": text, "source_id": "s"}}, "sources": {"s": {"reference": url}},
                "discovery_searches": {"q": {"hits": list(hits)}}}

    def test_scoring_uses_whole_words_and_the_known_article(self):
        self.assertEqual(plain("The  U.S. Open!"), "u s open")
        case = {"question": "q", "answers": ["One"]}
        self.assertTrue(score(case, self.state("x", "just one season"))["read"])
        self.assertFalse(score(case, self.state("x", "someone else"))["read"])
        case = {"question": "Does it work?", "pmid": "12"}
        url = "https://pubmed.ncbi.nlm.nih.gov/12/"
        self.assertEqual(score(case, self.state(url, "abstract", [{"url": url, "title": "PMID 12"}])), {"found": True, "read": True})
        self.assertEqual(score(case, self.state("x", "other", [{"url": "y", "title": "Does it work"}])), {"found": True, "read": False})


if __name__ == "__main__":
    unittest.main()
