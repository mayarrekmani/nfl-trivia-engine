# Progress

## Done
- v1.0.0 and v1.1.0 released (details: git log, docs/deployment.md). Phase 2 complete (#23-#33)

## Phases 3 and 4
- Both complete, released as v1.2.0 and v1.3.0 (PLAN.md, git log). Owner: docs/DEPLOY-STEPS.md
## Blockers
- Awards categories (P9, R66): no openly licensed awards data (docs/data-sources.md)

## Known issues
- nflverse differs from published records by up to 11 career yards and half a sack (docs/data-rules.md)
- Nicknames missing from the source, such as Hollywood Brown, are not accepted
- Test notes: FEATURES=everything and SURPRISE_CHANCE=0 in tests; minor: toasts can cover the card
- Almost no player whose last season was 2016 or earlier has a real headshot, so Mode 1 leaves them out
- GitHub turns off the weekly data refresh after 60 days without a commit (docs/deployment.md)
- Lighthouse (2026-12-21, local build): accessibility and best practices 100; performance 40-64 with 9 s+ blocking time that real long-task measurements (under 150 ms at 4x CPU) do not show; recheck on the live site
- Leaderboards cannot stop outside lookups or second accounts; no password reset
- Accepted exception (D31): squash commits of #23-#33 show the owner's personal email; merge only as in CLAUDE.md (D32)
- Not built: single-game, franchise and Super Bowl milestones (A17, A18)

## Phase 5 (v1.3.1, fixes from the live QA)
- Kickoff done: SPEC R301-R330, PLAN J1-J7, issues #82-#92, docs/phase5-decisions.md
- J1 (#93) merged: R301-R303. J2 (#94) merged. J2b (#95) merged: R323-R325.
- J3 (cards, ratings v2, squad, Hall): R307-R312. Data reload after deploy (DEPLOY-STEPS I in J7).
- J4 (team rule, difficulty, surprises, search, history): R313-R319.
- J5 (phone layout, Daily above the fold): R320.
- J5b (prize wheel, 6 packs): R326, R327.
- J5c (NFL Roulette and progressive photo removed): R328, R329. 
- J6 (card design, franchise name of the season, credit lines): R321. 
- J6b (sticker-album Collection): R330. Next: J7 (release v1.3.1).
