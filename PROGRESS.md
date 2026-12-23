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
- `/cards` (cards earned before packs) reads "Cards: 0" for newer players; deferred QA items are in docs/phase5-decisions.md
- Test notes: FEATURES=everything and SURPRISE_CHANCE=0 in tests; minor: toasts can cover the card
- Almost no player whose last season was 2016 or earlier has a real headshot, so Mode 1 leaves them out
- GitHub turns off the weekly data refresh after 60 days without a commit (docs/deployment.md)
- Lighthouse (2026-12-21, local build): accessibility and best practices 100; performance 40-64 with 9 s+ blocking time that real long-task measurements (under 150 ms at 4x CPU) do not show; recheck on the live site
- Leaderboards cannot stop outside lookups or second accounts; no password reset
- Accepted exception (D31): squash commits of #23-#33 show the owner's personal email; merge only as in CLAUDE.md (D32)
- Not built: single-game, franchise and Super Bowl milestones (A17, A18)

## Phase 5 (v1.3.1, fixes from the live QA)
- Kickoff done: SPEC R301-R330, PLAN J1-J7, issues #82-#92, docs/phase5-decisions.md
- J1-J6b merged (#93-#102): R301-R330 except R322. Card ratings need a data reload (DEPLOY-STEPS I).
- J7: docs/DEPLOY-STEPS.md section I, local QA crawl, v1.3.1 released. Phase 5 complete. Owner to do: section I (data reload, smoke test).

## Phase 6 (season mode and card battles)
- Kickoff done: SPEC R500-R531, PLAN K1-K6, issues #104-#109, docs/phase6-decisions.md
- K1 done: engine/match.py, nfl/matchup.py (opponents, game, duel), POST /squad/auto. Next: K2 season server.
- K2 done: season API (flag `season`), migration 0013, rewards with daily caps, trivia boosts. Next: K3 season interface.
- K3 done: /season screen, hub line, squad breakdown and auto-fill, Hall of Fame trophies, Champion avatar item. Next: K4 battles server.
- K4 done: battles API (flag `battles`), migration 0014. Next: K5 battle screen.
- K5 done: /battles screen, ladder, hub line; 12-stage playthrough. Next: K6.
