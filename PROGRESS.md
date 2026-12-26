# Progress
## Done
- v1.0.0 to v1.3.1 (Phases 1-5), v1.4.0 (Phase 6), v1.5.0 (Phase 7)
- Phase 8, v1.6.0 (M0-M8, R800-R870, docs/sprints/): hub and shared design, round summaries, pack flow, daily goals, recaps, guided first session, aggregate counters (migration 0018). Results: docs/phase8-results.md
- Phase 9, v1.7.0 (docs/phase9-results.md)

## Phase 10 (v1.8.0, PHASE10_PROMPT.md)
- P0-P4 done: R1001-R1063; headshot first (88% of cards have a photo); no text links; battles share the squad builder; one press spins both wheels.
- P5 done: Roll Call behind `rollcall`, 364 lists.
- P6 done: full local run in all five browser projects, DEPLOY-STEPS N, v1.8.0.

## Owner to do
- docs/DEPLOY-STEPS.md: any of I to M not done, then N. Read docs/rollcall-puzzles.md before turning Roll Call on
- Run docs/PLAYTEST.md with five players; after a few weeks run `python -m report`

## Needs owner approval
- Coins have no daily limit (R601), so repeat battle and season wins can be farmed slowly
- Battle win rates outside 45-60%: Rare-only hands 44%, equal-strength online and campaign about 75% (docs/balance.md)

## Known issues and blockers
- Awards categories (P9, R66): no openly licensed awards data (docs/data-sources.md)
- 64 cards have no photo; Roll Call has no Pro Bowl lists, and a throwaway browser can see today's list first (T19)
- Phase 8 did not improve: home layout shift, phone page heights, button style count, bytes; Lighthouse performance is noisy (docs/backlog.md)
- nflverse differs from published records by up to 11 career yards and half a sack; nicknames missing from it are refused
- Test notes: FEATURES=everything and SURPRISE_CHANCE=0 in tests; toasts can cover the card; WebKit e2e can fail locally under a full parallel run and passes alone
- Almost no player whose last season was 2016 or earlier has a real headshot, so Mode 1 leaves them out
- GitHub turns off the weekly data refresh after 60 days without a commit (docs/deployment.md)
- Leaderboards cannot stop outside lookups or second accounts; no password reset. Deferred QA: docs/phase5-decisions.md
- Accepted exception (D31): squash commits of #23-#33 show the owner's personal email; merge only as in CLAUDE.md (D32)
- Not built: single-game, franchise and Super Bowl milestones (A17, A18)
