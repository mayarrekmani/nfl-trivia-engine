# Progress
## Done
- v1.0.0 to v1.7.0 (Phases 1-9); results in docs/phase8-results.md and docs/phase9-results.md

## Phase 10 (v1.8.0, PHASE10_PROMPT.md)
- Done (R1001-R1063): headshot first, buttons, shared squad builder, double spin, Roll Call behind `rollcall`

## Phase 11 (v1.9.0, PHASE11_PROMPT.md)
- Q0-Q9 done (name, loading screen, keep-alive, Roll Call, headshots, phones, speed, share, backup; no migration). Next: Q10 release

## Owner to do
- docs/DEPLOY-STEPS.md: any of I to M not done, then N. Read docs/rollcall-puzzles.md before turning Roll Call on
- Run docs/PLAYTEST.md with five players; after a few weeks run `python -m report`

## Needs owner approval
- Coins have no daily limit (R601), so repeat battle and season wins can be farmed slowly
- Battle win rates outside 45-60%: Rare-only hands 44%, equal-strength online and campaign about 75% (docs/balance.md)

## Known issues and blockers
- Awards categories (P9, R66): no openly licensed awards data (docs/data-sources.md)
- 113 of 538 cards have no headshot (docs/image-sources.md); Roll Call has no Pro Bowl lists, and a throwaway browser can see today's list first (T19)
- Phase 8 did not improve: home layout shift, phone page heights, button style count, bytes; Lighthouse performance is noisy (docs/backlog.md)
- nflverse differs from published records by up to 11 career yards and half a sack; nicknames missing from it are refused
- Seen once under a full local run, pass alone: battles R691 (mobile) and endless R302 (phone-webkit)
- Test notes: FEATURES=everything and SURPRISE_CHANCE=0 in tests; toasts can cover the card; WebKit e2e can fail locally under a full parallel run and passes alone
- Almost no player whose last season was 2016 or earlier has a real headshot, so Mode 1 leaves them out
- GitHub turns off the weekly data refresh after 60 days without a commit (docs/deployment.md)
- Leaderboards cannot stop outside lookups or second accounts; no password reset. Deferred QA: docs/phase5-decisions.md
- Accepted exception (D31): squash commits of #23-#33 show the owner's personal email; merge only as in CLAUDE.md (D32)
- Not built: single-game, franchise and Super Bowl milestones (A17, A18)
