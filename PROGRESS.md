# Progress

## Done
- v1.0.0 and v1.1.0 released (details: git log, docs/deployment.md). Phase 2 complete (#23-#33)

## Phase 3 (arcade)
- Kickoff done: SPEC R100-R120, PLAN G1-G10, issues #37-#46, docs/game-design.md
- G1-G9 (#47-#55) merged: progression, hub, spin draft, `endless`, `avatar`, `quests`, `cards`, `connections`, `challenges2`
- G10 (#56) merged: Hall of Fame, game-feel fixes, v1.2.0 docs; clean clone passed `npm run setup` and `npm run check`
- Phase 3 complete, released as v1.2.0. Owner to do: docs/DEPLOY-STEPS.md (flags are off on the live site until then)
- Test notes: FEATURES=everything and SURPRISE_CHANCE=0 in tests; the small test league needs varied targets

## Blockers
- Awards categories (P9, R66): no openly licensed awards data (docs/data-sources.md)

## Known issues
- nflverse differs from published records by up to 11 career yards and half a sack (docs/data-rules.md)
- Nicknames missing from the source, such as Hollywood Brown, are not accepted
- Two real players look the same in the suggestions (Corey Harris, DB, 1999-2003); typing the name accepts either one
- Almost no player whose last season was 2016 or earlier has a real headshot, so Mode 1 leaves them out
- GitHub turns off the weekly data refresh after 60 days without a commit (docs/deployment.md)
- Lighthouse (2026-12-21, local build): accessibility and best practices 100; performance 40-64 with 9 s+ blocking time that real long-task measurements (under 150 ms at 4x CPU) do not show; recheck on the live site
- Leaderboards cannot stop outside lookups or second accounts; no password reset
- Accepted exception (D31): squash commits of #23-#33 show the owner's personal email; merge only as in CLAUDE.md (D32)
- Not built: single-game, franchise and Super Bowl milestones (A17, A18)
- Minor, from the game-feel review: toasts can cover the card

## Phase 4 (v1.3.0)
- Kickoff done: SPEC R200-R253, PLAN H1-H9, issues #59-#67, docs/game-design.md (Phase 4), docs/phase4-decisions.md
- H1 (#68) merged: favorite team and jersey number (no flag, no migration)
- H2 (#70) merged: `player_fame` table, `python -m fame`, docs/fame-tiers.md. Owner runs migration 0008 then `npm run ingest` before H3 reads tiers.

- H3 (#71) merged: selector, tiers in every mode, 500-round tests.
- H4 (#72) merged: migration 0009 (`cards`, `card_photos`, RLS), `python -m catalogue` (338 cards), `python -m photos` (34 cards with a free photo), `/ultimate/cards`, flippable card at `/ultimate`. Owner: migration 0009 then `npm run ingest`.
- H5 (#74) merged: migration 0010 (`card_inventory`, RLS), starter grant, earned cards folded in, `/collection` page. Owner: migration 0010 then `npm run ingest` is not needed; revoke SQL goes in DEPLOY-STEPS H (H9).
- H6 (#76) merged: migration 0011 (`wallet_ledger`, `pack_openings`, RLS), `/packs`, coins on claim, packs page. Deleting an account now removes inventory, ledger and openings.- H7 (#65) on `phase4/h7-upgrades`: migration 0012 (`card_inventory.level`), convert, upgrade, goals. Next: H8 squad (#66), then H9. DONE-PHASE4 not created.
- H7 (#77) merged: migration 0012 (`card_inventory.level`), convert, upgrade, goals.
- H8 (#78) merged: `/squad`, squad page and image, no migration.
- H9 (#79) merged; H9b spin draft phone layout on `phase4/h9-spin-phone`. Next: merge it, tag and release v1.3.0 (`gh release create`), then create DONE-PHASE4 if the Definition of Done holds.
- v1.3.0 released at 53089b1; clean clone passed `npm run setup` and `npm run check`. Phase 4 complete.

## Phase 5 (v1.3.1, fixes from the live QA)
- Kickoff done: SPEC R301-R330, PLAN J1-J7, issues #82-#92, docs/phase5-decisions.md
- J1 (#93) merged: R301-R303. J2 (#94) merged. J2b (#95) merged: R323-R325.
- J3 (cards, ratings v2, squad, Hall): R307-R312. Data reload after deploy (DEPLOY-STEPS I in J7).
- J4 (team rule, difficulty, surprises, search, history): R313-R319.
- J5 (phone layout, Daily above the fold): R320.
- J5b (prize wheel, 6 packs): R326, R327. Next: J5c (remove NFL Roulette and blur).
