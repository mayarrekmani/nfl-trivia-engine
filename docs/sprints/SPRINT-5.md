# Sprint 5: Competitive clarity (M6)

**Goal:** players see why they won or lost and where they stand.
**Scope:** HU-07 (R850-R852).
**Definition of Ready:** acceptance criteria in SPEC.md; all data already stored. Met.
**Definition of Done:** flow works; 360 px checked; recap and history tests read the stored rows; full gate green. Met.

## Review
Demoed locally at 360 px (qa-output/shots/m6-*.png): selected pick, match recap, season recap, squad hint.
- Card stats have labels and bars; the chosen card is ticked.
- Each battle round says which stat decided it; the match lists every round and the best margin.
- A finished season shows record, pay, standout cards and a next goal.
- Leaderboards show your rank with the players around you; the last 20 online battles are listed.
- Balance: simulated in docs/balance.md, no tuning changed.

Limits: seasons already had a history list, so only battles were added; practice battles are not listed.

## Retrospective
- **Keep:** reading recaps from stored rows, so there is no new table and nothing to pay twice.
- **Change:** the first recap listed losing cards as standouts; only the screenshot showed it.
- **Process:** look at every screenshot before the gate.
