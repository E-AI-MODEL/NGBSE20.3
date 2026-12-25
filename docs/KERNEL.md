# Kernel boundary

Purpose: keep the living system smaller than the idea. Until the
longitudinal effect in `docs/EXPERIMENT-LONGITUDINAL.md` is demonstrated,
development serves the kernel and the experiment — not new product surface.

## Kernel (develop)

- `ngbse/ledger.py` — evidence ledger and provenance.
- `ngbse/gaps.py` — deterministic gap derivation.
- `ngbse/seeds.py` — seed candidates and planning under budget.
- `ngbse/ballm.py` — review-only proposal intake; model output is never
  evidence or authority.
- `ngbse/core.py`, `ngbse/engine.py` — model-free core loop.
- Tests for the above.

## Support (maintain, do not expand without experiment need)

- Collectors, providers, discovery, documents, structured sources,
  research loop and orchestrator, insofar as the experiment uses them.

## Parked (no new work until the effect is shown)

- Studio / hosted / product surface (`ngbse/studio.py`, `ngbse/hosted.py`
  and related assets and docs).
- New variants, new repositories, packaging and presentation layers.
- Any composite score that is not a count of provenance-backed events.

Parked does not mean deleted. It means: no maintenance energy, no new
features, and no claims resting on it. Deletion, if ever, is a separate
reviewed decision after the experiment.

## Rules for new work

1. State which canon invariant it serves (`docs/CANON.md`).
2. State which countable event it changes.
3. If it adds surface without changing a countable event, it waits.

Optional trace projection and carry support (`ngbse/trace.py`, `ngbse/carry.py`)
serves the kernel by recording scoped comparisons and transferring only
replay-bound questions at weight zero. These paths reuse ledger/gaps/seeds;
see [the experimental research contract](research-integration/CONTRACT.md).
They do not grant external execution, generate new evidence or establish the
longitudinal effect. Maintain only while the measured research question
warrants it.
