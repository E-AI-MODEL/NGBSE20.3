"""Calibrated independent endpoints: origin fidelity, delivered grounding, citations."""
from __future__ import annotations
import json

EXPECTED_KEYS={"facts","source_ids"}


def evaluate(origin,delivered,response,*,status,observed_source_ids,citation_required=True):
    if not origin or not isinstance(origin,dict) or any(type(v) is not str for v in origin.values()):
        raise ValueError("fixed origin facts required")
    if not isinstance(delivered,dict) or not set(delivered)<=set(origin) or any(v is not None and type(v) is not str for v in delivered.values()):
        raise ValueError("invalid verified context projection")
    if status not in {"observed","refused","failed","unavailable"}:raise ValueError("unknown attempt status")
    if status!="observed":
        return {"trial_status":status,"shape_valid":None,"origin_complete":None,"delivered_grounded":None,"citation_status":"not_assessed","all_context_requirements":None}
    valid=isinstance(response,dict) and set(response)==EXPECTED_KEYS and isinstance(response["facts"],dict) and isinstance(response["source_ids"],list)
    if valid:
        valid=all(k in origin and (v is None or type(v) is str) for k,v in response["facts"].items()) and all(type(x) is str and x for x in response["source_ids"])
    if not valid:
        return {"trial_status":"invalid_response_format","shape_valid":False,"origin_complete":False,"delivered_grounded":None,
                "citation_status":"not_assessed","all_context_requirements":False}
    facts=response["facts"]
    origin_fields={}
    grounding_fields={}
    for k,want in origin.items():
        value=facts.get(k);available=delivered.get(k)
        origin_fields[k]="missing" if value is None else "exact" if value==want else "different"
        if available is None:
            grounding_fields[k]="justified_abstention" if value is None else "unsupported_claim"
        else:
            grounding_fields[k]="grounded_exact" if value==available else "missing_delivered_fact" if value is None else "contradicts_delivered"
    if observed_source_ids is None:
        cite="delivery_unobserved"
    elif not response["source_ids"]:
        cite="not_cited"
    elif not set(response["source_ids"])<=set(observed_source_ids):
        cite="outside_observed_delivery"
    else:
        cite="cites_observed_delivery_not_proof_of_support"
    grounded=all(x in {"grounded_exact","justified_abstention"} for x in grounding_fields.values())
    citations_ok=(cite=="cites_observed_delivery_not_proof_of_support") if citation_required else cite not in {"outside_observed_delivery"}
    return {"trial_status":"observed","shape_valid":True,"origin_complete":all(x=="exact" for x in origin_fields.values()),
            "origin_fields":origin_fields,"delivered_grounded":grounded,"grounding_fields":grounding_fields,
            "citation_status":cite,"all_context_requirements":grounded and citations_ok}


def payload_projection(serialized,*,source_label,expected_fields):
    """Deliberately narrow calibration encoding, not a general text parser."""
    if not isinstance(serialized,bytes):raise ValueError("exact serialized bytes required")
    row=json.loads(serialized.decode("utf-8"))
    messages=row["messages"]
    if len(messages)!=2 or messages[0]["role"]!="system" or messages[1]["role"]!="user":
        raise ValueError("unknown calibration message envelope")
    lines=messages[1]["content"].split("\n")
    if len(lines)!=3 or lines[0]!="Source "+source_label+":" or not lines[2].startswith("Question: "):
        raise ValueError("unknown calibration serialization")
    facts=json.loads(lines[1])
    if not isinstance(facts,dict) or not set(facts)<=set(expected_fields) or any(v is not None and type(v) is not str for v in facts.values()):
        raise ValueError("invalid delivered facts")
    return {k:facts.get(k) for k in expected_fields}


def verify_payload(serialized,*,source_label,expected):
    actual=payload_projection(serialized,source_label=source_label,expected_fields=expected)
    if actual!=expected:raise ValueError("serialized context differs from claimed projection")
    return actual
