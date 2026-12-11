import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from ngbse.discovery import SearchResult
from ngbse.ledger import Ledger
from ngbse.orchestrator import execute, Policy, report
from ngbse.public_transport import Download
from ngbse import productive

NEW = "https://measurements.example.org/latest.json"
OLD = "https://archive.example.net/previous.json"
METHOD = "https://method.example.com/record-schema"
EXTRA = "https://unrelated.example.org/data"
QUESTION = "river measurement"


def json_doc(old=False):
    return Download("observed", json.dumps({
        "metadata": {"previousVersion": OLD} if not old else {"nextVersion": NEW},
        "records": [{"code": "A", "remark": "Unknown-private-value" if old else "Known-private-value"},
                    {"code": "B", "remark": ""}, {"code": "C", "remark": ""}]
    }).encode(), "application/json")


def hit(url):
    return {"url": url, "title": "Public measurement records"}


class ProductiveTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.ledger = Ledger.create(Path(temp.name) / "run.sqlite")

    def run_case(self, follow_hits=None, *, enabled=True, actions=5, rounds=2, method=None, provider=None):
        def search(query, limit):
            if query == QUESTION:
                return SearchResult("observed", [hit(NEW), hit(EXTRA)])
            return SearchResult("observed", follow_hits or [hit(METHOD)])
        provider = provider or Mock(side_effect=search)
        docs = {NEW: json_doc(), OLD: json_doc(True),
                METHOD: method or Download("observed", b"River measurement remark code schema documentation.", "text/plain"),
                EXTRA: Download("observed", b"Unrelated measurements", "text/plain")}
        transport = Mock(side_effect=lambda ep: docs.get(ep.reference, Download("unreachable")))
        result = execute(self.ledger, QUESTION, scope="Public synthetic records",
                         providers={"index": provider}, open_discovery=True, structured_research=True,
                         productive_research=enabled, open_transport=transport,
                         policy=Policy(max_actions=actions, max_rounds=rounds, hits_per_search=2))
        return result, provider, transport

    def test_difference_drives_followup_and_reserves_budget(self):
        r, provider, transport = self.run_case()
        self.assertEqual(r["actions"], 5)
        self.assertEqual(len(r["rounds"]), 2)
        f, = r["productive_followups"]
        self.assertEqual(f["gap_type"], "structured_difference")
        self.assertEqual(f["approval"], "public_gap_policy")
        self.assertEqual(f["gap_status"], "open")
        self.assertEqual(f["outcome"], "new_capture")
        self.assertEqual(f["new_capture_count"], 1)
        self.assertEqual(f["captures"][0]["reference"], METHOD)
        self.assertTrue(f["captures"][0]["passage_ids"])
        self.assertIn("remark", f["query"])
        self.assertNotIn("private-value", f["query"])
        self.assertNotIn("https://", f["query"])
        self.assertEqual(provider.call_args_list[1].args[0], f["query"])
        self.assertEqual([x.args[0].reference for x in transport.call_args_list], [NEW, OLD, METHOD])
        seed = r["seed_candidates"][f["candidate_id"]]
        self.assertEqual(seed["task"], "gap_discovery")
        self.assertTrue(set(r["gaps"][f["gap_id"]]["basis"]) <= set(seed["basis"]))
        self.assertEqual(r["model_jobs"], {})
        self.assertEqual(report(Ledger(self.ledger.path)), r)

    def test_default_does_not_execute_rule_search(self):
        r, provider, _ = self.run_case(enabled=False)
        self.assertEqual(provider.call_count, 1)
        self.assertNotIn("productive_followups", r)
        self.assertTrue(any(g["type"] == "structured_difference" for g in r["current_gaps"]))

    def test_duplicate_reference_not_retrieved(self):
        r, provider, transport = self.run_case([hit(NEW), hit(OLD)])
        f, = r["productive_followups"]
        self.assertEqual(f["outcome"], "no_new_capture")
        self.assertEqual(f["new_capture_count"], 0)
        self.assertEqual(f["gap_status"], "open")
        self.assertEqual(transport.call_count, 2)
        self.assertEqual(provider.call_count, 2)

    def test_identical_bytes_not_new_capture(self):
        r, _, transport = self.run_case(method=json_doc())
        f, = r["productive_followups"]
        self.assertEqual(transport.call_count, 3)
        self.assertEqual(f["outcome"], "no_new_capture")
        self.assertFalse(f["captures"][0]["new_bytes"])

    def test_failed_followup_preserved(self):
        r, _, _ = self.run_case(method=Download("blocked"))
        f, = r["productive_followups"]
        self.assertEqual(f["outcome"], "no_new_capture")
        self.assertEqual(f["attempts"][0]["status"], "blocked")
        self.assertEqual(f["gap_status"], "open")

    def test_insufficient_budget_does_not_fake_followup(self):
        r, provider, _ = self.run_case(actions=3)
        self.assertEqual(provider.call_count, 1)
        self.assertEqual(r["productive_followups"], [])
        self.assertTrue(r["seed_candidates"])
        self.assertEqual(r["reason"], "action_budget")

    def test_opt_in_required(self):
        for kwargs in ({"structured_research": False, "open_discovery": True},
                       {"structured_research": True, "open_discovery": True, "policy": Policy(max_rounds=1)}):
            with self.assertRaises(ValueError):
                execute(self.ledger, QUESTION, scope="Public", providers={"index": Mock()},
                        productive_research=True, **kwargs)
        self.assertEqual(self.ledger.read()["head"]["count"], 0)

    def test_forged_rule_query_not_executable(self):
        checked = []
        def search(query, limit):
            if query == QUESTION:
                return SearchResult("observed", [hit(NEW)])
            state = self.ledger.read()["state"]
            row = list(state["orchestration_rounds"].values())[-1]
            seed = dict(state["seed_candidates"][row["candidate_id"]])
            seed["query"] = "arbitrary forged query"
            with self.assertRaises(ValueError):
                self.ledger.append(productive.candidate_id(seed), "seed_candidate_recorded", seed)
            checked.append(True)
            return SearchResult("observed", [hit(METHOD)])
        r, _, _ = self.run_case(provider=Mock(side_effect=search))
        self.assertEqual(checked, [True])
        self.assertEqual(r["productive_followups"][0]["outcome"], "new_capture")

    def test_datacite_related_query(self):
        parent = "10.1234/concept"
        new = "https://api.datacite.org/dois/10.1234/new"
        old = "https://api.datacite.org/dois/10.1234/old"
        third = "https://api.datacite.org/dois/10.1234/other"
        def make(doi, rels, val):
            return Download("observed", json.dumps({"data": {"id": doi, "attributes": {
                "version": val, "relatedIdentifiers": [{"relatedIdentifierType": "DOI",
                "relationType": role, "relatedIdentifier": ident} for role, ident in rels]}}}).encode(), "application/json")
        docs = {new: make("10.1234/new", [("IsNewVersionOf", "10.1234/old"), ("IsVersionOf", parent)], "2"),
                old: make("10.1234/old", [("IsVersionOf", parent)], "1"),
                third: make("10.1234/other", [("IsVersionOf", parent)], "other")}
        p = Mock(side_effect=lambda q, limit: SearchResult("observed", [hit(new if q == QUESTION else third)]))
        r = execute(self.ledger, QUESTION, scope="Public metadata",
                    providers={"datacite-metadata": p}, open_discovery=True, structured_research=True,
                    productive_research=True, open_transport=lambda ep: docs[ep.reference],
                    policy=Policy(max_actions=5, max_rounds=2, hits_per_search=1))
        f, = r["productive_followups"]
        self.assertIn('relatedIdentifiers.relatedIdentifier:"10.1234/concept"', f["query"])
        self.assertIn('suffix:"new"', f["query"])
        self.assertIn('suffix:"old"', f["query"])
        self.assertEqual(f["captures"][0]["reference"], third)
        self.assertEqual(f["new_capture_count"], 1)
        self.assertEqual(f["searches"][0]["provider"], "datacite-metadata")
