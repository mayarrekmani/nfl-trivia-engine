# Iteration 1 (N0): Discovery and current-state audit

**Sprint goal:** know exactly what exists, what is broken and what to do first. Docs and tests only.

| ID | Estimate |
|---|---|
| HU-101 | 3 |
| HU-102 | 3 |
| HU-103 | 3 |
| HU-104 | 5 |
| HU-105 | 5 |
| HU-106 | 3 |
| HU-107 | 2 |

**Definition of Ready:** each has a story and acceptance criteria in its GitHub issue; no dependencies; estimated.

**Definition of Done:** deliverables in `docs/audit/`; forgery tests pass; screenshots at desktop and 360 px taken (kept locally); no P0 defect open; no database change. A separate reviewer pass is skipped for this docs-and-tests iteration.

## Review
Demo: open `docs/audit/current-state.md`, then `bugs.md`; run `pytest tests/api/test_forgery.py`.
Result: the game is largely complete. Gaps are Play going to a random mode, reload and offline handling, tie-break and reset time, pack recovery, question reports, reward claiming and a single progression view.

## Retrospective
- Keep: a scripted sweep of every route gives comparable numbers.
- Change: live layout shift varies from 0.04 to 0.31, so only medians of several runs are reported.
- Improvement: give each script check the same steps as its e2e test (the battle check missed choosing a card).

## Needs owner approval
Nothing.

## Handoff to Iteration 2
Start with HU-203 (Play into Endless). Endless has no resume: `frontend/app/endless/page.tsx` keeps the run in memory only.
