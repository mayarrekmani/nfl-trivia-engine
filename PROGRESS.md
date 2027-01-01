# Progress
## Done
- v1.0.0 to v1.7.0 (Phases 1-9); results in docs/phase8-results.md and docs/phase9-results.md

## Phase 10 (v1.8.0, PHASE10_PROMPT.md)
- Done (R1001-R1063): headshot first, buttons, shared squad builder, double spin, Roll Call behind `rollcall`

## Phase 11 (v1.9.0, PHASE11_PROMPT.md)
- Done (R1101-R1193): name 4th & Knowledge, loading screen, keep-alive, Roll Call 5 minutes, headshots only, phones,
  speed budgets, link preview and privacy page, backup without Docker. No migration

## Owner to do
- docs/DEPLOY-STEPS.md: any of I to N not done, then O. Read docs/rollcall-puzzles.md before turning Roll Call on
- docs/LAUNCH-CHECKLIST.md before posting the link; docs/phone-check.md on real phones (the build did not test any)
- Run docs/PLAYTEST.md with five players; after a few weeks run `python -m report`

## Needs owner approval
- Coins have no daily limit (R601), so repeat battle and season wins can be farmed slowly
- Battle win rates outside 45-60%: Rare-only hands 44%, equal-strength online and campaign about 75% (docs/balance.md)

## Known issues and blockers
- Awards categories (P9, R66): no openly licensed awards data (docs/data-sources.md)
- 113 of 538 cards have no headshot (docs/image-sources.md); Roll Call has no Pro Bowl lists, and a throwaway browser can see today's list first (T19)
- Phone page heights and button style count were never improved (docs/backlog.md); v1.9.0 speed numbers are local (docs/performance.md)
- The backup has no restore tool; Playwright WebKit cannot keep a sign-in over local http, so that path needs a real iPhone
- nflverse differs from published records by up to 11 career yards and half a sack; nicknames missing from it are refused
- Seen failing once under a full local run, passing alone: battles R691, endless R302, howto R612, difficulty R801
- Test notes: FEATURES=everything and SURPRISE_CHANCE=0 in tests; toasts can cover the card; WebKit e2e can fail locally under a full parallel run and passes alone
- Almost no player whose last season was 2016 or earlier has a real headshot, so Mode 1 leaves them out
- GitHub turns off the weekly data refresh after 60 days without a commit (docs/deployment.md)
- Leaderboards cannot stop outside lookups or second accounts; no password reset. Deferred QA: docs/phase5-decisions.md
- Accepted exception (D31): squash commits of #23-#33 show the owner's personal email; merge only as in CLAUDE.md (D32)
- Not built: single-game, franchise and Super Bowl milestones (A17, A18)
