"""What the captured texts leave open about the question, as gaps for weightless seeds.

Four absences can be read without a model. The first goes beyond the question: a theme that one source connects
with it while the others stay silent. What is said often starts to pass for what is true, so a weightless seed
follows what is hardly said. The others are a word of the question that no captured text mentions, two words
that never meet in one passage, and an index that returned nothing. Words are compared by a crude stem, so a
synonym or a translation counts as absent. Each is a reason to ask, never a finding that something is missing.
"""
from __future__ import annotations

import re
from collections import Counter
from functools import lru_cache
from itertools import combinations

MAX_TERMS = 8
WINDOW, STEP = 800, 600          # the passage size of document_contract.ranked_ranges
TTL_ROUNDS = 2                   # a seed that has not led to a search two rounds after its birth expires
WEIGHT = 0                       # nothing in this code can raise it: remembered is not believed
RULES = {"lone_voice": 3, "question_term_absent": 4, "question_relation_absent": 5, "index_silent": 6}
VOICES, MENTIONS, THEMES = 3, 3, 8     # texts needed to speak of silence, uses in the one text, seeds kept per moment
COMMON = frozenset("""a about after again all also am an and any are as at be been before being between both but by can come could
did do does done during each else ever every few first for from get give go goes had has have he her here hers him his how i if in into
is it its just last like made make many may me might more most much must my new no nor not now of off on once one only or other our out
over own said same say see shall she should so some such than that the their them then there these they this those through to too under
until up upon us use used using very was way we well were what when where which while who whom whose why will with within without would
yes yet you your
aan al alle als bij dan dat de deze die dit door een en er geen had heb hebben heeft het hij hoe hun ik in is je kan kunnen maar meer met
na naar niet nog nu of om omdat onder ook op over te tegen tot uit van veel voor waar waarom wanneer wat we wel welk welke werd wie wij
worden wordt zal ze zich zij zijn zo zou""".split())


def stem(word):
    word = word.casefold()
    for end in ("ing", "ies", "ied", "ed", "es", "s", "en", "y"):
        if word.endswith(end) and len(word) - len(end) >= 4:
            word = word[:-len(end)]
            break
    return word[:-1] if word.endswith("e") and len(word) > 4 else word


def terms(question):
    """The distinctive words of the question in their own form and order."""
    found = {}
    for word in re.findall(r"\w+", question):
        if len(word) >= 3 and word.casefold() not in COMMON:
            found.setdefault(stem(word), word)
    return list(found.items())[:MAX_TERMS]


@lru_cache(maxsize=512)
def windows(text):
    return tuple(frozenset(stem(w) for w in re.findall(r"\w+", text[i:i + WINDOW])) for i in range(0, max(1, len(text)), STEP))


@lru_cache(maxsize=512)
def words(text):
    """How often each stem is used, and its most used form."""
    forms = {}
    for word in re.findall(r"[^\W\d_]{5,30}", text):
        forms.setdefault(stem(word), Counter())[word.casefold()] += 1
    return {s: (sum(c.values()), min(c, key=lambda w: (-c[w], w))) for s, c in forms.items()}


@lru_cache(maxsize=512)
def connected(text, question):
    """Stems that share a passage with at least two words of the question, and in how many passages."""
    own = [s for s, _ in terms(question)]
    near = Counter()
    for window in windows(text):
        if sum(s in window for s in own) >= min(2, len(own)):
            near.update(window)
    for s in own:
        near.pop(s, None)
    return dict(near)


def voices(state):
    """Texts that speak: extracted prose, not metadata records."""
    return {did: d["text"] for did, d in read_documents(state).items() if d["format"] in {"text", "html"}}


def themes(state):
    """Every theme a text uses often enough and connects with the question: stem -> (its texts, form, passages)."""
    question, found = state["run"]["question"], {}
    skip = {stem(w) for w in COMMON}
    texts = voices(state)
    for did, text in texts.items():
        used = words(text)
        for s, passages in connected(text, question).items():
            if s in used and s not in skip:
                row = found.setdefault(s, {"by": [], "loud": [], "form": used[s][1], "passages": 0})
                row["by"].append(did)
                row["passages"] += passages
                if used[s][0] >= MENTIONS:
                    row["loud"].append(did)
    return texts, found


def lone_voices(state):
    """Themes that exactly one text raises, the most connected first."""
    texts, found = themes(state)
    if len(texts) < VOICES:
        return texts, []
    rows = [(s, r) for s, r in found.items() if len(r["by"]) == 1 and r["loud"]]
    return texts, sorted(rows, key=lambda x: (-x[1]["passages"], x[0]))


def read_documents(state):
    return {did: d for did, d in state["documents"].items()
            if state["attempts"][d["attempt_id"]]["status"] in {"observed", "partial"}}


