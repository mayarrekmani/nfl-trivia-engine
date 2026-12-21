# Progress

## Done
- v1.0.0 and v1.1.0 released (details: git log, docs/deployment.md). Phase 2 complete (#23-#33)

## Phase 3 (arcade)
- Kickoff done: SPEC R100-R120, PLAN G1-G10, issues #37-#46, docs/game-design.md
- G1 progression engine (branch phase3/g1-progression): API, tables (migration 0007), client claim/import; gate passed
- G1 (#47), G2 (#48), G3 (#49) merged; all behind flags
- G4 Endless (#40) merged, flag `endless`. Connections steps join it in G8
- G5 avatar and profile (#41) merged, flag `avatar`; five parts wait for G6 achievements
- G6 achievements and quests (#42) merged, flag `quests`
- G7 player cards (#43) merged, flag `cards`
- G8 Connections (#44) merged, flag `connections`; also in Endless and as a daily puzzle
- G9 milestones (#45) merged, flag `challenges2`; single-game, franchise and Super Bowl ones blocked (A17, A18)
- Next: G10 (R120, issue #46) on phase3/g10-hall: Hall of Fame page, tuning and accessibility pass, Lighthouse,
  README and screenshots, clean-clone test, DEPLOY-STEPS for v1.2.0, release
- Test notes: FEATURES=everything and SURPRISE_CHANCE=0 in tests; the small test league needs varied targets
- Still owed: full game-feel playthrough of G2 screens at 360px and desktop (screenshots of hub and reward checked)

## Blockers
- Awards categories (P9, R66): no openly licensed awards data (docs/data-sources.md)

## Known issues
- One intermittent failure seen once: test_eligibility_oracle reveal (random_generator-hard), passed on 3 reruns
- nflverse differs from published records by up to 11 career yards and half a sack (docs/data-rules.md)
- Nicknames missing from the source, such as Hollywood Brown, are not accepted
- Two real players look the same in the suggestions (Corey Harris, DB, 1999-2003); typing the name accepts either one
- Almost no player whose last season was 2016 or earlier has a real headshot, so Mode 1 leaves them out
- GitHub turns off the weekly data refresh after 60 days without a commit (docs/deployment.md)
- Lighthouse (2026-12-21, local build): accessibility and best practices 100; performance 40-64 with 9 s+ blocking time that real long-task measurements (under 150 ms at 4x CPU) do not show; recheck on the live site
- Leaderboards cannot stop outside lookups or second accounts; no password reset
- Accepted exception (D31): squash commits of #23-#33 show the owner's personal email; merge only as in CLAUDE.md (D32)
