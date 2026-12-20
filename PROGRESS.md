# Progress

## Done
- v1.0.0 released and live (M1-M10; docs/deployment.md)
- Phase 2 kickoff: SPEC R41-R66, PLAN phase 2, GitHub milestones and issues #13-#22

## Handoff (Phase 2)
- Current: P1 on branch `phase2/p1-foundations` (PR, then squash-merge after CI, close #13)
- Next: P2 on `phase2/p2-defense` from main: tackles, forced fumbles, PPR points (nullable columns, migration 0003), ingest loads only columns the DB has
- Check: `npm run check`. Scratch helpers `.scratch*` are ignored by git
- Rules: docs/phase2-decisions.md (features off by default; no existing table gains columns the API loads through the ORM)

## Blockers
- None

## Known issues
- nflverse differs from published records by up to 11 career yards and half a sack (docs/data-rules.md)
- Nicknames missing from the source, such as Hollywood Brown, are not accepted
- Two real players look the same in the suggestions (Corey Harris, DB, 1999-2003); typing the name accepts either one
- Almost no player whose last season was 2016 or earlier has a real headshot, so Mode 1 leaves them out
- GitHub turns off the weekly data refresh after 60 days without a commit (docs/deployment.md)
