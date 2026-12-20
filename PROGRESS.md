# Progress

## Done
- v1.0.0 released and live (M1-M10; docs/deployment.md)
- Phase 2 P1-P8 merged (#23-#30): defense stats, detective, dream team, grid, daily and sharing, progressive photo and sound, accounts and leaderboard
- P9 awards: blocked, no openly licensed source (docs/data-sources.md)
- P10: axe on every screen, Lighthouse (accessibility, best practices, SEO 100), screenshots, README

## Handoff (Phase 2)
- Merged (#23-#32), clean clone passed (setup, ingest into an empty database, check), v1.1.0 released
- DONE-PHASE2 not created: the history item of the Definition of Done is not met (see Blockers)
- The live site shows nothing new until the steps in docs/DEPLOY-STEPS.md are done

## Blockers
- Awards categories (R66): no licensed data
- The 10 squash commits of #23-#32 carry the owner's personal email as author. Removing it needs a history rewrite and force push, which Phase 2 forbids; the owner decides

## Known issues
- nflverse differs from published records by up to 11 career yards and half a sack (docs/data-rules.md)
- Nicknames missing from the source, such as Hollywood Brown, are not accepted
- Two real players look the same in the suggestions (Corey Harris, DB, 1999-2003); typing the name accepts either one
- Almost no player whose last season was 2016 or earlier has a real headshot, so Mode 1 leaves them out
- GitHub turns off the weekly data refresh after 60 days without a commit (docs/deployment.md)
- Lighthouse performance read 59-70 here with 9 s+ blocking time that real long-task measurements (under 150 ms at 4x CPU) do not show; recheck on the live site
- Leaderboards cannot stop outside lookups or second accounts; no password reset
- Seen once: `test_R37...[easy-random_generator]` failed, then passed 600 looped rounds; cause not confirmed
