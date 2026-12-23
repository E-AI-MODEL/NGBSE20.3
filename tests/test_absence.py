import tempfile
import unittest
from pathlib import Path

from ngbse import absence
from ngbse.discovery import SearchResult
from ngbse.ledger import Ledger
from ngbse.orchestrator import Policy, execute, report
from ngbse.public_transport import Download

QUESTION = "Does night shift work change glucose tolerance in nurses?"


class WeightlessSeedTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "run.sqlite"

    def run_with(self, pages, answers, *, rounds=3, actions=12, providers=("index",), weightless=True):
        """`answers` maps a query to page names; `pages` maps names to text (None is unreachable)."""
        self.asked = []

        def search(name):
            def call(query, limit):
                self.asked.append((name, query))
                hits = answers.get((name, query), answers.get(query, []))
                return hits if isinstance(hits, SearchResult) else SearchResult(
                    "observed" if hits else "no_result", [{"url": f"https://{h}.example.org/", "title": h} for h in hits])
            return call

        def fetch(endpoint):
            text = pages[endpoint.host.split(".")[0]]
            return Download("observed", text.encode(), "text/plain") if text else Download("unreachable")
        return execute(Ledger.create(self.path), QUESTION, scope="test", providers={p: search(p) for p in providers},
                       policy=Policy(max_actions=actions, max_rounds=rounds), open_discovery=True, open_transport=fetch,
                       structured_research=True, productive_research=True, weightless_seeds=weightless)

    def test_gap_becomes_weightless_seed_and_words_the_next_search(self):
        first = "Night shift work disturbs sleep in nurses. It may change tolerance of heat."
        r = self.run_with({"a": first, "b": "Glucose rises after a night shift."},
                          {QUESTION: ["a"], "glucose night shift": ["b"]})
        self.assertEqual(self.asked[:2], [("index", QUESTION), ("index", "glucose night shift")])
        seed = r["weightless_seeds"][0]
        self.assertEqual((seed["type"], seed["weight"], seed["state"], seed["outcome"]),
                         ("question_term_absent", 0, "searched", "absence_lifted"))
        rounds = list(r["rounds"].values())
        self.assertEqual((rounds[1]["approval"], rounds[1]["seed_outcome"]["weight"]), ("public_gap_policy", 0))
        self.assertTrue(all(g["status"] == "open" for g in r["gaps"].values()))       # nothing is closed or believed
        self.assertEqual(report(Ledger(self.path)), r)

    def test_a_lifted_absence_can_open_a_new_one(self):
        r = self.run_with({"a": "Night shift work in nurses; change of tolerance.", "b": "Glucose is a sugar."},
                          {QUESTION: ["a"], "glucose night shift": ["b"]})
        opened = [s for s in r["weightless_seeds"] if s["type"] == "question_relation_absent"]
        self.assertTrue(opened and all(s["born_in_round"] == 2 for s in opened))
        self.assertIn("What connects 'night' and 'glucose'?", [s["question"] for s in opened])

    def test_nothing_found_is_kept_and_a_failed_search_is_not_called_absence(self):
        text = "Night shift work in nurses; change of tolerance."
        for reply, expected in (([], "still_absent"), (SearchResult("unreachable", []), "not_examined")):
            with self.subTest(expected):
                self.path.unlink(missing_ok=True)
                r = self.run_with({"a": text}, {QUESTION: ["a"], "glucose night shift": reply}, rounds=2)
                self.assertEqual(r["weightless_seeds"][0]["outcome"], expected)

    def test_silent_index_is_asked_again_with_fewer_words(self):
        full = QUESTION
        r = self.run_with({"a": full, "b": full}, {("one", QUESTION): ["a"], ("two", "night shift work"): ["b"]}, providers=("one", "two"))
        self.assertEqual(self.asked, [("one", QUESTION), ("two", QUESTION), ("two", "night shift work")])
        self.assertEqual([(s["type"], s["outcome"]) for s in r["weightless_seeds"]], [("index_silent", "absence_lifted")])

    def test_unused_seeds_expire_and_no_round_repeats_a_topic(self):
        r = self.run_with({"a": "Nurses."}, {QUESTION: ["a"]}, rounds=6, actions=20)
        states = [s["state"] for s in r["weightless_seeds"]]
        self.assertEqual((states.count("searched"), states.count("remembered")), (absence.TTL_ROUNDS, 0))
        self.assertGreater(states.count("expired"), 0)
        self.assertEqual(len({q for _, q in self.asked}), len(self.asked))

    def test_off_by_default_and_weight_cannot_be_written(self):
        r = self.run_with({"a": "Nurses."}, {QUESTION: ["a"]}, weightless=False)
        self.assertEqual((r["gaps"], r["seed_candidates"], len(self.asked)), ({}, {}, 1))
        self.assertNotIn("weightless_seeds", r)
        with self.assertRaises(ValueError):
            execute(Ledger.create(self.path.with_name("x")), "q", scope="s", weightless_seeds=True)
        self.path.unlink()
        seen = []
        original = Ledger.append

        def heavy(ledger, eid, kind, payload, **kw):
            if kind == "seed_outcome_recorded" and not seen:
                seen.append(kind)
                for change in ({"weight": 1}, {"weight": 0.0}, {"outcome": "proven"}):
                    with self.assertRaises(ValueError):
                        original(ledger, eid, kind, {**payload, **change}, **kw)
            return original(ledger, eid, kind, payload, **kw)
        Ledger.append = heavy
        self.addCleanup(setattr, Ledger, "append", original)
        self.run_with({"a": "Nurses."}, {QUESTION: ["a"]})
        self.assertTrue(seen)

    def test_seed_follows_what_one_source_raises_and_the_others_leave_out(self):
        base = "Night shift work and glucose tolerance change in nurses. Sleep, sleep and sleep matter."
        lone = base + " Night shift glucose follows melatonin. Melatonin at night. Melatonin again."
        r = self.run_with({"a": base, "b": lone, "c": base, "d": "Melatonin in night shift work.", "e": "Melatonin in sheep."},
                          {QUESTION: ["a", "b", "c"], "melatonin night shift": ["d"]}, rounds=2)
        self.assertEqual([q for _, q in self.asked], [QUESTION, "melatonin night shift"])
        seed, = [s for s in r["weightless_seeds"] if s["state"] == "searched"]
        self.assertEqual((seed["type"], seed["weight"], seed["outcome"]), ("lone_voice", 0, "absence_lifted"))
        self.assertIn("Why does only one source connect 'melatonin'", seed["question"])
        self.path.unlink()
        r = self.run_with({"a": base, "b": lone, "c": base, "e": "Melatonin in sheep."},
                          {QUESTION: ["a", "b", "c"], "melatonin night shift": ["e"]}, rounds=2)
        self.assertEqual(r["weightless_seeds"][0]["outcome"], "still_absent")     # the word alone is not a second voice

    def test_two_texts_are_too_few_to_speak_of_silence(self):
        base = "Night shift work and glucose tolerance change in nurses."
        r = self.run_with({"a": base, "b": base + " Melatonin melatonin melatonin."}, {QUESTION: ["a", "b"]})
        self.assertNotIn("lone_voice", [s["type"] for s in r["weightless_seeds"]])

    def test_words_are_compared_by_a_crude_stem(self):
        self.assertEqual([w for _, w in absence.terms(QUESTION)], ["night", "shift", "work", "change", "glucose", "tolerance", "nurses"])
        for a, b in (("Nurses", "nurse"), ("changing", "change"), ("studies", "studied"), ("study", "studies"), ("works", "work")):
            self.assertEqual(absence.stem(a), absence.stem(b))
        self.assertNotEqual(absence.stem("shift"), absence.stem("shirt"))


