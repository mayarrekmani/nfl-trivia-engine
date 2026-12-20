# Progress

## Done
- M1: scaffold, task runner, CI, docker-compose, models
- M2 and M3: ingestion, career aggregates, reference-record checks, refresh safety, verified headshots
- M4 and M5: challenge engine, answer validation, scoring and API; review findings fixed
- M6, M7 and M8: Who's That Player, Statistical Roulette and NFL Roulette screens, history page, e2e tests for all modes

## Next
- M9: final look at every screen, contrast and keyboard check
- M10: README screenshots, tick SPEC.md, clean-clone test, release v1.0.0
- Switch the local database to the fixed compose project name

## Blockers
- None

## Known issues
- nflverse differs from published records by up to 11 career yards and half a sack (docs/data-rules.md)
- Nicknames missing from the source, such as Hollywood Brown, are not accepted
- Almost no player whose last season was 2016 or earlier has a real headshot, so Mode 1 leaves them out
