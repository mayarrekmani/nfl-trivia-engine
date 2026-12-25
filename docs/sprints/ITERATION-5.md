# Iteration 5 (N4): Progression and Retention

**Sprint goal:** players always have something to work toward and a reason to return.

| ID | Estimate | Backlog bugs |
|---|---|---|
| HU-501 | 2 | |
| HU-502 | 5 | |
| HU-503 | 5 | B7 |
| HU-504 | 2 | |
| HU-505 | 3 | |
| HU-506 | 2 | |
| HU-507 | 3 | |

**Definition of Ready:** stories and criteria in the GitHub issues; estimated.

**Definition of Done:** reset, tie-break and prize tested with a simulated clock. No database change, so no backup or rollback note: waiting rewards live in the progress state.

## Evidence
| ID | Evidence |
|---|---|
| HU-501 | docs/game-design.md "Levels", `test_R941_...` |
| HU-502 | `test_R942_...`, `gifts.spec.ts` R942 |
| HU-503 | `test_R943_...` (ties, double settlement, clock change day), `test_settlement.py`, the rule is printed on the leaderboard |
| HU-504 | Already built: `test_objectives.py`; same reset |
| HU-505 | Longest day streak and days played on the hub, with the rule in words |
| HU-506 | `test_R946_...`, `test_leaderboard.py` |
| HU-507 | The hub's "Your game" panel |
| Anti-farming | Existing server checks and limits; `python -m review_scores` |

## Review
Demo: answer one question, close the level dialog, claim it from the hub; open the leaderboard and read the tie-break.

## Retrospective
- Keep: one `daily.py` for dates made the reset a small change.
- Change: ties shared a rank, so four tied players meant four prizes.
- Improvement: a prize rule is tested with a dead heat.

## Needs owner approval
Nothing.

## Handoff to Iteration 6
Season and battle rewards go through `rewards.pay`; its level gifts now wait to be claimed too.
