# Progress

## Done
- v1.0.0 released and live (M1-M10; docs/deployment.md)
- Phase 2 kickoff: SPEC R41-R66, PLAN phase 2, GitHub milestones and issues #13-#22

## Handoff (Phase 2)
- P1 (#23), P2 (#24), P3 (#25) merged. P4 on branch `phase2/p4-dreamteam` (PR, squash-merge after CI, close #16)
- Next: P5 Grid on `phase2/p5-grid` from main: `app/nfl/grid.py`, `app/api/grid.py`, `frontend/app/grid/`, feature `grid`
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
