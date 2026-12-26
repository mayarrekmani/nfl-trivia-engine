# Iteration 6 (N5): Competitive Experience

**Sprint goal:** competition gives a reason to improve cards and learn the NFL.

| ID | Estimate |
|---|---|
| HU-601 | 5 |
| HU-602 | 3 |
| HU-603 | 2 |
| HU-604 | 3 |
| HU-605 | 5 |
| HU-606 | 3 |
| HU-607 | 3 |
| HU-608 | 5 |

**Definition of Ready:** stories and criteria in the GitHub issues; estimated.

**Definition of Done:** hidden opponent, ties, invalid squads and a refresh during a clutch question are tested; win
rates measured on the real catalogue. No database change: the battle list lives in the progress state.

## Evidence
docs/phase9-audit.md, HU-601 to HU-608. Win rates: docs/balance.md.

## Review
Demo: call a stat, lock a card, watch the reveal; open Recent battles; drag a card onto a wrong slot.

## Retrospective
- Keep: balance is measured with the real rules.
- Change: the old table was simulated with stats close to the rating, not the real cards, and hid how strong choosing is.
- Improvement: simulations read the committed catalogue, and a test fails if the matched win rate leaves 45-60%.

## Needs owner approval
Coins are uncapped (R601); say if repeat wins should stop paying after a daily limit.

## Handoff to Iteration 7 (release)
The API still sends one `stat` and accepts a lock without one, so an old page keeps working during a deploy.
