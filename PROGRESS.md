# Progress

## Done
- v1.0.0, v1.1.0 (Phase 2, #23-#33), v1.2.0, v1.3.0 (Phases 3 and 4) and v1.3.1 (Phase 5, R301-R330 except R322) released
- Phase 6, v1.4.0 (K1-K6, R500-R531, #104-#109): season mode and card battles behind the flags `season` and `battles`, migrations 0013 and 0014, server-decided results, capped rewards, full-season and 12-stage playthroughs

## Phase 7 (v1.5.0; PHASE7_PROMPT.md)
- L1 done (#116): round ownership (migration 0015), no coin cap, level gifts, streak packs, leaderboard filter fix, QA6 fixes
- L2 done (#117): renamed Huddle Up, home buttons in three groups, first-visit walkthrough
- L3 done (#118): next round prepared ahead, card swap, Milestones merged into Roulette
- L4 done (#119): five card stats (model s1, rating v3, 538 cards), Flip control; no migration, needs a data reload
- L5 done (#120): pictures in Dream Team, clickable field, double spin
- L6, L7 done (#121, #122): larger Grid with crests; pack shelf, full-screen opening, faces in Collection, History tab; Ultimate page gone
- L8 done (#123): squad builder with drag and drop, sim game or season, clutch questions, five-stat matchups
- L9 done (#124): five-card battles with a called stat, online opponents and trophy ladder (flag `pvp`, migration 0016)
- L10 done (#125): the Daily is an Ultimate Run (hard, 3 lives), Ultimate pack prize for the top 3 (migration 0017); Endless is practice
- L11 done (#126): playthroughs, README, deploy section K, release v1.5.0. No milestone is blocked

## Owner to do
- docs/DEPLOY-STEPS.md: sections I and J if not done, then K (migrations to 0017, `python -m ingest`, lock-down, `pvp`)

## Blockers
- Awards categories (P9, R66): no openly licensed awards data (docs/data-sources.md)

## Known issues
- nflverse differs from published records by up to 11 career yards and half a sack (docs/data-rules.md); nicknames missing from it, such as Hollywood Brown, are refused
- `/cards` (cards earned before packs) reads "Cards: 0" for newer players; deferred QA items are in docs/phase5-decisions.md
- Local Lighthouse: accessibility and best practices 100; performance 48-90, pulled down by a 10 s unattributable task in headless Chrome, recheck live
- `wheel.spec.ts` R327 (reduced motion) failed once in CI and passed on rerun
- Test notes: FEATURES=everything and SURPRISE_CHANCE=0 in tests; minor: toasts can cover the card
- Almost no player whose last season was 2016 or earlier has a real headshot, so Mode 1 leaves them out
- GitHub turns off the weekly data refresh after 60 days without a commit (docs/deployment.md)
- Leaderboards cannot stop outside lookups or second accounts (the daily run can be learned as a guest first, L10f); no password reset
- Accepted exception (D31): squash commits of #23-#33 show the owner's personal email; merge only as in CLAUDE.md (D32)
- Not built: single-game, franchise and Super Bowl milestones (A17, A18)
