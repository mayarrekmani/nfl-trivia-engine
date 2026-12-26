# Progress

## Done
- v1.0.0 to v1.3.1 (Phases 1-5), v1.4.0 (Phase 6), v1.5.0 (Phase 7)
- Phase 8, v1.6.0 (M0-M8, R800-R870, docs/sprints/): hub and shared design, round summaries, pack flow, daily goals, recaps, guided first session, aggregate counters (migration 0018). Results: docs/phase8-results.md

## Phase 9 (v1.7.0, PHASE9_PROMPT.md)
- N0 done: docs/audit/, docs/phase9-audit.md. N1 done (Play into Endless, 44 px, Firefox/WebKit). N2 done (core gameplay, migration 0019). N3 done (rewards and collection). N4 done (progression). N5 done (competitive). N6 done: v1.7.0 (docs/phase9-results.md)

## Phase 10 (v1.8.0, PHASE10_PROMPT.md)
- P0 done: R1001-R1063, PLAN.md, issues #207-#212
- P1 done: headshot first, verified portraits, 79% to 88% of cards with a photo.
- P2 done: no text links (lint rule, links.spec.ts, docs/audit/link-audit.md).
- P3 done: battles share the squad builder; the hand follows the squad.
- P4 done: one press spins both Double spin wheels.
- P5 done: Roll Call behind `rollcall`, 374 lists (review docs/rollcall-puzzles.md). Next: P6

## Owner to do
- docs/DEPLOY-STEPS.md: sections I, J and K if not done, then L (0018) and M (0019, with the acceptance checklist)
- Run docs/PLAYTEST.md with five players; after a few weeks run `python -m report`

## Needs owner approval
- Coins have no daily limit (R601), so repeat battle and season wins can be farmed slowly
- Battle win rates outside 45-60%: Rare-only hands 44%, equal-strength online and campaign about 75% (docs/balance.md)

## Blockers
- Awards categories (P9, R66): no openly licensed awards data (docs/data-sources.md)

## Known issues
- Phase 8 did not improve: home layout shift, phone page heights, button style count, bytes; Lighthouse performance is noisy (docs/backlog.md)
- nflverse differs from published records by up to 11 career yards and half a sack; nicknames missing from it are refused
- Deferred QA items are in docs/phase5-decisions.md
- Test notes: FEATURES=everything and SURPRISE_CHANCE=0 in tests; toasts can cover the card; WebKit e2e can fail locally under a full parallel run and passes alone
- Almost no player whose last season was 2016 or earlier has a real headshot, so Mode 1 leaves them out
- GitHub turns off the weekly data refresh after 60 days without a commit (docs/deployment.md)
- Leaderboards cannot stop outside lookups or second accounts; no password reset
- Accepted exception (D31): squash commits of #23-#33 show the owner's personal email; merge only as in CLAUDE.md (D32)
- Not built: single-game, franchise and Super Bowl milestones (A17, A18)
