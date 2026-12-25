# Iteration 3 (N2): Core Gameplay

**Sprint goal:** every mode explains itself, keeps a round through a reload or an error, and ends with numbers the server can back.

| ID | Estimate | Backlog bugs |
|---|---|---|
| HU-301 | 3 | |
| HU-302 | 5 | |
| HU-303 | 3 | |
| HU-304 | 5 | |
| HU-305 | 3 | B1, B2 |
| HU-306 | 3 | |
| HU-307 | 5 | B3, B8 |
| HU-308 | 5 | |

**Definition of Ready:** stories and criteria in the GitHub issues; estimated; one additive migration (0019).

**Definition of Done:** every mode has tests for scoring and one full round. Backup and rollback for 0019: DEPLOY-STEPS section M.

## Evidence
| ID | Evidence |
|---|---|
| HU-301 | Every start screen says what the mode is and what the level means: `edges.spec.ts` R921; the level is remembered (`test_difficulty.py`) |
| HU-302 | One pattern on every mode: title, setup card (what, level, Start), question beside answers. Keyboard: `edges.spec.ts` R922 and `who.spec.ts` R38; touch: the mobile project |
| HU-303 | Verdicts in words (`summary.spec.ts` R820), mute (`sound.spec.ts`), reduced motion (`transitions.spec.ts`) |
| HU-304 | `test_leak.py`, `test_forgery.py`, `test_replay.py` (second answer refused in every mode) |
| HU-305 | `edges.spec.ts` R925 (Grid and draft survive a reload), R910 (Endless); classic Dream Team returns to setup (N2-3) |
| HU-306 | Endless run summary: accuracy, XP and coins from the ledgers, missed answers: `test_R926_...` |
| HU-307 | `edges.spec.ts` R927 (Retry after a dropped request, including the Daily, B8), `who.spec.ts` R6, R12; B6 moves to HU-403, B7 to HU-504 |
| HU-308 | `test_reports.py`, `edges.spec.ts` R928, docs/data-sources.md "Question families" |

## Review
Demo: start a Grid, fill a square, reload; play an Endless run to the end and open "Review missed answers"; report a question, then run `python -m reports`.

## Retrospective
- Keep: one shared hook for retry fixed five screens at once.
- Change: the run summary first read totals before the last payment had landed; read ledger numbers after the reward event.
- Reviewer pass found retries that resent a re-spin or an answer, a stale summary fetch, a lost timer expiry and a 500 on a closed grid; all fixed.
- Improvement: a new mode gets a replay test in `test_replay.py`.

## Needs owner approval
Run migration 0019 on the live database (DEPLOY-STEPS section M).

## Handoff to Iteration 4
The run summary reads `XpAward`, `WalletEntry` and the card bonus kept on the question. HU-401's reconciliation test should cover the same tables.
