"""What a list of affected versions says, by the rules of the CVE Record Format, and what changed in that.

The format gives every version a status: the listed ones their own, and every other one the default status. A record without a
default says nothing about the rest. So "affected" with no version and "affected, except from build 5 on" are different
statements, while the same statement can be written in several ways. In a range the start counts and `lessThan` does not, so a range that starts and
ends at the same version holds nothing (`docs/sil-meaning/EMPTY-RANGES.md`). This module reads the statement; it never guesses one.

Pure functions on recorded values. A reading that the rules do not settle is "unclear". Nothing here says who was right, why
something changed, or what a reader did with it.
"""
from __future__ import annotations

import json

# How a package can stand in a list. The words are for people; the keys are what code compares.
SAYS = {
    "all": "every version is affected", "none": "not affected", "listed": "only the listed versions are affected",
    "listed_open": "the listed versions are affected; nothing is said about others", "fixed_from": "affected, up to the fixed version",
    "except": "affected, except for the listed versions", "safe_open": "the listed versions are not affected; nothing is said about others",
    "empty": "named only in a range that starts and ends at the same version, and so holds none", "nothing": "named, without any status", "unclear": "cannot be read with certainty"}
AFFECTED = {"all", "listed", "listed_open", "fixed_from", "except", "empty"}
# Fields that only hold the moment of an edit. Their change says that something was saved, never what.
BOOKKEEPING = {"cna_updated_at", "published_at", "nvd_published_at", "references_count"}


def name_of(row):
    """The name to follow over versions: the package without its path, or else the product."""
    return str(row[2]).rstrip("/").rsplit("/", 1)[-1] if row[2] else str(row[1] or "")


def _open(v):
    return "*" in {str(v.get("lessThan")), str(v.get("lessThanOrEqual"))}


def holds_none(v):
    """A range that starts and ends at the same version. By the format the start counts and `lessThan` does not, so no version is in it."""
    return v.get("lessThan") is not None and not _open(v) and str(v.get("version")) == str(v["lessThan"])


def written(v):
    """One listed version or range, in words."""
    at, before, last = str(v.get("version")), v.get("lessThan"), v.get("lessThanOrEqual")
    start = "" if at in {"0", "unspecified", "None", "*"} else at
    if _open(v):
        return f"{start} and later" if start else "every version"
    if before:
        return f"from {start} and before {before}" if start else f"before {before}"
    if last:
        return f"from {start} up to {last}" if start else f"up to {last}"
    return at


def read(affected, defaults):
    """[{vendor, product, package, name, says, versions, empty}] for each entry of the list. `versions` are the ones that carry the statement,
    `empty` the listed ones that hold no version. When all of them hold none, the statement itself is `empty`, or `all` when they were
    the exceptions to a default of affected."""
    known = {}
    for vendor, product, package, status in defaults or []:
        known.setdefault((vendor, product, package), set()).add(status)
    out = []
    for vendor, product, package, listed in affected or []:
        default = known.get((vendor, product, package), {"unknown"})
        rows = [json.loads(v) if isinstance(v, str) else v for v in listed]
        bad, good = ([v for v in rows if v.get("status") == s] for s in ("affected", "unaffected"))
        changes = any(v.get("changes") for v in rows)
        told = []
        if len(default) != 1 or changes or len(bad) + len(good) != len(rows):
            says = "unclear"
        else:
            says, told = _says(next(iter(default)), bad, good)
        empty = [v for v in told if holds_none(v)] if says in AFFECTED else []
        if empty and len(empty) == len(told):
            # Exceptions that hold no version except nothing: the default status then counts for every version.
            says, told = ("all", []) if says == "except" else ("empty", told)
        out.append({"vendor": vendor, "product": product, "package": package, "name": name_of([vendor, product, package]), "says": says, "versions": [written(v) for v in told],
                    "from": [str(v.get("version")) for v in told] if says == "fixed_from" else [],
                    "empty": [written(v) for v in empty]})
    return out


