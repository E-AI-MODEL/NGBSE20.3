# Longitudinal experiment — does a weightless seed earn its keep?

Status: protocol draft, to be frozen before any confirmatory run.

## Question

Do retained, weightless gap candidates produce more later-relevant
investigable questions, searches or decision changes than ordinary notes,
at equal budget?

This is deliberately not a test of answer quality in the same turn.

## Design

- **Cases:** multi-turn research tasks in which information arriving in a
  later turn can make an earlier absence relevant. Cases and relevance
  criteria are fixed before runs begin.
- **Arms:**
  1. Seed arm: BALLM proposals enter through `ngbse/ballm.py` intake
     (registered basis, expected observation, counter-observation),
     retained at weight zero, surfaced only under gate rules.
  2. Control arm: ordinary notes, matched on token/character budget,
     retention count and surfacing opportunities.
- **Separation:** proposer, gatekeeper and evaluator are distinct.
  The proposing model never judges outcomes.
- **Blinding:** outcome adjudicators do not know which arm produced a
  surfaced item.
- **Pre-registration:** hypotheses, case list, budgets, surfacing rules,
  expiry rules and analysis are frozen and hashed before confirmatory runs.
  Exploratory runs are labelled exploratory and never upgraded afterwards.

## Countable events (no composite scores)

Per candidate/note: proposed, accepted into retention, rejected with reason,
recurred, surfaced, opened/used, expired, contradicted, and
**consequential**: a documented change to a later search, question or
decision attributable to the surfaced item.

Costs are counted too: false leads followed, reviewer minutes, and
surfacing interruptions.

## Decision rule

The seed mechanism earns continued development only if the seed arm shows a
pre-registered, practically meaningful advantage in consequential events
per unit cost over the notes control. Otherwise the honest result is a
null, it is recorded as such, and the mechanism is frozen with the archive.

## Opportunity accounting

Report denominators, not only successes: candidates proposed, retained,
eligible to surface, actually surfaced, and cases where surfacing was
impossible. A zero in any denominator invalidates effect claims for that
stage rather than being averaged away.
