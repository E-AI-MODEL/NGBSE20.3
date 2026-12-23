"""Deterministic gap harvesting from a replayed Evidence Ledger.

Signals are scoped questions, not proof of missing real-world information.
No model, external calls, automatic gap closure or execution authority.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import defaultdict
from dataclasses import asdict, dataclass

from .ledger import Ledger, canonical, utc_time, expectation_records
from . import absence, structured


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


@dataclass(frozen=True)
class GapCandidate:
    id: str
    type: str
    topic_key: str
    question: str
    expected: str
    rationale: str
    basis: tuple[str, ...]
    candidate_sources: tuple[str, ...]

    def payload(self):
        data = asdict(self)
        del data["id"]
        data["basis"] = list(self.basis)
        data["candidate_sources"] = list(self.candidate_sources)
        return data


def candidate(rule, topic, question, expected, rationale, basis, sources=()):
    topic_key = rule + ":" + digest(topic)
    body = {"type": rule, "topic_key": topic_key, "question": question,
            "expected": expected, "rationale": rationale,
            "basis": sorted(set(basis)), "candidate_sources": sorted(set(sources))}
    return GapCandidate("gap:" + digest(body), rule, topic_key, question, expected,
                        rationale, tuple(body["basis"]), tuple(body["candidate_sources"]))


def usable_observations(state):
    """Compare recorded values, not the truth or authenticity of their source."""
    seen, observations = set(), {}
    for oid, obs in state["observations"].items():
        source = state["sources"][obs["source_id"]]
        attempt = state["attempts"][obs["attempt_id"]]
        if attempt["status"] not in {"observed", "partial"}:
            continue
        if source["kind"] == "generated":
            continue
        if source["kind"] == "fixture" and state["run"]["mode"] != "fixture":
            continue
        if obs["fingerprint"] not in seen:
            observations[oid] = obs
            seen.add(obs["fingerprint"])
    return observations


def source_ids(observations, ids):
    return {observations[oid]["source_id"] for oid in ids}


def detect(snapshot):
    """Produce stable, inspectable candidates from a validated ledger snapshot.

    Expected fields are explicit; no inference from arbitrary absent fields.
    Each rule states what could resolve the question. Different origin labels
    are not evidence of independence. A completed scan is not exhaustive.
    """
    s = snapshot["state"]
    if s["run"] is None:
        return []
    out = []
    obs = usable_observations(s)

    # 1. Operational blind spots: latest attempt for this exact source/query.
    # A no_result is a record of search behavior, not by itself a missing fact.
    latest = {}
    for aid, a in s["attempts"].items():
        latest[(a["source_id"], a["query"])] = (aid, a)
    for (sid, query), (aid, a) in sorted(latest.items()):
        status = a["status"]
        if status in {"observed", "no_result"}:
            continue
        out.append(candidate(
            "source_access", [sid, query],
            f"Can this source be assessed for the recorded query ({status})?",
            "A completed authorized retrieval or documented access limitation",
            f"Latest attempt is {status}; this does not establish absence of information.",
            [sid, aid], [sid]))

    # 2. Compare explicitly expected fields only. An absent field, unavailable
    # source or insufficient version count does not establish a negative fact.
    for eid, exp in sorted(s["expectations"].items()):
        matches, versions = expectation_records(s, exp)
        if len(versions) >= exp["min_versions"]:
            continue
        relevant_attempts = [aid for (sid, _), (aid, _) in latest.items()
                             if sid in exp["source_ids"]]
        out.append(candidate(
            "expected_" + exp["type"], eid,
            f"What recorded observation can meet expectation {eid}: {exp['record']} / {exp['field']}?",
            f"{exp['min_versions']} distinct dated version(s) of the specified field; {exp['purpose']}",
            f"Only {len(versions)} requested version(s) recorded. Other fields and empty searches do not resolve this expectation.",
            [eid, *exp["source_ids"], *matches, *relevant_attempts], exp["source_ids"]))

    # 3. Exact structural version comparisons within ONE declared origin,
    # record and field. Never compare unrelated origins merely because the
    # field name matches. Unverified inputs can show a discrepancy in records.
    series = defaultdict(lambda: defaultdict(list))
    for oid, o in obs.items():
        origin = s["sources"][o["source_id"]]["origin"]
        if origin is not None:
            series[(origin, o["record"], o["field"])][utc_time(o["version_at"])].append(oid)
    for key, by_time in sorted(series.items()):
        origin, record, field = key
        ordered = sorted(by_time, key=lambda stamp: utc_time(stamp))
        values = {t: {obs[oid]["value"] for oid in by_time[t]} for t in ordered}
        for t in ordered:
            if len(values[t]) > 1:
                ids = by_time[t]
                out.append(candidate(
                    "version_conflict", [*key, t],
                    f"Why do records for {record} / {field} disagree at the same declared version time?",
                    "Original version identifiers, exact locators and a reconciled field definition",
                    "Different recorded values share a declared origin, field and UTC version time; neither value is selected as truth.",
                    ids, source_ids(obs, ids)))
        for earlier, later in zip(ordered, ordered[1:]):
            if len(values[earlier]) != 1 or len(values[later]) != 1 or values[earlier] == values[later]:
                continue
            ids = by_time[earlier] + by_time[later]
            out.append(candidate(
                "temporal_change", [*key, earlier, later],
                f"What explains the recorded change in {record} / {field} between {earlier} and {later}?",
                "A dated source revision or authoritative change record, with its documented reason if available",
                "Adjacent recorded versions differ; this is not the exact real-world event time or proof of its cause.",
                ids, source_ids(obs, ids)))

    # 4. Field links and reviewed document judgments are separate evidence
    # tracks. A reviewed passage can supply recorded support, not verified truth.
    by_claim = defaultdict(lambda: defaultdict(list))
    for link in s["links"]:
        by_claim[link["claim_id"]][link["relation"]].append(link["observation_id"])
    reviewed = defaultdict(list)
    for aid, assessment in s["document_assessments"].items():
        reviews = s["document_reviews"].get(aid)
        if reviews and reviews[-1]["status"] == "accepted":
            reviewed[assessment["claim_id"]].append((aid, assessment))

    def document_refs(assessments, only_sources=None):
        basis, sources = set(), set()
        for aid, assessment in assessments:
            for pid in assessment["passage_ids"]:
                sid = s["documents"][s["passages"][pid]["document_id"]]["source_id"]
                if only_sources is None or sid in only_sources:
                    basis.update((aid, pid))
                    sources.add(sid)
        return sorted(basis), sources

    for cid, claim in sorted(s["claims"].items()):
        links = by_claim[cid]
        support = links["supports"]
        counter = links["contradicts"]
        context = links["context"]
        accepted = reviewed[cid]
        doc_support = [(aid, a) for aid, a in accepted if a["relation"] == "supports"]
        doc_counter = [(aid, a) for aid, a in accepted if a["relation"] == "contradicts"]
        doc_support_refs, doc_support_sources = document_refs(doc_support)
        doc_evidence_refs, doc_evidence_sources = document_refs(doc_support + doc_counter)
        all_ids = sorted(set(support + counter + context))
        sources = source_ids(s["observations"], all_ids)
        if not support and not doc_support:
            doc_refs, doc_sources = document_refs(accepted)
            out.append(candidate(
                "claim_evidence", cid,
                f"What recorded evidence would support or refute claim {cid}?",
                "A traceable observation linked to the specific claim, including counterevidence where relevant",
                f"Recorded {claim['type']} has no supporting evidence link. This does not make the claim false.",
                [cid, *all_ids, *doc_refs], sources | doc_sources))
        elif not support:
            out.append(candidate(
                "document_support_unverified", cid,
                f"What further evidence would verify the reviewed passage support for claim {cid}?",
                "Independent or reproducible evidence appropriate to the claim, with source and extraction limits",
                "Accepted passage assessments record support, but remain reviewed judgments, not verified claim links.",
                [cid, *doc_support_refs], doc_support_sources))
        mixed_conflict = bool((support and doc_counter) or (counter and doc_support))
        if support and counter or mixed_conflict:
            extra_refs = doc_evidence_refs if mixed_conflict else []
            extra_sources = doc_evidence_sources if mixed_conflict else set()
            rationale = ("Field links and reviewed passage judgments contain opposing relations. Neither track establishes truth."
                         if mixed_conflict else
                         "Both support and counterevidence were recorded. Relations are declared, not independently validated.")
            out.append(candidate(
                "claim_conflict", cid,
                f"Can the supporting and contradicting observations for claim {cid} be reconciled?",
                "A comparison of original evidence, scope, definitions, versions and relevant conditions",
                rationale, [cid, *support, *counter, *extra_refs],
                source_ids(s["observations"], support + counter) | extra_sources))
        evidence_sources = source_ids(s["observations"], support + counter) | doc_evidence_sources
        unknown = {sid for sid in evidence_sources if s["sources"][sid]["origin"] is None}
        if unknown:
            ids = [oid for oid in support + counter if s["observations"][oid]["source_id"] in unknown]
            doc_unknown_refs, _ = document_refs(doc_support + doc_counter, unknown)
            out.append(candidate(
                "provenance_unknown", cid,
                f"What is the underlying origin of the evidence with unknown provenance for claim {cid}?",
                "An original source or a documented unresolved source lineage",
                "An evidence relation lacks a declared origin; unknown is not independent.",
                [cid, *ids, *doc_unknown_refs], unknown))
        supporting_sources = source_ids(s["observations"], support) | doc_support_sources
        known_origins = {s["sources"][sid]["origin"] for sid in supporting_sources
                         if s["sources"][sid]["origin"] is not None}
        # Same-lineage references are not separate confirmations across either track.
        if len(supporting_sources) > 1 and len(known_origins) == 1 and all(
                s["sources"][sid]["origin"] is not None for sid in supporting_sources):
            out.append(candidate(
                "shared_origin", cid,
                f"Do the cited sources for claim {cid} contain any separate underlying observation?",
                "Original-source lineage; independent observations only if relevant to the claim",
                "Multiple supporting source references have the same declared origin; they are not separate confirmations by count.",
                [cid, *support, *doc_support_refs], supporting_sources))

    # Reviewed passage disagreements and explicit insufficiency remain visible.
    for cid in sorted(s["claims"]):
        assessed = reviewed[cid]
        relations = {a["relation"] for _, a in assessed}
        for rule, condition, rationale in (
                ("document_review_conflict", {"supports", "contradicts"} <= relations,
                 "Reviewed passage assessments disagree; their semantic correctness is not established."),
                ("document_review_insufficient", "insufficient" in relations,
                 "A reviewed assessment explicitly records insufficient passage evidence.")):
            if not condition:
                continue
            relevant = [(aid, a) for aid, a in assessed if a["relation"] in
                        ({"supports", "contradicts"} if rule == "document_review_conflict" else {"insufficient"})]
            basis, sources = document_refs(relevant)
            out.append(candidate(rule, cid, f"What evidence can clarify the passage assessment for claim {cid}?",
                                 "Relevant source passages with scope, method and counterevidence",
                                 rationale, [cid, *basis], sources))

    # Structured differences and alignment uncertainty are productive questions,
    # not verified changes in the world. Exact source payloads remain available.
    if (s.get("orchestration") or {}).get("structured_research"):
        result = structured.report(s)
        for item in result["comparisons"]:
            dids = [item["before_document"], item["after_document"]]
            sources = [s["documents"][did]["source_id"] for did in dids]
            refs_ = [s["sources"][sid]["reference"] for sid in sources]
            topic = [*dids, item["link_ids"]]
            if item["changes_count"]:
                first = item["changes"][0]["field"]
                out.append(candidate("structured_difference", topic,
                    f"What explains the captured representation differences (e.g. field {first[:160]}) between {refs_[0]} and {refs_[1]}?",
                    "Version-specific source documentation, aligned fields and evidence explaining the differences",
                    f"{item['changes_count']} field differences under a declared version relation; record identity and interpretation are unverified.",
                    dids, sources))
            if any(row["status"] != "candidate_alignment" for row in item["alignments"]):
                out.append(candidate("structured_alignment", topic,
                    f"How can the record identities and table structures of {refs_[0]} and {refs_[1]} be aligned?",
                    "Documented stable record keys, schema or comparable observations",
                    "At least one table lacks an unambiguous candidate key mapping or appears in only one captured payload.",
                    dids, sources))
        for link in result["unresolved_links"]:
            did = link.get("document_id")
            if did is not None:
                sid = s["documents"][did]["source_id"]
                out.append(candidate("structured_version_unresolved", [link["id"]],
                    f"Can the declared version reference {link['target']} be obtained and compared?",
                    "A retained comparable structured payload and documented version relationship",
                    link["reason"], [did], [sid]))
    # What the captured texts leave open about the question itself (explicit opt-in).
    if absence.on(s):
        for rule, topic, question, expected, rationale, basis, _ in absence.absences(s):
            out.append(candidate(rule, topic, question, expected, rationale, basis,
                                 {s["documents"][b]["source_id"] for b in basis if b in s["documents"]}))
    order = {"claim_conflict": 0, "version_conflict": 1, "source_access": 2,
             "temporal_change": 3, "provenance_unknown": 4, "shared_origin": 5,
             "claim_evidence": 6}
    return sorted(out, key=lambda gap: (order.get(gap.type, 7), gap.type, gap.topic_key, gap.id))


def harvest(ledger, *, persist=False):
    """Inspect any run; persist new candidates only while a run is active."""
    snapshot = ledger.read()
    candidates = detect(snapshot)
    state = snapshot["state"]
    recorded = state["gaps"]
    added = []
    if persist:
        if state["run"] is None or state["stop"] is not None:
            raise ValueError("Persistence requires an active run; stopped runs are read-only")
        entries = [(g.id, "gap_detected", g.payload()) for g in candidates if g.id not in recorded]
        if entries:
            ledger.append_many(entries, expected_head=snapshot["head"])
            added = [entry[0] for entry in entries]
    current_ids = {g.id for g in candidates}
    prior_only = sorted(gid for gid, gap in recorded.items()
                        if "topic_key" in gap and gid not in current_ids)
    return {"analyzed_head": snapshot["head"],
            "candidates": [{"id": g.id, **g.payload()} for g in candidates],
            "added_ids": added, "prior_only_ids": prior_only,
            "scope": "Recorded signals only; no automatic closure, permission, or proof of truth."}


def main():
    parser = argparse.ArgumentParser(description="Inspect local research gaps without network access.")
    parser.add_argument("journal", help="Existing local SQLite journal")
    parser.add_argument("--persist", action="store_true", help="Append new candidates to an active run")
    args = parser.parse_args()
    print(json.dumps(harvest(Ledger(args.journal), persist=args.persist), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
