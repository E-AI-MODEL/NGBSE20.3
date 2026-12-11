import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from ngbse.discovery import SearchResult
from ngbse.discovery_adapters import datacite_metadata
from ngbse.ledger import Ledger
from ngbse.orchestrator import execute, Policy, report
from ngbse.public_transport import Download
from ngbse import structured


NEW = "https://data.example.org/releases/latest.json"
OLD = "https://archive.example.net/snapshots/earlier.json"


def dataset(old=False):
    # The caller names neither the record key nor the changed fields.
    rows = [{"stationCode": "A", "metrics": {"count": 3, "remark": "Unknown" if old else "Known",
                                             **({"extra": None} if old else {})}},
            {"stationCode": "B", "metrics": {"count": 3, "remark": None}},
            {"stationCode": "C" if old else "D", "metrics": {"count": 3, "remark": ""}}]
    if not old:
        rows.reverse()
        rows[2]["metrics"]["added"] = None
    return {"metadata": {"version": 1 if old else 2,
                         **({"nextVersion": NEW} if old else {"previousVersion": OLD})},
            "measurements": rows}


class StructuredTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.ledger = Ledger.create(Path(temp.name) / "run.sqlite")

    def execute(self, docs, url=NEW, actions=5, **kwargs):
        def transport(endpoint):
            return docs.get(endpoint.reference, Download("unreachable"))
        return execute(self.ledger, "public measurement records", scope="Synthetic public datasets",
                       providers={"index": Mock(return_value=SearchResult("observed", [{"url": url, "title": "Public measurement records"}]))},
                       open_discovery=True, structured_research=True, open_transport=transport,
                       policy=Policy(max_actions=actions, max_rounds=1), **kwargs)

    def json_download(self, value):
        return Download("observed", json.dumps(value).encode(), "application/json")

    def test_discover_previous_version_compare_unknown_fields_and_replay(self):
        r = self.execute({NEW: self.json_download(dataset()), OLD: self.json_download(dataset(True))})
        self.assertEqual(r["actions"], 3)
        self.assertEqual(len(r["searches"]), 1)
        self.assertEqual(len(r["admitted_sources"]), 2)
        self.assertTrue(any("link_id" in a for a in r["admitted_sources"].values()))
        self.assertEqual(len(r["structured"]["comparisons"]), 1)
        c = r["structured"]["comparisons"][0]
        self.assertEqual(c["scope"], "captured_payload")
        self.assertEqual(c["alignments"][0]["keys"], ["/stationCode"])
        self.assertEqual(c["alignments"][0]["matched"], 2)
        self.assertEqual(c["alignments"][0]["before_only_count"], 1)
        self.assertEqual(c["alignments"][0]["after_only_count"], 1)
        fields = {v["field"]: v for v in c["changes"]}
        remark = fields["/metrics/remark"]
        self.assertEqual((remark["before"]["value"], remark["after"]["value"]), ("Unknown", "Known"))
        self.assertEqual(remark["before_locator"], "/measurements/0/metrics/remark")
        self.assertEqual(remark["after_locator"], "/measurements/2/metrics/remark")
        self.assertEqual(fields["/metrics/extra"]["after"], {"state": "missing"})
        self.assertEqual(fields["/metrics/extra"]["before"]["type"], "null")
        self.assertEqual(fields["/metrics/added"]["before"], {"state": "missing"})
        self.assertTrue(any(g["type"] == "structured_difference" for g in r["current_gaps"]))
        self.assertFalse(r["model_jobs"])
        self.assertEqual(report(Ledger(self.ledger.path)), r)
        for did, d in self.ledger.read()["state"]["documents"].items():
            self.assertEqual(structured.sha(structured.retained(self.ledger.read()["state"], did)), d["raw_sha256"])

    def test_large_truncated_text_retains_full_raw(self):
        raw = b"\xef\xbb\xbf" + json.dumps({"description": "x" * 210_000, "readings": [{"name": "a", "v": 1}, {"name": "b", "v": 2}]}).encode()
        r = self.execute({NEW: Download("observed", raw, "application/json")})
        did, doc = next(iter(r["documents"].items()))
        self.assertTrue(doc["truncated"])
        state = self.ledger.read()["state"]
        self.assertGreater(len(state["structured_raw"][did]), 1)
        self.assertEqual(structured.retained(state, did), raw)
        self.assertEqual(r["structured"]["profiles"][did]["status"], "inspected")
        self.assertEqual(r["structured"]["profiles"][did]["tables"][0]["rows"], 2)

    def test_csv_profile_strings_and_null_differ(self):
        r = self.execute({NEW: Download("observed", b"code,reading,comment\n001,3,\n002,3,Unknown\n", "text/csv")})
        p = next(iter(r["structured"]["profiles"].values()))
        self.assertEqual(p["status"], "inspected")
        self.assertIn("/code", p["tables"][0]["candidate_keys"])
        self.assertEqual(p["tables"][0]["fields"][0]["types"], {"string": 2})

    def test_duplicate_json_keys_and_malformed_csv_not_analyzed(self):
        for raw, fmt in ((b'{"x":1,"x":2}', "json"), (b"a,b\n1\n", "csv"), (b'{"x":NaN}', "json")):
            with self.assertRaises(ValueError):
                structured.parse(raw, fmt)

    def test_parse_limit_explicit(self):
        with self.assertRaises(structured.AnalysisLimit):
            structured.parse(("[" * 35 + "0" + "]" * 35).encode(), "json")

    def test_conflicting_unique_keys_no_record_difference_claim(self):
        a = [{"code": "A", "serial": 1, "reading": 5}, {"code": "B", "serial": 2, "reading": 5}]
        b = [{"code": "A", "serial": 2, "reading": 9}, {"code": "B", "serial": 1, "reading": 9}]
        c = structured.compare(structured.layout(a), structured.layout(b))
        self.assertEqual(c["alignments"][0]["status"], "ambiguous_alignment")
        self.assertEqual(c["changes"], [])

    def test_types_and_exact_decimal_representation(self):
        a = structured.parse(b'{"x":0.1234567890123456789,"y":true,"z":null}', "json")
        b = structured.parse(b'{"x":0.1234567890123456788,"y":1,"z":""}', "json")
        c = structured.compare(structured.layout(a), structured.layout(b))
        self.assertEqual(c["changes_count"], 3)
        self.assertEqual(c["changes"][0]["before"]["value"], "0.1234567890123456789")

    def test_unavailable_previous_version_remains_open(self):
        r = self.execute({NEW: self.json_download(dataset())}, actions=2)
        self.assertEqual(r["actions"], 2)
        self.assertEqual(r["structured"]["comparisons"], [])
        self.assertEqual(r["structured"]["unresolved_links"][0]["target"], OLD)
        self.assertTrue(any(g["type"] == "structured_version_unresolved" for g in r["current_gaps"]))

    def test_doi_metadata_search_and_version_link(self):
        new = "https://api.datacite.org/dois/10.1234/new"
        old = "https://api.datacite.org/dois/10.1234/old"
        source = {"data": {"id": "10.1234/new", "attributes": {"titles": [{"title": "Example data"}],
                   "version": "2", "relatedIdentifiers": [{"relationType": "IsNewVersionOf",
                   "relatedIdentifierType": "DOI", "relatedIdentifier": "10.1234/old"}]}}}
        previous = {"data": {"id": "10.1234/old", "attributes": {"version": "1"}}}
        hit = datacite_metadata("example", 2, transport=Mock(return_value=Download(
            "observed", json.dumps({"data": [source["data"]]}).encode())))
        self.assertEqual(hit.hits[0]["url"], new)
        r = self.execute({new: self.json_download(source), old: self.json_download(previous)}, url=new)
        self.assertEqual(r["structured"]["comparisons"][0]["scope"], "metadata_only")
        self.assertTrue(any(v["resolver"] == "datacite-doi" for v in self.ledger.read()["state"]["version_links"].values()))

    def test_unrelated_data_and_unsafe_references_not_followed(self):
        body = {"records": [{"previousVersion": OLD}],
                "previousVersion": "https://user@example.org/path",
                "nextVersion": "https://127.0.0.1/x"}
        r = self.execute({NEW: self.json_download(body)})
        self.assertEqual(r["actions"], 2)
        self.assertEqual(r["structured"]["comparisons"], [])

    def test_chunk_encoding_and_missing_chunk_rejected(self):
        with self.assertRaises(ValueError):
            structured.validate_chunk("YQ==", 1, 1)
        with self.assertRaises(ValueError):
            structured.validate_chunk("!!!!", 0, 3)
        with self.assertRaises(ValueError):
            structured.retained({"documents": {"x": {"raw_size": 1, "raw_sha256": "0"*64}},
                                "structured_raw": {"x": ["YQ=="]}}, "x")
