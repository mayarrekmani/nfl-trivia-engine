# Sprint 3: Rewards (M4)

**Goal:** collection and rewards feel exciting and understandable.
**Scope:** HU-04 (R830-R832).
**Definition of Ready:** acceptance criteria in SPEC.md; duplicate rules read in docs/game-design.md. Met.
**Definition of Done:** flow works; desktop and 360 px checked; the pack server tests cover new and duplicate cards and a replayed purchase; full gate green. Met.

## Review
Demoed locally at 360 px: Starter reveal and pack shelf (qa-output/shots/).
- Cost, size, guarantee and both odds rows were already shown before buying; buying now asks first, and the question can be switched off and on again on the page.
- Too few coins: how coins are earned, with a link into a round.
- The reveal marks NEW or duplicate (with its training-point value), and shows collection completion and coins left.
- One `Rarity` label (pips and name) for cards, album and Hall of Fame.

## Retrospective
- **Keep:** the server says what was new; the client never guesses.
- **Change:** the card face already names its rarity, so the extra line under it was noise (removed after the screenshot).
- **Process:** when a purchase gains a step, update every spec that buys in the same commit.