def _says(default, bad, good):
    if default == "affected":
        if not good:
            return "all", []
        return ("fixed_from" if len(good) == 1 and _open(good[0]) and not bad else "except"), good
    if default == "unaffected":
        return ("listed", bad) if bad else ("none", [])
    return ("listed_open", bad) if bad else ("safe_open", good) if good else ("nothing", [])


def by_name(entries):
    out = {}
    for e in entries:
        out.setdefault((str(e["vendor"] or "").lower(), e["name"].lower()), []).append(e)
    return out


def _statement(rows):
    return sorted({(r["says"], tuple(r["versions"])) for r in rows})


def changes(old, new):
    """What the later list says differently, per package. Another order, path or product line with the same statement is no change of meaning.

    kinds: added, removed, now_affected, now_not_affected, versions_gone, fix_named, fix_everywhere, fix_gone, other_versions, renamed, unclear
    """
    before, after, out = by_name(old), by_name(new), []
    for key in sorted(set(before) | set(after)):
        a, b = before.get(key, []), after.get(key, [])
        name = (b or a)[0]["name"]
        kinds_a, kinds_b = ({r["says"] for r in rows} for rows in (a, b))
        if not a or not b:
            kind = "added" if b else "removed"
        elif _statement(a) == _statement(b):
            if {(r["product"], r["package"]) for r in a} == {(r["product"], r["package"]) for r in b}:
                continue
            kind = "renamed"
        elif "unclear" in kinds_a | kinds_b:
            kind = "unclear"
        elif kinds_a & AFFECTED and not kinds_b & AFFECTED:
            kind = "now_not_affected" if kinds_b == {"none"} else "other_versions"
        elif kinds_b & AFFECTED and not kinds_a & AFFECTED:
            kind = "now_affected"
        elif "fixed_from" in kinds_b and "fixed_from" not in kinds_a:
            kind = "fix_named"
        elif "all" in kinds_a and kinds_b == {"fixed_from"}:
            kind = "fix_everywhere"          # no entry is left that counts every version
        elif "fixed_from" in kinds_a and "fixed_from" not in kinds_b:
            kind = "fix_gone"
        elif kinds_b == {"all"} and kinds_a <= {"listed", "listed_open", "except", "empty"}:
            kind = "versions_gone"
        else:
            kind = "other_versions"
        out.append({"kind": kind, "name": name, "before": _statement(a), "after": _statement(b)})
    return out


def matchable(entries):
    """What a program needs to find the affected versions in this list: `listed` when reading the listed versions is enough,
    `default` when a package is only affected through its default status, `empty` when a listed range holds no version, so that the
    list alone is not enough, `none` when nothing is affected."""
    says = {e["says"] for e in entries}
    return "default" if "all" in says else "empty" if any(e["empty"] for e in entries) else "listed" if says & AFFECTED else "none"


def history(versions):
    """The dated versions of one record as steps that say something else than the one before. A version that only repeats is left out.

    versions: [{at, state, affected, defaults, capture, url}], any order.
    """
    steps, before, state = [], None, None
    for v in sorted(versions, key=lambda v: v["at"]):
        entries = read(v.get("affected"), v.get("defaults"))
        told = changes(before, entries) if before is not None else []
        if before is None or told or v.get("state") != state:
            steps.append({"at": v["at"], "state": v.get("state"), "was": state, "matchable": matchable(entries), "packages": len(by_name(entries)), "entries": len(entries),
                          "says": [{"name": rows[0]["name"], "says": [[s, list(x)] for s, x in _statement(rows)]} for _, rows in sorted(by_name(entries).items())],
                          "changes": [{**c, "before": [[s, list(x)] for s, x in c["before"]], "after": [[s, list(x)] for s, x in c["after"]]} for c in told],
                          "capture": v.get("capture"), "url": v.get("url")})
        before, state = entries, v.get("state")
    return steps


def periods(steps):
    """[(from, until or None)] in which a package counted as affected without any version that a program could compare."""
    out, start = [], None
    for s in steps:
        if s["matchable"] == "default" and start is None:
            start = s["at"]
        elif s["matchable"] != "default" and start is not None:
            out.append([start, s["at"]])
            start = None
    return out + ([[start, None]] if start is not None else [])
