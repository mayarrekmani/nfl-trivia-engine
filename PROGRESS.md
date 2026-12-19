# Progress

## Done
- M1: scaffold, task runner, CI, docker-compose, models
- M2 and M3: ingestion, career aggregates, reference-record checks, refresh safety

## Next
- M4 and M5: engine and API written, last test failures being fixed, then gate and review
- M6: shared UI and Who's That Player in progress; M7 and M8 screens follow in parallel
- Switch the local database to the fixed compose project name when no agent is using it

## Blockers
- None

## Known issues
- nflverse differs from published records by up to 11 career yards and half a sack (docs/data-rules.md)
- Nicknames missing from the source, such as Hollywood Brown, are not accepted
