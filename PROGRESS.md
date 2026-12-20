# Progress

## Done
- v1.0.0 released and live (M1-M10; docs/deployment.md)
- Phase 2 kickoff: SPEC R41-R66, PLAN phase 2, GitHub milestones and issues #13-#22

## Handoff (Phase 2)
- P1-P4 merged (#23-#26). P5 on branch `phase2/p5-grid` (PR, squash-merge after CI, close #17)
- Next: P6 daily + share on `phase2/p6-daily` from main: `app/nfl/daily.py` (stored sets per New York date; table `daily_puzzles`, migration 0005; reuse `engine/daily.py`, `grid.build(rng)`), `share_links` table exists, `frontend/app/daily/`, `frontend/app/s/[id]/` with opengraph-image
- Later (P8): the leaderboard must count only server-validated results that cannot be replayed (Dream Team adds no score for this reason)
- Check: `npm run check`. Scratch helpers `.scratch*` are ignored by git
- Rules: docs/phase2-decisions.md (features off by default; new player data in new tables, never new `players` columns)

## Blockers
- None

## Known issues
- nflverse differs from published records by up to 11 career yards and half a sack (docs/data-rules.md)
- Nicknames missing from the source, such as Hollywood Brown, are not accepted
- Two real players look the same in the suggestions (Corey Harris, DB, 1999-2003); typing the name accepts either one
- Almost no player whose last season was 2016 or earlier has a real headshot, so Mode 1 leaves them out
- GitHub turns off the weekly data refresh after 60 days without a commit (docs/deployment.md)
- Seen once on a loaded machine: `test_R37...[easy-random_generator]` failed and then passed 600 looped rounds and 4 full runs; cause not confirmed (likely the 1.5 s search deadline)