class InquiryComparisonTests(unittest.TestCase):
    def test_fixed_questions_are_new_and_the_measure_is_the_same_for_every_arm(self):
        import hashlib
        import json
        from benchmarks import inquiry
        data = inquiry.FILES["test"].read_bytes()
        text = (Path(__file__).resolve().parents[1] / "docs" / "WEIGHTLESS.md").read_text()
        self.assertIn(hashlib.sha256(data).hexdigest(), text)
        old = json.loads(inquiry.FILES["practice"].read_text())["sets"]
        for name, group in json.loads(data)["sets"].items():
            used = {c["id"] for c in old[name]["practice"] + old[name]["test"]}
            self.assertEqual((len(group["test"]), used & {c["id"] for c in group["test"]}), (15, set()))
        with inquiry.arm("notes"):
            self.assertIs(absence.lone_voices, inquiry.common_voices)
        self.assertIsNot(absence.lone_voices, inquiry.common_voices)

    def test_only_new_angles_beside_the_searched_word_count(self):
        from benchmarks import inquiry

        def state(*texts):
            return {"run": {"question": "night shift glucose"}, "attempts": {"a": {"status": "observed"}},
                    "documents": {str(i): {"text": t, "attempt_id": "a", "format": "text"} for i, t in enumerate(texts)}}
        first = "night shift melatonin sleep"
        after = state(first, first, "night shift melatonin insulin", "glucose shift insulin")
        self.assertEqual(inquiry.new_angles(after, {"0", "1"}, []), ["insulin"])
        self.assertEqual(inquiry.new_angles(after, {"0", "1"}, ["insulin night shift"]), [])


if __name__ == "__main__":
    unittest.main()
