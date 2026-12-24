"""Offline sampling identity and deterministic rank-stratified selection.

No acquisition, scanning or enrichment occurs here. Domain units are ICANN
registrable domains; private PSL boundaries are separately reported as site units.
Unknown suffixes are deliberately excluded (not declared nonexistent).
"""
from __future__ import annotations

import hashlib
import ipaddress
from collections import Counter
import re
from pathlib import Path

import idna

PSL_SHA256 = "7ecd6f01abce58910eafb7c4c6995ef2110c2bb1c492e25744cc0c9f4546d041"
PSL_REVISION = "fb7b2f6c14cfb03225337305b59adbc9a0fadc1e"
IDNA_VERSION = "3.18"
SELECTION_VERSION = "1.0.0"


def canonical_host(value):
    if not isinstance(value, str) or not value or value != value.strip() or value.startswith("."):
        raise ValueError("invalid hostname")
    if value.endswith("."):
        value = value[:-1]
    try:
        result = idna.encode(value, uts46=True, std3_rules=True, transitional=False).decode("ascii").lower()
        ipaddress.ip_address(result)
    except idna.IDNAError as exc:
        raise ValueError("invalid hostname") from exc
    except ValueError:
        return result
    raise ValueError("IP address is not a DNS hostname")


class SuffixRules:
    def __init__(self, content, expected_sha256):
        if hashlib.sha256(content).hexdigest() != expected_sha256:
            raise ValueError("PSL digest mismatch")
        if idna.__version__ != IDNA_VERSION:
            raise ValueError("IDNA version differs from protocol")
        self.rules = {"ICANN": set(), "PRIVATE": set()}
        self.sha256 = expected_sha256
        section = None
        seen = set()
        for line in content.decode("utf-8").splitlines():
            line = line.strip()
            marker = re.fullmatch(r"// ===(BEGIN|END) (ICANN|PRIVATE) DOMAINS===", line)
            if marker:
                action, name = marker.groups()
                if action == "BEGIN":
                    if section or name in seen:
                        raise ValueError("duplicate or nested PSL section")
                    section = name
                    seen.add(name)
                elif section != name:
                    raise ValueError("unbalanced PSL section")
                else:
                    section = None
            elif line and not line.startswith("//"):
                if not section:
                    raise ValueError("PSL rule outside section")
                prefix = "!" if line.startswith("!") else "*." if line.startswith("*.") else ""
                self.rules[section].add(prefix + canonical_host(line[len(prefix):]))
        if section or seen != {"ICANN", "PRIVATE"} or not self.rules["ICANN"]:
            raise ValueError("missing PSL section")
        self.all_rules = self.rules["ICANN"] | self.rules["PRIVATE"]

    @classmethod
    def pinned(cls, path):
        return cls(Path(path).read_bytes(), PSL_SHA256)

    def registrable(self, value, *, private=False, allow_unknown=False):
        if value is None:
            return None
        try:
            labels = canonical_host(value).split(".")
        except ValueError:
            return None
        rules = self.all_rules if private else self.rules["ICANN"]
        match, exception = [], []
        for i in range(len(labels)):
            tail = ".".join(labels[i:])
            if "!" + tail in rules:
                exception.append(len(labels) - i - 1)
            if tail in rules:
                match.append(len(labels) - i)
            if i > 0 and "*." + tail in rules:
                match.append(len(labels) - i + 1)
        if exception:
            size = max(exception)
        elif match:
            size = max(match)
        elif allow_unknown:
            size = 1  # only upstream specification-conformance checks
        else:
            return None
        return ".".join(labels[-(size + 1):]) if len(labels) > size else None


def select_ranked(rows, rules, *, frame_size, strata=10, per_stratum=10000, seed):
    """Rank positions partition the frozen frame; duplicate hosts map to earliest rank.

    This routine expects the entire declared frame, not arbitrary partial rows.
    Insufficient eligible units fail explicitly; no post-outcome reallocation.
    """
    if any(type(n) is not int or n < 1 for n in (frame_size, strata, per_stratum)) or strata > frame_size:
        raise ValueError("invalid sampling dimensions")
    if not isinstance(seed,str) or not seed or len(seed)>256:
        raise ValueError("predeclared selection seed required")
    rank_map = {}
    seen = set()
    exclusions = Counter()
    for rank, hostname in rows:
        if type(rank) is not int or not 1 <= rank <= frame_size or rank in seen:
            raise ValueError("unknown or duplicate frame rank")
        seen.add(rank)
        unit = rules.registrable(hostname)
        if unit is None:
            exclusions["unmappable_host"] += 1
        elif unit in rank_map:
            rank_map[unit] = min(rank, rank_map[unit])
            exclusions["duplicate_domain_unit"] += 1
        else:
            rank_map[unit] = rank
    if len(seen) != frame_size:
        raise ValueError("incomplete frame")
    groups = [[] for _ in range(strata)]
    for unit,rank in rank_map.items():
        bucket = (rank - 1) * strata // frame_size
        score = hashlib.sha256((SELECTION_VERSION+"\0"+seed+"\0"+unit).encode()).hexdigest()
        groups[bucket].append((score, unit, rank))
    counts = [len(g) for g in groups]
    if min(counts) < per_stratum:
        raise ValueError(f"insufficient eligible domains in strata: {counts}")
    # Output is an internal sampling queue, not a public list of targets.
    selected = [{"stratum":i+1,"domain":unit,"rank":rank}
                for i,g in enumerate(groups) for _,unit,rank in sorted(g)[:per_stratum]]
    return {"selection_version":SELECTION_VERSION,"psl_sha256":rules.sha256,"frame_size":frame_size,
            "eligible_by_stratum":counts,"exclusions":dict(exclusions),"selected":selected}
