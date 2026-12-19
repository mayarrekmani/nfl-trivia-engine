# Progress

## Done
- M1: scaffold, task runner, CI, docker-compose, models
- M2 and M3: ingestion, career aggregates, reference-record checks, refresh safety, verified headshots
- M4 and M5: challenge engine, answer validation, scoring and API; review findings fixed

## Next
- M6: Who's That Player screen is built; e2e tests against a seeded database in progress
- M7 and M8: Statistical Roulette and NFL Roulette screens in progress
- M9 polish, then M10: README, deployment docs, clean-clone test, release
- Switch the local database to the fixed compose project name when no agent is using it

## Blockers
- None

## Known issues
- nflverse differs from published records by up to 11 career yards and half a sack (docs/data-rules.md)
- Nicknames missing from the source, such as Hollywood Brown, are not accepted
- Almost no player whose last season was 2016 or earlier has a real headshot, so Mode 1 leaves them out
