"""Regression derived from the two public GFED metadata captures on Theory7.
Fixtures are reduced synthetic records, not copies of the original raw payloads.
"""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ngbse import structured
from ngbse.discovery import SearchResult
from ngbse.ledger import Ledger
from ngbse.orchestrator import execute, Policy, report
from ngbse.public_transport import Download

QUESTION = 'titles.title:(emissions OR "greenhouse gas") AND types.resourceTypeGeneral:Dataset AND relatedIdentifiers.relationType:IsNewVersionOf'
PREFIX = "https://api.datacite.org/dois/"
GFED = "10.18739/a26m3361s"
NRT = "10.18739/a22v2cc71"
URN = {GFED: "urn:uuid:5fc95412-b17e-49f3-bf78-10f65ff1ccab",
       NRT: "urn:uuid:528b9696-e5c3-4074-8623-ef475d8f46c7"}
OLD = "10.1234/older"
OTHER = "10.1234/other"


def metadata(doi, rel=None, own=None):
    a = {"titles": [{"title": "Fire emissions test record"}], "version": "2" if rel else "1"}
    if rel:
        a["relatedIdentifiers"] = [{"relationType": "IsNewVersionOf", "relatedIdentifierType": "URN",
                                     "relatedIdentifier": rel}]
    if own:
        a["identifiers"] = [{"identifierType": "URN", "identifier": own}]
        a["alternateIdentifiers"] = [{"alternateIdentifierType": "URN", "alternateIdentifier": own}]
    return Download("observed", json.dumps({"data": {"id": doi, "attributes": a}}).encode(), "application/json")


class UrnVersionTests(unittest.TestCase):
    def run_case(self, mode="empty", actions=6, rounds=2, legacy=False, bad=False):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        ledger = Ledger.create(Path(temp.name) / "run.sqlite")
        queries, fetched = [], []
        docs = {NRT: metadata(NRT, 'urn:uuid:x" OR *' if bad else URN[NRT]),
                GFED: metadata(GFED, 'urn:uuid:y?evil' if bad else URN[GFED])}
        def hit(doi):
            return {"url": PREFIX + doi, "title": "Fire emissions"}
        def search(query, limit):
            queries.append(query)
            if query == QUESTION:
                return SearchResult("observed", [hit(NRT), hit(GFED)][:limit])
            if mode == "empty":
                return SearchResult("no_result", [])
            urn = next(u for u in URN.values() if u in query)
            docs[OLD] = metadata(OLD, rel=urn if mode == "related" else None,
                                 own=urn if mode in ("match", "ambiguous") else None)
            if mode == "ambiguous":
                docs[OTHER] = metadata(OTHER, own=urn)
                return SearchResult("observed", [hit(OLD), hit(OTHER)][:limit])
            return SearchResult("observed", [hit(OLD)])
        def transport(endpoint):
            fetched.append(endpoint.reference)
            return docs[endpoint.reference[len(PREFIX):]]
        kwargs = dict(scope="Public synthetic metadata", providers={"datacite-metadata": search},
                      open_discovery=True, structured_research=True, productive_research=True,
                      open_transport=transport, policy=Policy(max_actions=actions, max_rounds=rounds, hits_per_search=2))
        if legacy:
            with patch.object(structured, "version_scan", structured.version_links):
                r = execute(ledger, QUESTION, **kwargs)
        else:
            r = execute(ledger, QUESTION, **kwargs)
        self.assertEqual(report(Ledger(ledger.path)), r)
        return r, queries, fetched

    def test_real_case_shape_no_match_stays_open(self):
        r, queries, fetched = self.run_case()
        self.assertEqual(len(queries), 2)
        self.assertEqual(r["actions"], 4)
        self.assertEqual(len(r["rounds"]), 2)
        self.assertEqual(len(r["structured"]["unresolved_links"]), 2)
        self.assertEqual({x["target"] for x in r["structured"]["unresolved_links"]}, set(URN.values()))
        self.assertEqual(len(r["structured"]["comparisons"]), 0)
        self.assertEqual(len([g for g in r["current_gaps"] if g["type"] == "structured_version_unresolved"]), 2)
        self.assertTrue(any('identifiers.identifier:"' + u + '"' in queries[1] for u in URN.values()))
        self.assertEqual(r["productive_followups"][0]["outcome"], "no_new_capture")
        self.assertEqual(r["productive_followups"][0]["gap_status"], "open")
        self.assertEqual(fetched, [PREFIX + NRT, PREFIX + GFED])
        self.assertEqual(r["model_jobs"], {})

    def test_unique_own_identifier_supports_candidate_metadata_comparison(self):
        r, _, fetched = self.run_case("match")
        c, = r["structured"]["comparisons"]
        self.assertEqual(c["scope"], "metadata_only")
        self.assertEqual(c["status"], "candidate_structural_comparison")
        self.assertEqual(len(r["structured"]["unresolved_links"]), 1)
        self.assertEqual(r["productive_followups"][0]["gap_status"], "open")
        self.assertEqual(fetched[-1], PREFIX + OLD)

    def test_related_identifier_not_identity(self):
        r, _, _ = self.run_case("related")
        self.assertEqual(r["structured"]["comparisons"], [])
        self.assertEqual(r["productive_followups"][0]["outcome"], "new_capture")
        self.assertEqual(r["productive_followups"][0]["gap_status"], "open")

    def test_multiple_claimed_own_identifiers_stay_ambiguous(self):
        r, _, fetched = self.run_case("ambiguous")
        self.assertEqual(len(fetched), 4)
        self.assertFalse(r["structured"]["comparisons"])
        self.assertTrue(any("Ambiguous" in x["reason"] for x in r["structured"]["unresolved_links"]))

    def test_legacy_journal_replay(self):
        r, queries, _ = self.run_case(legacy=True)
        self.assertEqual(len(queries), 1)
        self.assertEqual(r["reason"], "no_productive_task")
        self.assertFalse(r["structured"]["unresolved_links"])
        self.assertFalse(r["seed_candidates"])
        self.assertTrue(all("identifiers" not in s for s in r["structured"]["link_scans"].values()))

    def test_unsafe_urn_never_becomes_query_or_url(self):
        r, queries, fetched = self.run_case(bad=True)
        self.assertEqual(len(queries), 1)
        self.assertEqual(len(fetched), 2)
        self.assertFalse(r["structured"]["unresolved_links"])
        self.assertFalse(r["seed_candidates"])
