"""Private offline link between selected broad units and archived host captures."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
from sampling import SuffixRules,canonical_host,PSL_SHA256,PSL_REVISION,IDNA_VERSION

FRAME_SELECTION_SHA256="1abfefc748e2b7829c0d5ef7f972b670fed3ccb2b8a905764421fddcd0206c8f"

class Admission:
    def __init__(self,psl_path,frame_path):
        self.rules=SuffixRules.pinned(psl_path)
        raw=Path(frame_path).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=FRAME_SELECTION_SHA256:
            raise ValueError("private frame selection digest mismatch")
        records=json.loads(raw)
        self.selected={x["domain"] for x in records}
        if len(records)!=len(self.selected) or len(self.selected)!=100000:
            raise ValueError("private frame selection cardinality mismatch")
        self.provenance={"psl_revision":PSL_REVISION,"psl_sha256":PSL_SHA256,"idna_version":IDNA_VERSION,
                         "frame_selection_sha256":FRAME_SELECTION_SHA256,"frame_id":"N4ZGW"}
    @staticmethod
    def canonical(value):
        return canonical_host(value)
    def domain_unit(self,hostname,sample):
        unit=self.rules.registrable(hostname)
        if not unit:raise ValueError("hostname has no pinned registrable domain unit")
        if sample=="broad" and unit not in self.selected:
            raise ValueError("domain not in frozen broad selection")
        return unit
