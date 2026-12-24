"""Predeclared exact structured-answer endpoint for fictional controlled facts."""
from __future__ import annotations


def score(reference, response, *, status, observed_source_ids=None):
    if not isinstance(reference,dict) or not reference or any(not isinstance(k,str) or not isinstance(v,str) or not v for k,v in reference.items()):
        raise ValueError("nonempty predeclared reference required")
    if status not in {"observed","refused","failed","unavailable"}:
        raise ValueError("unknown trial outcome")
    if status!="observed":
        return {"trial_status":status,"strict_complete":None,"field_status":None,"citation_status":"not_assessed"}
    if not isinstance(response,dict) or set(response)!={"facts","source_ids"} or not isinstance(response["facts"],dict) or not isinstance(response["source_ids"],list):
        return {"trial_status":"invalid_response_format","strict_complete":False,"field_status":None,"citation_status":"not_assessed"}
    facts=response["facts"]
    statuses={k:("missing" if k not in facts or facts[k] is None else "exact" if facts[k]==v else "different") for k,v in reference.items()}
    if any(not isinstance(x,str) or not x for x in response["source_ids"]):
        citation="invalid_citation_format"
    elif observed_source_ids is None:
        citation="retrieval_not_observed"
    elif not response["source_ids"]:
        citation="not_cited"
    elif not set(response["source_ids"])<=set(observed_source_ids):
        citation="source_not_in_observed_delivery"
    else:
        citation="cited_observed_delivery_source_not_claim_support"
    return {"trial_status":"observed","strict_complete":all(x=="exact" for x in statuses.values()),
        "field_status":statuses,"extra_fields":len(set(facts)-set(reference)),"citation_status":citation}
