# Sprint 4: Return loop (M5)

**Goal:** players always see their next meaningful goal.
**Scope:** HU-05, HU-06 (R840-R842).
**Definition of Ready:** acceptance criteria in SPEC.md; goal pool written in docs/game-design.md. Met.
**Definition of Done:** flow works; 360 px checked; claim tests cover early, repeated, unknown and padded requests and the day reset; full gate green. Met.

## Review
Demoed locally at 360 px: the hub's goals and records (qa-output/shots/).
- Three goals a day with progress bars; a claim pays once. No new table: the wallet's unique key does it.
- Best Ultimate Run, most season wins, battle trophies and collection completion, all read from stored rows; round summaries add the collection line.
- The Ultimate Run card states the rules, whether it is done today, the prize and who can rank, and shows your rank afterwards.
- The streak line states the fact ("Any finished round today keeps it going"): no countdown, no warning colour.

Limits: bests are on the hub only, not on the profile; a guest's battle and season goals are not carried over by sign-up.

## Retrospective
- **Keep:** reusing the ledger's unique key instead of a claims table.
- **Change:** a variable named `today` shadowed the new module; mypy caught it.
- **Process:** run mypy before the test files.