def absences(state):
    """(rule, topic, question, expected, rationale, basis, query) in the order in which they may be searched."""
    wanted, docs = terms(state["run"]["question"]), read_documents(state)
    out = []
    texts, lone = lone_voices(state)
    core = [w for _, w in wanted][:2]
    for s, row in lone[:THEMES]:
        source = state["sources"][state["documents"][row["by"][0]]["source_id"]]["reference"]
        out.append(("lone_voice", [s], f"Why does only one source connect '{row['form']}' with this question?",
                    f"A second source that treats '{row['form']}' together with the question, or a reason why the others leave it out",
                    f"{source[:300]} raises it; the other {len(texts) - 1} captured texts do not connect it with the question."
                    + (f" {len(lone) - THEMES} more such themes were not kept as seeds." if len(lone) > THEMES else ""),
                    [row["by"][0]], " ".join([row["form"], *core])))
    if docs:
        texts = {did: windows(d["text"]) for did, d in docs.items()}
        seen = frozenset().union(*(w for ws in texts.values() for w in ws))
        cut = sum(d["truncated"] for d in docs.values())
        read = f"{len(docs)} captured text(s)" + (f", {cut} of them cut short" if cut else "")
        present = [(s, w) for s, w in wanted if s in seen]
        for s, word in wanted:
            if s in seen:
                continue
            near = [w for _, w in present][:2]
            out.append(("question_term_absent", [s], f"Which source speaks about '{word}'" + (f" together with {' and '.join(near)}?" if near else "?"),
                        f"A text that mentions '{word}', or a reason why sources on this question leave it out",
                        f"'{word}' stands in the question but in none of {read}. Compared as words, so another wording counts as absent.",
                        list(docs), " ".join([word, *near])))
        for (s, first), (t, second) in combinations(present, 2):
            if not any(s in w and t in w for ws in texts.values() for w in ws):
                out.append(("question_relation_absent", [s, t], f"What connects '{first}' and '{second}'?",
                            f"One passage that treats '{first}' and '{second}' together, or a reason why they are kept apart",
                            f"Both words occur in {read}, but never within one passage of {WINDOW} characters.",
                            list(docs), f"{first} {second}"))
    searches = {}
    for sid, row in state["discovery_searches"].items():
        if row["status"] != "pending":
            searches.setdefault(row["provider"], []).append((sid, row))
    for provider, rows in searches.items():
        if any(row["hits"] for _, row in rows):
            continue
        statuses = sorted({row["status"] for _, row in rows})
        short = [w for _, w in wanted][:3 if len(wanted) > 3 else 2]
        if short:
            out.append(("index_silent", [provider], f"Does {provider} hold anything about {' and '.join(short)}?",
                        f"A record from {provider}, or a completed search that returns none",
                        f"{provider} gave no lead ({', '.join(statuses)}). A failed or empty search is not proof of absence.",
                        [sid for sid, _ in rows], " ".join(short)))
    return out


def on(state):
    return bool((state.get("orchestration") or {}).get("weightless_seeds"))


def is_seed(state, candidate_id):
    seed = state["seed_candidates"].get(candidate_id)
    return seed is not None and state["gaps"].get(seed["gap_id"], {}).get("type") in RULES


def find(state, topic_key):
    """The absence behind a gap as it stands now, with its place in the order, or None once it is gone."""
    from .gaps import digest
    for place, row in enumerate(absences(state)):
        if topic_key == row[0] + ":" + digest(row[1]):
            return place, row
    return None


def born(state, topic_key):
    """Index of the round that first recorded a seed on this topic."""
    for i, row in enumerate(state["orchestration_rounds"].values()):
        if any(state["gaps"][state["seed_candidates"][cid]["gap_id"]].get("topic_key") == topic_key
               for cid in row.get("candidate_ids", []) if state["seed_candidates"][cid]["gap_id"] in state["gaps"]):
            return i
    return None


def expired(state, topic_key):
    birth = born(state, topic_key)
    return birth is not None and len(state["orchestration_rounds"]) - birth > TTL_ROUNDS


def outcome(state, round_id):
    """What a seed's own search changed. Lifting an absence says that a word was met, not that the seed was right."""
    row = state["orchestration_rounds"][round_id]
    gap = state["gaps"][state["seed_candidates"][row["candidate_id"]]["gap_id"]]
    answered = [s for s in state["discovery_searches"].values()
                if s["basis"] == [row["candidate_id"]] and s["status"] in {"observed", "partial", "no_result"}]
    result = ("not_examined" if not answered else
              "still_absent" if find(state, gap["topic_key"]) else "absence_lifted")
    return {"round_id": round_id, "candidate_id": row["candidate_id"], "outcome": result, "weight": WEIGHT}


def report(state):
    """Every seed topic with its life so far; a projection of the journal."""
    rounds = list(state["orchestration_rounds"].values())
    used = {state["gaps"][state["seed_candidates"][r["candidate_id"]]["gap_id"]]["topic_key"]: r for r in rounds if r["candidate_id"]}
    out, seen = [], set()
    for seed in state["seed_candidates"].values():
        gap = state["gaps"].get(seed["gap_id"]) or {}
        topic = gap.get("topic_key")
        if gap.get("type") not in RULES or topic in seen:
            continue
        seen.add(topic)
        row = used.get(topic)
        out.append({"topic_key": topic, "type": gap["type"], "question": gap["question"], "query": seed["query"], "weight": WEIGHT,
                    "born_in_round": (born(state, topic) or 0) + 1,
                    "state": ("searched" if row else "gone_before_search" if find(state, topic) is None
                              else "expired" if expired(state, topic) else "remembered"),
                    "searched_in_round": row["id"] if row else None,
                    "outcome": (row.get("seed_outcome") or {}).get("outcome") if row else None})
    return out
