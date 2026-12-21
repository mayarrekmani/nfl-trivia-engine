# Progress

## Done
- v1.0.0 and v1.1.0 released (details: git log, docs/deployment.md). Phase 2 complete (#23-#33)

## Phase 3 (arcade)
- Kickoff done: SPEC R100-R120, PLAN G1-G10, issues #37-#46, docs/game-design.md
- G1 progression engine (branch phase3/g1-progression): API, tables (migration 0007), client claim/import; gate passed
- G1 (#47), G2 (#48), G3 (#49) merged; all behind flags
- Next: G4 Endless mode (R113, issue #40) on phase3/g4-endless. Not started: write tests/api/test_endless.py first, then
  backend/app/nfl/endless.py, frontend/app/endless/. Reuse app/engine/rounds.py, progress.py, the Reveal/RewardSlot UI
- Test notes: FEATURES=everything and SURPRISE_CHANCE=0 in tests; the small test league needs varied targets
- Still owed: full game-feel playthrough of G2 screens at 360px and desktop (screenshots of hub and reward checked)

## Blockers
- Awards categories (P9, R66): no openly licensed awards data (docs/data-sources.md)

## Known issues
- nflverse differs from published records by up to 11 career yards and half a sack (docs/data-rules.md)
- Nicknames missing from the source, such as Hollywood Brown, are not accepted
- Two real players look the same in the suggestions (Corey Harris, DB, 1999-2003); typing the name accepts either one
- Almost no player whose last season was 2016 or earlier has a real headshot, so Mode 1 leaves them out
- GitHub turns off the weekly data refresh after 60 days without a commit (docs/deployment.md)
- Lighthouse performance read 59-70 here with 9 s+ blocking time that real long-task measurements (under 150 ms at 4x CPU) do not show; recheck on the live site
- Leaderboards cannot stop outside lookups or second accounts; no password reset
- Accepted exception (D31): squash commits of #23-#33 show the owner's personal email; merge only as in CLAUDE.md (D32)
