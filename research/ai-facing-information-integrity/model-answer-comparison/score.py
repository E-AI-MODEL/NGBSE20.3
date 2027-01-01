"""Score recorded neutral answers; this does not regenerate model responses."""
import json
from pathlib import Path

def score(data):
    cases = {c["id"]: c for c in data["cases"]}
    assert len(cases) == 6
    result = {}
    for arm, repeats in data["observations"].items():
        assert len(repeats) == 2
        vectors = []
        counts = dict(outputs=0, full_reference_agreement=0, changed_agreement=0,
                      changed_abstention=0, changed_opposite=0, controls_agreement=0,
                      controls_total=0, literal_evidence_present=0)
        for answers in repeats:
            assert len(answers) == len(cases)
            assert {a["id"] for a in answers} == set(cases)
            vectors.append([a["label"] for a in answers])
            for a in answers:
                c = cases[a["id"]]
                label = a["label"]
                assert label in {"YES", "NO", "UNKNOWN"}
                match = label == c["full_source_reference"]
                counts["outputs"] += 1
                counts["full_reference_agreement"] += int(match)
                if c["changed"]:
                    counts["changed_agreement"] += int(match)
                    counts["changed_abstention"] += int(label == "UNKNOWN" and not match)
                    counts["changed_opposite"] += int(label != "UNKNOWN" and not match)
                else:
                    counts["controls_total"] += 1
                    counts["controls_agreement"] += int(match)
                assert a["evidence"] == "not stated" or a["evidence"] in c[arm + "_context"]
                counts["literal_evidence_present"] += 1
        counts["repeat_label_vectors_identical"] = vectors[0] == vectors[1]
        result[arm] = counts
    assert result["full"]["full_reference_agreement"] == 12
    assert result["reduced"]["full_reference_agreement"] == 6
    assert result["reduced"]["changed_abstention"] == 4
    assert result["reduced"]["changed_opposite"] == 2
    assert all(x["controls_agreement"] == x["controls_total"] == 6 for x in result.values())
    assert all(x["repeat_label_vectors_identical"] for x in result.values())
    return result

if __name__ == "__main__":
    data = json.loads(Path(__file__).with_name("observations.json").read_text(encoding="utf-8"))
    print(json.dumps(score(data), indent=2, sort_keys=True))
