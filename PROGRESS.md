# Progress

## Done
- v1.0.0 released and live (M1-M10; docs/deployment.md)
- Phase 2 P1-P8 merged (#23-#30): defense stats, detective, dream team, grid, daily and sharing, progressive photo and sound, accounts and leaderboard
- P9 awards: blocked, no openly licensed source (docs/data-sources.md)
- P10: axe on every screen, Lighthouse (accessibility, best practices, SEO 100), screenshots, README

## Phase 2: complete
- P1-P10 merged (#23-#33), clean clone passed, v1.1.0 released
- The live site shows nothing new until the owner does the steps in docs/DEPLOY-STEPS.md
- Accepted exception (D31): the author lines of the squash commits of #23-#33 show the owner's personal email; no history rewrite
- Merge later PRs only as described in CLAUDE.md (D32)

## Blockers
- Awards categories (P9, R66): blocked, because no openly licensed awards data exists (docs/data-sources.md)

## Known issues
- nflverse differs from published records by up to 11 career yards and half a sack (docs/data-rules.md)
- Nicknames missing from the source, such as Hollywood Brown, are not accepted
- Two real players look the same in the suggestions (Corey Harris, DB, 1999-2003); typing the name accepts either one
- Almost no player whose last season was 2016 or earlier has a real headshot, so Mode 1 leaves them out
- GitHub turns off the weekly data refresh after 60 days without a commit (docs/deployment.md)
- Lighthouse performance read 59-70 here with 9 s+ blocking time that real long-task measurements (under 150 ms at 4x CPU) do not show; recheck on the live site
- Leaderboards cannot stop outside lookups or second accounts; no password reset
