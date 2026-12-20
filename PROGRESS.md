# Progress

## Done
- M1: scaffold, task runner, CI, docker-compose, models
- M2 and M3: ingestion, career aggregates, reference-record checks, refresh safety, verified headshots
- M4 and M5: challenge engine, answer validation, scoring and API
- M6, M7 and M8: Who's That Player, Statistical Roulette and NFL Roulette screens, history page, e2e tests for all modes
- M9: scoring, history and leaderboard checked; accessibility rules run in every state, in both themes
- M10: README with screenshots, deployment guide, SPEC.md ticked, clean-clone test passed, v1.0.0 released
- After v1.0.0: rate limiting per visitor; live on Vercel, Render and Supabase (docs/deployment.md)

## Next
- Nothing planned for v1.0

## Blockers
- None

## Known issues
- nflverse differs from published records by up to 11 career yards and half a sack (docs/data-rules.md)
- Nicknames missing from the source, such as Hollywood Brown, are not accepted
- Two real players look the same in the suggestions (Corey Harris, DB, 1999-2003); typing the name accepts either one
- Almost no player whose last season was 2016 or earlier has a real headshot, so Mode 1 leaves them out
- GitHub turns off the weekly data refresh after 60 days without a commit (docs/deployment.md)
