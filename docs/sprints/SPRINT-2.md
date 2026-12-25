# Sprint 2: Core play (M3)

**Goal:** trivia is satisfying from start to finish.
**Scope:** HU-03 (R820-R822).
**Definition of Ready:** acceptance criteria in SPEC.md; the shared `Reveal` and `RewardSlot` already end every round. Met.
**Definition of Done:** flow works; desktop and 360 px checked; server numbers tested against the ledgers; full gate green. Met.

## Review
Demoed locally: Who's That Player at 360 px (round end, level up); screenshot in qa-output/shots/.
- A verdict in colour, icon and words: Correct, Not this time, Time's up, You gave up; it pops or shakes, and reduced motion stops it.
- The next button comes first, then the summary: XP and coins counting up, correct answers, score, streak, day streak, level bar, next gift, achievements and quests, the daily-limit note.
- Achievement toasts are gone: they covered the result. "How rewards work" opens from the summary.

Limits: Grid and Dream Team show the summary but keep their own boards and have no verdict line. Run totals (Endless, Ultimate Run) keep their existing end screens.

## Retrospective
- **Keep:** extending the one shared component covered every mode.
- **Change:** nothing should float over a result.
- **Process:** write the ledger test before the screen.
