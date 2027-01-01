# SPEC: NFL Trivia Engine v1.0

Every requirement has at least one automated test that names its ID. Tick a box only when that test passes. `npm run check` runs all of them; the checks in `backend/tests/data` are skipped until the real data is loaded.

## Player identification (Mode 1)
- [x] R1 Random headshot: a round shows one random player's headshot and no identifying data. Tests: `test_identification.py`, `who.spec.ts`.
- [x] R2 Text answers and aliases: full name, nickname, and spelling variants (case, punctuation, suffix, accents) are accepted. Tests: `test_identification.py`, `test_reference_endpoints.py`, `test_validate_stat.py`, `test_ingest.py`, `who.spec.ts`.
- [x] R3 Validation by ID: answers resolve through alias records to a stable player ID; names are never identity. Tests: `test_eligibility_oracle.py`, `test_identification.py`, `test_regressions.py`, `test_validate_stat.py`, `who.spec.ts`.
- [x] R4 Reveal: identity, position, teams, career span and key stats appear only after submission or give-up. Tests: `test_identification.py`, `who.spec.ts`.
- [x] R5 Difficulty and no-repeat: difficulty changes the player pool; a player does not recur inside the no-repeat window. Tests: `test_identification.py`, `who.spec.ts`.
- [x] R6 Image fallback: a missing or broken headshot shows a fallback and the round stays playable. Tests: `test_identification.py`, `test_regressions.py`, `test_headshots.py`, `who.spec.ts`.
- [x] R7 Active and retired players are both supported and filterable. Tests: `test_identification.py`, `test_reference_endpoints.py`, `test_ingest.py`, `who.spec.ts`.

## Statistical roulette (Mode 2)
- [x] R8 Category and threshold: a random eligible category and a threshold drawn from the real distribution. Tests: `test_regressions.py`, `roulette.spec.ts`.
- [x] R9 Team constraint: a random team is selected when the rules require one. Tests: `test_generate.py`, `roulette.spec.ts`.
- [x] R10 Answer validation: the statistic and the historical team relationship must both hold. Tests: `test_eligibility_oracle.py`, `test_validate_stat.py`, `roulette.spec.ts`.
- [x] R11 Duplicates: a repeated player is rejected and never scores twice. Tests: `test_validate_stat.py`, `roulette.spec.ts`.
- [x] R12 Round types: unlimited-answer, one-answer and timed rounds; the server enforces the time limit. Tests: `test_regressions.py`, `test_validate_stat.py`, `roulette.spec.ts`, `who.spec.ts`.
- [x] R13 Round end: accepted answers are shown, with the eligible answers, only after the round ends. Tests: `test_validate_stat.py`.

## Random generator (Mode 3)
- [x] R14 (retired by R329) Wheels: team, player, position, season, category and difficulty. Tests: `test_generate.py`.
- [x] R15 (retired by R329) Rerolls and range: any wheel can be rerolled; the historical range is configurable. Tests: `test_generate.py`, `test_regressions.py`.
- [x] R16 (retired by R329) Valid combinations: position-incompatible or empty combinations are never shown; the result is a challenge card. Tests: `test_generate.py`, `test_regressions.py`.

## Scoring
- [x] R17 Points, difficulty multipliers and streaks are computed on the server. Tests: `test_validate_stat.py`, `test_scoring.py`, `roulette.spec.ts`, `who.spec.ts`.
- [x] R18 Optional timer with a time-based bonus. Tests: `test_validate_stat.py`, `test_scoring.py`, `who.spec.ts`.
- [x] R19 Session history and personal statistics are stored per anonymous session. Tests: `test_sessions_and_errors.py`, `test_validate_stat.py`, `roulette.spec.ts`, `who.spec.ts`.

## NFL-024: generate statistical landmark
- [x] R20 Follows the 8-step sequence: category, scope, target, team, verify, regenerate if empty, store, return. Tests: `test_generate.py`.
- [x] R21 At least one eligible answer (and the tier's minimum) is verified before a challenge is returned. Tests: `test_eligibility_oracle.py`.
- [x] R22 Provenance stored: source, release, import timestamp, cutoff, season type, category, validation version, rules. Tests: `test_eligibility_oracle.py`, `test_generate.py`.
- [x] R23 Another challenge can be requested, and recent challenges are not repeated. Tests: `test_generate.py`, `test_regressions.py`, `roulette.spec.ts`.

## Data quality (brief section 10)
- [x] R24 Player identity: no duplicate player IDs; aliases resolve to the correct ID. Tests: `test_ingest.py`, `test_reference.py`.
- [x] R25 Career totals equal the aggregation of eligible season records and match reference records. Tests: `test_ingest.py`, `test_reference.py`.
- [x] R26 Team history follows the documented participation rule. Tests: `test_ingest.py`, `test_reference.py`.
- [x] R27 Historical cutoff: no statistic after the cutoff is counted. Tests: `test_cutoff_states.py`, `test_eligibility_oracle.py`, `test_generate.py`, `test_regressions.py`, `test_reference.py`.
- [x] R28 Data refresh: re-ingesting updates data without duplicating or corrupting history. Tests: `test_download.py`, `test_ingest.py`.
- [x] R29 Postseason is stored separately and counted only when the rules request it. Tests: `test_eligibility_oracle.py`, `test_generate.py`, `test_reference_endpoints.py`, `test_ingest.py`, `test_reference.py`, `roulette.spec.ts`.
- [x] R30 Ingestion runs from one command, keeps raw apart from processed, and records source, release and timestamp. Tests: `test_download.py`.

## API (brief section 7)
- [x] R31 `GET /players/random` and `GET /players/{id}`. Tests: `test_reference_endpoints.py`, `test_regressions.py`.
- [x] R32 `GET /teams`, `GET /teams/random` and `GET /stats/categories`. Tests: `test_reference_endpoints.py`.
- [x] R33 `POST /game/session` and `GET /game/session/{id}`. Tests: `test_sessions_and_errors.py`.
- [x] R34 `POST /game/generate` and `POST /game/next`. Tests: `test_generate.py`, `test_regressions.py`, `test_sessions_and_errors.py`.
- [x] R35 `POST /game/validate`. Tests: `test_regressions.py`, `test_sessions_and_errors.py`, `test_validate_stat.py`.
- [x] R36 `GET /leaderboard` (local, anonymous). Tests: `test_sessions_and_errors.py`.
- [x] R37 No endpoint exposes answers, or the answer count's members, before the reveal stage. Tests: `test_leak.py`, `roulette.spec.ts`, `who.spec.ts`.

## Non-functional
- [x] R38 Responsive from 360px to 1920px, keyboard navigable, WCAG AA contrast, reduced motion respected. Tests: `a11y.spec.ts`, `roulette.spec.ts`, `who.spec.ts`.
- [x] R39 Loading, empty and error states in every view. Tests: `roulette.spec.ts`, `who.spec.ts`.
- [x] R40 Sport-specific rules are separate from shared sessions, scoring and timers. Tests: `test_schema.py`, `test_scoring.py`.

## Non-goals (v1)
Accounts, authentication, public leaderboards, Career Detective, Grid, awards-based questions, players or
statistics before 1999, blurred or progressive images, other sports, redistributing headshots, cloud deployment.

# Phase 2

Each line: requirement, acceptance criterion, test file (tests are named `test_R<n>_...` or carry `R<n>` in the title).

## Foundations (P1)
- [x] R41 Additive Alembic migrations. Accept: `upgrade head` works on an empty database and on a v1.0.0 database, and matches the models. Tests: `test_migrations.py`.
- [x] R42 Feature flags. Accept: with a feature off, its endpoints answer 404, its categories are hidden and `/meta` omits it. Tests: `test_features.py`.
- [x] R43 Daily seed and date. Accept: the puzzle date is the America/New_York date, stable across DST. Tests: `test_daily_seed.py`.

## Defensive categories (P2, F9)
- [x] R44 Tackles and forced fumbles are ingested and aggregated. Accept: career rows equal season sums; known records match. Tests: `test_ingest.py`, `test_reference.py`.
- [x] R45 Defensive categories in Statistical Roulette and NFL Roulette. Accept: only defensive position groups, never an empty answer set. Tests: `test_features.py`.

## Career Detective (P3, F1)
- [x] R46 Draft, college and body data are ingested. Accept: values match the source for reference players. Tests: `test_ingest.py`.
- [x] R47 Clues in fixed order, one per request. Accept: no response holds a later clue, the name or the ID before the round ends. Tests: `test_detective.py`, `detective.spec.ts`.
- [x] R48 Score falls with each clue and wrong guess, times difficulty, computed on the server. Accept: exact values. Tests: `test_detective.py`.
- [x] R49 Only players with all clue data and a real headshot, tiered by a documented prominence measure. Accept: tiers do not overlap. Tests: `test_detective.py`.

## Dream Team (P4, F6)
- [x] R50 Eight slots with position rules; a player once. Accept: wrong position and repeats are rejected with a reason. Tests: `test_dreamteam.py`, `dreamteam.spec.ts`.
- [x] R51 Constraints (all-time, team, name theme, decade, college) are never impossible. Accept: every slot has the threshold of eligible players. Tests: `test_dreamteam.py`.
- [x] R52 Scoring against the true optimal lineup, including FLEX. Accept: optimal equals brute force on a small pool. Tests: `test_dreamteam.py`.
- [x] R53 No eligible or optimal list before the lineup is finished. Tests: `test_dreamteam.py`.

## Grid (P5, F2)
- [x] R54 3x3 grid where every cell has at least the minimum eligible players. Accept: checked for generated grids. Tests: `test_grid.py`.
- [x] R55 Validation against both criteria, one use per player, 9 guesses, rarity from eligible count. Tests: `test_grid.py`, `grid.spec.ts`.

## Daily, streaks, sharing (P6, F3, F4)
- [x] R56 One stored set of daily rounds and one daily grid per date, identical for everyone. Tests: `test_daily.py`.
- [x] R57 Streaks count consecutive New York dates, including DST and missed days. Tests: `test_daily.py`, `daily.spec.ts`.
- [x] R58 Spoiler-free result with copy button and countdown. Accept: no player name in it. Tests: `daily.spec.ts`.
- [x] R59 Share link with an opaque ID, non-sensitive data and a generated preview image. Tests: `test_daily.py`, `daily.spec.ts`.

## Reveal, sound, motion (P7, F7, F8)
- [x] R60 (retired by R328) The photo sharpens only after a wrong guess, decided by the server; points fall. Removed with its tests.
- [x] R61 Synthesized sound, haptics, mute remembered, reduced motion respected. Tests: `sound.spec.ts`.

## Accounts and leaderboard (P8, F5)
- [x] R62 Sign up, log in, log out, change password, delete account (removes all their data). Argon2id, no email. Tests: `test_accounts.py`, `accounts.spec.ts`.
- [x] R63 Server sessions in httpOnly Secure SameSite=Lax first-party cookies, CSRF protection, no fixation. Tests: `test_accounts.py`.
- [x] R64 Login and signup limits, offensive or look-alike usernames refused, injection harmless. Tests: `test_accounts.py`.
- [x] R65 Daily and all-time leaderboards per mode, top 100 plus own rank, from server-validated scores only, with plausibility checks. Tests: `test_leaderboard.py`.

## Awards (P9)
- [x] R66 Awards categories from an openly licensed source, or logged as blocked in `docs/data-sources.md`. Tests: none if blocked. Blocked: no openly licensed source (docs/data-sources.md).

# Phase 3: arcade

Tuning numbers live in docs/game-design.md and `backend/app/engine/tuning.py`.

## Progression (G1)
- [x] R100 XP is computed by the server from stored round results only; the client sends no XP or score. Accept: extra fields are ignored; unfinished or unknown rounds earn nothing. Tests: `test_progress.py`.
- [x] R101 About 50 levels with titles; fast early, slower later. Accept: one medium correct answer reaches level 2. Tests: `test_progress.py`.
- [x] R102 A round pays once; replays, too-fast answers and repetitive play are limited by per-day caps. Tests: `test_progress.py`.
- [x] R103 Per-mode bests, lifetime stats, streak multiplier and difficulty multipliers. Tests: `test_progress.py`.
- [x] R104 Daily play streak with one streak freeze earned per 7 days played. Tests: `test_progress.py`.
- [x] R105 Anonymous progress is kept per browser; accounts sync across devices; local progress imports once, deterministically, and never reaches ranked leaderboards. Tests: `test_progress.py`.

## Hub and juice (G2)
- [x] R106 Arcade home: avatar (from G5), level, XP bar, streak and freezes, best, daily status, PLAY RANDOM, mode cards with best score and "new". Tests: `arcade.spec.ts`.
- [x] R107 Every mode ends on a reward screen: count-up, XP bar, streak, next unlock, Next button reachable by Enter. Tests: `arcade.spec.ts`.
- [x] R108 Banners, combo counter, shake, confetti, sounds and haptics within 100 ms; calmer under reduced motion; toggles. Tests: `arcade.spec.ts`, `sound.spec.ts`.
- [x] R109 First reward within 15 s, first level-up within 2 min, first unlock within 5 min of a new visit. Tests: `arcade.spec.ts`.
- [x] R110 Surprise rounds with a documented probability, never two in a row (changed by R318). Tests: `test_progress.py`, `arcade.spec.ts`.

## Dream Team spin draft (G3, flag `dreamspin`)
- [x] R111 Eight picks (optional "lock" left out), each preceded by a server spin that lands only on a constraint with an eligible player for an empty slot; 2 re-spins. Tests: `test_dreamspin.py`.
- [x] R112 Picks validated by player ID; percentage against the best lineup for the same spin sequence; grade; share card. Classic mode kept; daily seeded variant. Tests: `test_dreamspin.py`, `dreamspin.spec.ts`.

## Endless (G4, flag `endless`)
- [x] R113 Three lives, mixed challenges, rising difficulty and multiplier, run summary, server-validated leaderboard. Tests: `test_endless.py`, `endless.spec.ts`.

## Avatar and profile (G5, flag `avatar`)
- [x] R114 Original layered SVG avatar with parts unlocked by level and achievements; profile page; nickname filtered like usernames. Tests: `test_avatar.py`, `profile.spec.ts`.

## Achievements and quests (G6, flag `quests`)
- [x] R115 At least 40 achievements, some hidden, with toasts and a trophy case. Tests: `test_quests.py`.
- [x] R116 Three daily quests and one weekly, deterministic by date and level, server-validated, with progress bars. Tests: `test_quests.py`, `quests.spec.ts`.

## Cards (G7, flag `cards`)
- [x] R117 A correct identification earns a card with a documented rarity; collection book by team and position. No packs. Tests: `test_cards.py`, `cards.spec.ts`.

## Connections (G8, flag `connections`)
- [x] R118 Four players, four options, exactly one true for all four; others false for at least one; tiers. Tests: `test_connections.py`.

## New challenge types (G9, flag `challenges2`)
- [x] R119 Single-season and, where data allows, single-game milestones; never an empty answer set. Tests: `test_milestones.py`.

## Hall of Fame (G10)
- [x] R120 Records, best lineups, rarest cards, top achievements and leaderboard tabs; accessibility and release. Tests: `hall.spec.ts`.

# Phase 4 (v1.3.0)

## Profile (H1, no flag)
- [x] R200 Favorite team (32 current names or None) can be set and changed, survives reload and re-login, and imports on sign-up. Test: `profile.spec.ts`, `test_avatar.py`.
- [x] R201 Jersey number 00 or 0-99, server-validated, saved, shown on the avatar and progress strip. Test: `profile.spec.ts`, `test_avatar.py`.
- [x] R202 "Edit profile" is reachable by tapping the avatar or name on mobile; saving shows "Saved"; every other profile field round-trips. Test: `profile.spec.ts`.

## Fame and difficulty (H2, H3, flag `difficulty`)
- [ ] R210 `python -m fame` writes an idempotent table (player_id, fame_score 0-100, tier, sources); it works without Wikimedia; ambiguous article matches are excluded, never guessed. Test: `test_fame.py`.
- [ ] R211 Ingest loads the table into `player_fame`; the running app never calls Wikimedia. Test: `test_fame.py`.
- [ ] R212 Docs list the top 50 players of each tier. Test: `test_fame.py`.
- [ ] R213 A remembered difficulty (default Easy) with a per-mode override; the server decides tier, pool and score; boards are per difficulty. Test: `test_difficulty.py`, `difficulty.spec.ts`.
- [ ] R214 500 generated Easy rounds per mode use only Easy-tier players and no empty or one-answer set. Test: `test_difficulty.py`.
- [ ] R215 Easy Who's That Player offers four names, one right, and no short timer. Test: `test_difficulty.py`, `difficulty.spec.ts`.

## Cards (H4, H5, flag `ultimate`)
- [x] R220 A card is separate from a player; one player can hold several cards; about 300 validated cards from a repeatable script. Test: `test_catalogue.py`.
- [x] R221 Ratings are `custom` v1, position-aware, versioned, with stored inputs and six attributes. Test: `test_catalogue.py`.
- [x] R222 Card front and flippable back (click, tap, F; cross-fade under reduced motion) for every position, rarity and series; readable at 360 px; rarity not shown by colour alone. Test: `ultimate.spec.ts`.
- [x] R223 Stats and history come only from stored data through templates. Test: `test_catalogue.py`.
- [x] R224 Photos are recorded URLs with a free licence only, credited on the back, with a silhouette fallback; no image files in the repo. Test: `test_photos.py`, `ultimate.spec.ts`. (Superseded by R1141-R1142 where it speaks of portraits.)
- [x] R225 Inventory with source and time, filters, progress, visible duplicates, persistence after re-login. Test: `test_inventory.py`, `ultimate.spec.ts`.
- [x] R226 One-time starter grant for accounts and anonymous players; earlier earned cards are all kept. Test: `test_inventory.py`.

## Coins, packs, upgrades (H6, H7, flag `packs`)
- [x] R230 Coins come only from validated rounds, scaled and capped; the balance equals the ledger sum. Test: `test_wallet.py`.
- [x] R231 Each pack shows price, size, guarantee and odds before purchase; odds hold over a large sample. Test: `test_packs.py`.
- [x] R232 Purchase is atomic and idempotent; client ids and ratings are ignored. Test: `test_packs.py`.
- [x] R233 Duplicates become training points; capped upgrades never change the original rating. Test: `test_upgrades.py`.
- [x] R234 Level and collection goals pay coins or a pack once. Test: `test_upgrades.py`.

## Squad (H8, flag `squad`)
- [x] R240 Eight slots (QB, WR, WR, RB, RB, TE, FLEX, DEF); the server checks position, ownership and no repeat; weighted overall; saved. Test: `test_squad.py`, `squad.spec.ts`.
- [x] R241 Share image of the eight cards drawn in code; a finished Dream Team loads only owned cards. Test: `test_squad.py`, `squad.spec.ts`.

## Carry-over and safety (H9)
- [x] R250 Lighthouse performance improves; before and after recorded in docs/phase4-decisions.md. Partly: the home page only (H9a).
- [x] R251 At 360 px answer boxes are above the fold, pop-ups do not cover the question, the spin draft fits. Test: `mobile.spec.ts`.
- [x] R252 Every new table has row level security and no `anon`/`authenticated` access. Test: `test_security.py`.
- [x] R253 Footer: "Unofficial fan project. Not affiliated with the NFL, its teams, players or EA SPORTS." Test: `smoke.spec.ts`.

# Phase 5: fixes from the v1.3.0 QA run

R300 + n is item n of the Phase 5 brief. Tests are named `test_R<n>_...` or carry `R<n>` in the title.

## Integrity and answer leaks (J1)
- [x] R301 Career Detective: no photo URL, player id or name is in any response before the photo clue stage (or the reveal); the photo is shown plainly; the URL holds no name or id. Test: `test_detective.py, detective.spec.ts`.
- [x] R302 Endless: Easy shows four choice buttons; Medium and Hard responses carry no choices. Test: `test_endless.py, endless.spec.ts`.
- [x] R303 A given-up round pays no streak, correct credit or cards in any mode; Dream Team pays XP and coins only for validly scored picks, scaled down, with a documented cap; all rewards are server-computed. Test: `test_giveup.py`.

## Packs and coins (J2)
- [x] R304 The site proxy forwards Idempotency-Key (allowlist), a pack can be bought through it in a browser, and no API error reaches a player as developer text. Test: `packs.spec.ts, errors.spec.ts`.
- [x] R305 Pack contents reach the Collection, Skip reveals the rest, double click and reload charge once, too few coins charges nothing, upgrades show before/after and cap, duplicates become training points. Test: `test_packs.py, packs.spec.ts`.
- [x] R306 The daily coin cap and the coins left today are shown wherever coins are earned or spent. Test: `test_wallet.py, packs.spec.ts`.

## Cards only from packs, card-use bonus (J2b)
- [x] R323 Only pack opening (and migration) writes card ownership, through one server function; other rewards give coins, XP, points or unopened packs; the starter is an unopened free pack. Test: `test_card_writes.py`.
- [x] R324 Owned cards are all kept; old-way earnings are logged; reward screens show coins, XP and progress to a pack. Test: `test_inventory.py`.
- [x] R325 Card-use bonus XP: server only, correct and completed answers, once per player per round, round and day caps, no effect on score, coins or boards; owned badge in pickers; times-used count. Test: `test_card_bonus.py, collection.spec.ts`.

## Cards, ratings, catalogue, squad (J3)
- [x] R307 Reward screen, Collection and Hall of Fame show the same catalogue card (rarity, rating, series) for a player. Test: `test_consistency.py`.
- [x] R308 Cards are matched by player_id; every Easy-tier player has a card; docs/catalogue.md lists them. Test: `test_ratings.py`.
- [x] R309 Ratings v2: each position's top 10 are Easy or Medium tier, no Hard-tier player is Legend or Iconic, fixture pairs hold; card ids and ownership unchanged. Test: `test_ratings.py`.
- [x] R310 The squad DEFENSE slot takes every defensive position from one normalizing function; unknown positions are refused with a reason. Test: `test_squad.py`.
- [x] R311 The squad overall updates as cards are swapped and equals the saved value after reload. Test: `squad.spec.ts`.
- [x] R312 Hall of Fame loads for a new player and for one with saved lineups. Test: `test_lineups.py, hall.spec.ts`.

## Gameplay correctness and wording (J4)
- [x] R313 The team rule is defined once; prompt text, validator and answer set agree; 500 generated rounds per rule type. Test: `test_team_rule.py`.
- [x] R314 Easy Career Detective has at least as many clues as Medium; a disabled control says why. Test: `test_detective.py, detective.spec.ts`.
- [x] R315 One difficulty setting, shown and changeable at every mode's start and between rounds, with wording that fits it. Test: `difficulty.spec.ts`.
- [x] R316 History shows names, not ids; the home Daily line has its number; team names keep their capitals. Test: `test_history.py`.
- [x] R317 Suggestions rank exact, then prefix, then fuzzy matches. Test: `test_search.py`.
- [x] R318 Surprise rounds appear at the documented rate over many simulated rounds. Test: `test_progress.py`.
- [x] R319 Easy limits only what is shown or targeted, never what is accepted; Easy answer-set sizes are reported. Test: `test_difficulty.py`.

## Layout (J5)
- [x] R320 At 360x740 all four Easy choices show clear of the score bar; at 1280x800 the Daily answer box is above the fold. Test: `mobile.spec.ts`.

## A real, visible wheel (J5b)
- [x] R326 A drawn round wheel with 8 to 12 labelled, coloured wedges of many kinds, a legend and selectable wheel packs. Test: `wheel.spec.ts`.
- [x] R327 The server picks the wheel result first and it is never impossible (500 spins per pack); keyboard, reduced motion, screen reader and 360 px. Test: `test_dreamspin.py, wheel.spec.ts`.

## Remove NFL Roulette and image blur (J5c)
- [x] R328 No blur or pixelation on any player photo and no progressive-sharpen option. Test: `test_no_blur.py`.
- [x] R329 NFL Roulette is gone from UI, rotations, quests and server generation (one constant); old URL redirects home; history and progress are kept. Test: `test_no_roulette.py, smoke.spec.ts`.

## Card polish (J6)
- [x] R321 Premium card front and back, honest franchise name for the season shown, a credit line for every image source. Test: `ultimate.spec.ts, test_catalogue.py`.

## Sticker-album Collection (J6b)
- [x] R330 Collection is a sticker album: pages and slots, uncoloured missing slots, page progress and rewards, cards stick in after a pack, filters, keyboard and screen-reader labels. Test: `test_album.py, album.spec.ts`.

## Release v1.3.1 (J7)
- [x] R322 Full gate, local QA pass, README and docs, DEPLOY-STEPS section I, release v1.3.1. Test: `npm run check`.

# Phase 6: Season mode and Card battles (R500+)
Numbers are in docs/game-design.md; choices in docs/phase6-decisions.md.

## Shared engine (K1)
- [x] R500 Team power is the weighted sum of shown ratings (rating plus upgrade level) by slot weight, an empty slot counting 0; the stored rating is unchanged. Test: `test_match.py, test_power.py`.
- [x] R501 Auto-fill saves the owned cards with the highest shown rating per slot, one player once, chosen by the server. Test: `test_power.py`.
- [x] R502 Opponents are deterministic from a seed, carry a franchise name as text, 8 catalogue cards none of them in the player's lineup, and hit their target power within 3. Test: `test_match.py`.
- [x] R503 A match is deterministic for a seed; measured win rates follow the documented curve, caps hold, scores are non-negative and never tied. Test: `test_match.py`.
- [x] R504 Each correct trivia answer is one boost; boosts are capped, never lift a floor-level mismatch, and wrong answers cost nothing. Test: `test_match.py`.

## Season (K2 server, K3 interface), flag `season`
- [x] R510 A season is 17 games with ramping opponents, a home/away mix and one active season per player; games are played in order with the squad snapshotted when the game starts. Test: `test_season.py`.
- [x] R511 Seeds, results and unrevealed answers are never sent before the result. Test: `test_season.py`.
- [x] R512 A simulated league table; 9 wins reach four playoff rounds; missing them still finishes the season with participation rewards. Test: `test_season.py`.
- [x] R513 Rewards are coins, XP, training points or unopened packs, paid once, never on tampering, within daily caps that are shown. Test: `test_season.py`.
- [x] R514 Abandoning keeps what was paid; a new season costs nothing; reload mid-game resumes it. Test: `test_season.py`.
- [x] R515 Season screen: pregame trivia, dramatic reveal, result, standings, hub and menu entries with progress; keyboard, reduced motion, screen reader, 360 px. Test: `season.spec.ts`.
- [x] R516 A finished season shows in the Hall of Fame and profile; a Champion gets a trophy and an avatar item. Test: `test_season.py, season.spec.ts`.

## Card battles (K4 server, K5 interface), flag `battles`
- [x] R520 A 30-stage ladder, a boss every 10; 8 matchups resolved one at a time, 5 wins the battle; up to 3 boosts, each placed before its matchup is revealed. Test: `test_battles.py`.
- [x] R521 1 to 3 stars by margin; first-clear rewards once, packs at 10, 20, 30; replays pay less and are capped; a defeat costs nothing. Test: `test_battles.py`.
- [x] R522 Snapshot and seed stay on the server; revealing a matchup twice gives the same result and pays once. Test: `test_battles.py`.
- [x] R523 Battle screen: face-off reveal, ladder, hub and menu entries with progress; keyboard, reduced motion, screen reader, 360 px. Test: `battles.spec.ts`.

## Wrap-up (K6)
- [x] R530 Achievements for winning a season, stage 10, and winning with an upgraded card. Test: `test_season.py, test_battles.py`.
- [x] R531 Full-season and 12-stage playthroughs, accessibility, code-split screens, README, DEPLOY-STEPS section J, release v1.4.0. Test: `season.spec.ts, battles.spec.ts, npm run check`.

# Phase 7: Huddle Up (R600+)
Design in docs/game-design.md (Phase 7); choices in docs/phase7-decisions.md.

## Bug fixes, QA leftovers, economy (L1)
- [x] R600 Every round endpoint (validate, reveal, give up, hints) answers 404 to anyone but the account or anonymous identity that made the round. Test: `test_ownership.py`.
- [x] R601 No coin cap anywhere (rounds, season, battles); XP, training and pack caps stay; no screen mentions a coin cap. Test: `test_packs.py, test_season.py, test_battles.py`.
- [x] R602 Every level grants a gift once (coins; an unopened pack at 5, 10, 15, then every 10), shown on a celebration screen; the progress strip names the next gift. Test: `test_gifts.py, gifts.spec.ts`.
- [x] R603 A correct-answer streak of 5, 10, 15... rolls a free pack server-side at 25%, once per streak step. Test: `test_gifts.py`.
- [x] R604 The leaderboard page loads and shows scores. Test: `test_leaderboard.py, accounts.spec.ts`.
- [x] R605 Jersey number 100 is refused, never saved as 10. Test: `profile.spec.ts`.
- [x] R606 Capped rewards are marked as lost; focus follows Start game and screen changes; reduced motion shows results at once; counts use correct plurals; no unused-preload warnings. Test: `season.spec.ts, battles.spec.ts, a11y.spec.ts`.
- [x] R607 Issue #67: a bounded pass on phone performance, measured before and after. Test: `docs/phase7-decisions.md`.

## Name, home page, how-to (L2)
- [x] R610 The app is called Huddle Up from one constant (title, header, metadata, share cards, how-to); the README says the same. Test: `smoke.spec.ts`.
- [x] R611 Home shows large buttons grouped Play, Collect, Compete, with focus states and 44 px touch targets. Test: `smoke.spec.ts, mobile.spec.ts`.
- [x] R612 A first visit shows a skippable, keyboard-accessible 5 to 7 card walkthrough, reopened by How to play; seen state per account, or local when anonymous. Test: `howto.spec.ts, test_howto.py`.

## Smoother transitions (L3)
- [x] R620 Who's That Player, Roulette, Detective, Connections and Endless prefetch the next round, keep a stable layout with skeletons, and continue on Enter; no scoring change. Test: `test_prepared.py, transitions.spec.ts`.
- [x] R621 Milestones is a round type inside Statistical Roulette; its old routes redirect there. Test: `test_milestones.py, milestones.spec.ts`.
- [x] R630 Every shown card flips by click, F or a Flip button, with a reduced-motion cross-fade, without any server call or selection change. Test: `flip.spec.ts`.

## Card stats and rating (L4)
- [x] R640 Each card has STR, SPD, SKL, DEF and CLT from 0 to 100, derived deterministically by the catalogue builder with a model version. Test: `test_stats.py`.
- [x] R641 Famous players land in sensible ranges per stat. Test: `test_stats.py`.
- [x] R642 No migration (stats live in the card inputs); card ids are unchanged and owned cards stay owned; clutch weighs in the overall rating. Test: `test_stats.py, test_catalogue.py`.
- [x] R643 Card faces show the five stats. Test: `flip.spec.ts`.

## Dream Team upgrades (L5)
- [x] R650 Picked players show their picture on the team cards. Test: `dreamspin.spec.ts`.
- [x] R651 An empty field circle selects its slot; a filled one shows the card. Test: `dreamspin.spec.ts`.
- [x] R652 Double spin needs a rule wheel and a position wheel per pick, server-checked; the best team respects both, and says so if best-effort. Test: `test_dreamspin.py, dreamspin.spec.ts`.

## Grid upgrades (L6)
- [x] R660 The Grid fills the available space with readable cells on phone and desktop. Test: `grid.spec.ts` (desktop and mobile projects).
- [x] R661 A filled cell shows the player's picture. Test: `grid.spec.ts`.
- [x] R662 College and team headers are original crest badges with accessible names and 'Played at X' tooltips; undrafted stays text. Test: `grid.spec.ts`.

## Packs, collection, cleanup (L7)
- [x] R670 Packs page: distinct pack designs, odds before buying, coins shown, a satisfying buy. Test: `packs.spec.ts`.
- [x] R671 Opening takes the full screen: charge, shake by rarity, burst, cards one by one with picture, skip, sound, haptics, reduced motion; the server opening is unchanged. Test: `packs.spec.ts, test_packs.py`.
- [x] R672 Collection shows faces as soon as it loads, lazily, with placeholders. Test: `album.spec.ts`.
- [x] R673 Ultimate and Squad pages are removed (redirects); History and Hall of Fame are one page with tabs. Test: `hall.spec.ts`.

## Season mode rebuild (L8)
- [x] R680 A squad-builder board with 8 slots, drag and drop by pointer and touch, a keyboard way, and the team number before Start season. Test: `squad.spec.ts`.
- [x] R681 Generate my best team fills the best owned cards. Test: `squad.spec.ts, test_squad.py`.
- [x] R682 Sim game and Sim to end of season (stopping at the playoffs): seeded, server-side, deterministic, using the five stats; no pregame trivia boost. Test: `test_season.py, test_clutch.py`.
- [x] R683 Close games have 1 or 2 clutch moments with one mixed trivia question; a right answer improves that moment by a capped amount, computed on the server. Test: `test_clutch.py`.
- [x] R684 The champion path pays once on a strong local squad; XP at the cap pays zero. Test: `test_season.py`.

## Card battles, SuperCard style (L9)
- [x] R690 Five-card hands; each round announces a stat, both lock a card, higher value wins, used cards leave; documented bonuses and tie rule. Test: `test_battles.py`.
- [x] R691 The opponent's cards and lock are not in any response before the player's own lock for that round. Test: `test_battles.py, battles.spec.ts`.
- [x] R692 With flag pvp, opponents are other players' saved squad snapshots of similar power, else a labelled practice opponent; a trophy count and a ladder show display names only. Test: `test_pvp.py`.
- [x] R693 Rewards are server-decided and idempotent, with a per-opponent cooldown and a timeout for abandoned battles. Test: `test_pvp.py`.
- [x] R694 The 30-stage Campaign uses the new rules; earned stars are kept by an additive migration. Test: `test_battles.py, test_migrations.py`.
- [x] R695 A card-show battle screen: stat spotlight, filling bars, face-off, winner shockwave, finale, sound, haptics, reduced motion, keyboard, 360 px. Test: `battles.spec.ts`.

## Daily Ultimate Run (L10)
- [x] R700 The Daily is an endless Hard run with 3 lives and one seed for everyone, the best source of XP and coins. Test: `test_daily.py, daily.spec.ts`.
- [x] R701 A finished run goes to the daily leaderboard with the player's rank highlighted; daily and all-time tabs. Test: `daily.spec.ts`.
- [x] R702 The top 3 of a day get one Ultimate pack each, settled lazily and exactly once, claimed on the next visit. Test: `test_settlement.py`.
- [x] R703 The Ultimate pack has documented odds clearly better than Standard and is not sold. Test: `test_packs.py`.

## Checks and release (L11)
- [x] R710 Local Playwright playthroughs of every changed mode, reduced motion on and off, phone and keyboard; accessibility and bundle review. Test: `npm run check`.
- [x] R711 README, screenshots, DEPLOY-STEPS section K, release v1.5.0. Test: `docs/DEPLOY-STEPS.md`.

# Phase 8: Product experience overhaul (R800+)
Plan in PLAN.md; choices in docs/product-decisions.md and docs/phase8-decisions.md. PHASE8_PROMPT.md asks for R700+, which Phase 7 already uses (PD0).

## Discovery and QA fixes (M0, M1)
- [x] R800 The live site is checked read-only and the journey, ranked friction list and baseline are recorded. Test: `docs/phase8-discovery.md`.
- [x] R801 Every QA failure is fixed with a regression test or listed in docs/backlog.md with a reason. Test: `docs/backlog.md`.

## Foundation (M2: HU-01, HU-02)
- [x] R810 The home page is a hub with one primary action, modes grouped Play, Collect and Compete, and a status strip (level, XP bar, coins, daily run state, streak, waiting packs or gift) that works at 360 px. Test: `hub.spec.ts`.
- [x] R811 Colour, type, spacing, radius, shadow and motion tokens and shared components (button, card, panel, badge, modal, toast, tabs, progress, skeleton) are used by every core screen and documented in docs/design-system.md. Test: `design.spec.ts`.
- [x] R812 One navigation pattern works on every screen and on phones; each screen has loading, error and empty states; reduced motion, mute and keyboard work everywhere. Test: `nav.spec.ts, a11y.spec.ts`.

## Core play (M3: HU-03)
- [x] R820 All trivia modes share one question frame with idle, answering, correct, incorrect, timed-out and gave-up states, each shown by colour, icon and text, with progress, timer and streak where relevant. Test: `summary.spec.ts`.
- [x] R821 Every round or run ends in a summary with correct answers, score, XP, coins, streak change, level progress, next reward and one next action; the numbers equal the server ledger. Test: `test_summary.py, summary.spec.ts`.
- [x] R822 A "How rewards work" explainer opens from the summary and the how-to. Test: `summary.spec.ts`.

## Rewards (M4: HU-04)
- [x] R830 Cost, odds and contents show before buying; buying asks for confirmation, which can be turned off; too few coins explains how to earn more with a link. Test: `packs.spec.ts`.
- [x] R831 The reveal is short and skippable and shows identity, rarity, stats, NEW or duplicate, the balance and collection completion. Test: `packs.spec.ts, test_packs.py`.
- [x] R832 Duplicate handling is shown in the reveal at a documented rate, and rarity looks the same on every screen, with a non-colour cue. Test: `test_packs.py, packs.spec.ts`.

## Return loop (M5: HU-05, HU-06)
- [x] R840 The hub shows level progress, next gift, collection completion, streak and server-tracked personal bests; round summaries show level, gift, streak and collection. Test: `test_objectives.py, today.spec.ts`.
- [x] R841 Three daily objectives per player day come from a documented pool (the same three for everyone that day, PD6), pay coins or XP only, are checked on the server and are claimed once. Test: `test_objectives.py`.
- [x] R842 One Ultimate Run card shows rules, lives, completion, rank, time to reset and the prize; the play streak reminder has no pressure wording or countdown. Test: `daily.spec.ts`.

## Competitive polish (M6: HU-07)
- [x] R850 Card stats are labelled and readable everywhere, selection is obvious, and battles explain each round and match (deciding stat, margin, best card, rewards). Test: `recap.spec.ts, a11y.spec.ts`.
- [x] R851 A season ends in a recap with record, standout cards, rewards and a next goal; squad hints explain roles in plain words and saves are confirmed. Test: `test_season.py, recap.spec.ts`.
- [x] R852 Leaderboards show your rank with neighbours, the last 20 battles and seasons are listed, and simulated balance results are in docs/balance.md. Test: `test_leaderboard.py, test_pvp.py`.

## First session and measurement (M7)
- [x] R860 A new player is guided through one Easy round, its reward, the Starter pack and back to the hub with a next goal, on desktop and phone. Test: `newplayer.spec.ts`.
- [x] R861 Only aggregate daily counters are stored, with no personal identifier, cookie or IP; `python -m report` prints the funnel and reward loop. Test: `test_counters.py`.
- [x] R862 docs/PLAYTEST.md gives a five-player protocol without invented targets. Test: `docs/PLAYTEST.md`.

## Release (M8)
- [x] R870 Playthroughs pass locally, before and after results are in docs/phase8-results.md, DEPLOY-STEPS section L is complete and v1.6.0 is released. Test: `npm run check`.

# Phase 9: Roadmap iterations (R900+)
Plan in PLAN.md. PHASE9_PROMPT.md asks for R800+, which Phase 8 already uses (P6 in docs/product-decisions.md). Boxes are ticked with the evidence in docs/phase9-audit.md.

## Owner request: the Play button
- [x] R910 Play always starts an Endless run with 3 lives at the remembered difficulty (Easy for a new player), with no setup screen, and a reload resumes it. Test: `hub.spec.ts, newplayer.spec.ts`.

## Iteration 1: Discovery and current-state audit (N0)
- [x] R901 HU-101 Inventory every route and mode: Every route and mode is listed with what it does and marked Working, Partial, Broken or Missing, with desktop and 360 px screenshots. Test: `docs/audit/current-state.md`.
- [x] R902 HU-102 New-player journey to the first pack: The path from first visit to the first opened pack is recorded with each confusing or blocking point and a screenshot. Test: `docs/audit/journey.md`.
- [x] R903 HU-103 UX and visual consistency review: Colour, type, buttons, cards and navigation findings each have a severity and a recommendation, desktop and mobile. Test: `docs/audit/ux-review.md`.
- [x] R904 HU-104 Technical assessment: Architecture and data-model diagrams, where scores, coins, XP and cards are calculated, every browser-forgeable value with a test attempting it, test coverage and the deployment process. Test: `docs/audit/technical.md, test_forgery.py`.
- [x] R905 HU-105 Bug and edge-case sweep: Refresh, back, slow network, double-click and offline are tried on every mode, each bug has repro steps and severity, and the 24 live checks run with one throwaway account that is deleted. Test: `docs/audit/bugs.md`.
- [x] R906 HU-106 Baseline for success metrics: Each success metric has a baseline or is marked not yet tracked with a proposal; layout shift, page weight, phone height and Lighthouse are medians of several runs. Test: `docs/audit/baseline.md`.
- [x] R907 HU-107 Prioritised backlog and Sprint 1 objectives: The backlog is ordered against the audit, finished tasks are closed with evidence and the next sprint objectives are written. Test: `docs/audit/backlog.md`.

## Iteration 2: Game Foundation (N1)
- [x] R911 HU-201 Visual design system: Colour, type, spacing, elevation and motion tokens; text meets WCAG AA checked by axe; the identity is original. Test: `a11y.spec.ts, design.spec.ts`.
- [x] R912 HU-202 Reusable components: Buttons, panels, menus, cards, modals and progress bars are built from tokens with hover, focus, disabled and loading states, documented with examples. Test: `design.spec.ts`.
- [x] R913 HU-203 Game hub with one Play action: The primary Play action is visible without scrolling and goes straight to Endless, every mode is reachable, level, XP, coins and daily status show, and a new player sees a designed empty state. Test: `hub.spec.ts`.
- [x] R914 HU-204 Consistent navigation: The same navigation is on every screen, the current location is highlighted, Back is predictable and it works by keyboard. Test: `nav.spec.ts`.
- [x] R915 HU-205 Responsive layouts: No horizontal scroll from 360 px to desktop and touch targets are at least 44 px, checked in Chromium, Firefox and WebKit. Test: `responsive.spec.ts`.
- [x] R916 HU-206 Progression display: The XP bar to the next level and the next reward preview use server values. Test: `hub.spec.ts`.
- [x] R917 HU-207 Screen transitions: Transitions never block input and respect reduced motion. Test: `a11y.spec.ts`.

## Iteration 3: Core Gameplay (N2)
- [x] R921 HU-301 Mode and difficulty selection: Each mode has a one-line description, difficulty is explained before starting, Easy draws on well-known players and the last choice is remembered. Test: `edges.spec.ts`, `test_difficulty.py`.
- [x] R922 HU-302 Unified question screen: Identification, statistics, career history, grid, connections and Endless challenges share one layout and work by touch, mouse and keyboard. Test: `edges.spec.ts`, `responsive.spec.ts`.
- [x] R923 HU-303 Answer feedback: Correct and incorrect differ by more than colour, the answer is shown after a miss, sound can be muted, reduced motion holds and feedback is short and skippable. Test: `summary.spec.ts`, `sound.spec.ts`, `transitions.spec.ts`.
- [x] R924 HU-304 Server-side checking and scoring: No answer is sent before submission, the server calculates score and timer and repeats are ignored, proven by attacks on every mode. Test: `test_leak.py`, `test_forgery.py`, `test_replay.py`.
- [x] R925 HU-305 Round progression: Question count and streak show, the next question takes at most one click and a refresh resumes or ends the round cleanly. Test: `edges.spec.ts`, `test_forgery.py`, `endless.spec.ts`.
- [x] R926 HU-306 End-of-round summary: Score, accuracy, streak, XP, coins and reviewable misses with one-tap Play Again; the numbers equal the server ledger. Test: `test_endless.py`, `test_summary.py`, `summary.spec.ts`.
- [x] R927 HU-307 Errors and edge cases: A network failure offers retry, an expired timer is handled once, missing images have a fallback and every HU-105 bug has a regression test. Test: `edges.spec.ts`, `who.spec.ts`.
- [x] R928 HU-308 Question quality controls: A question can be reported with a listed reason, once per player, rate limited; an owner command lists reports; no repeats in a round; every correct answer is accepted; each family records its data source and date. Test: `test_reports.py`, `edges.spec.ts`.

## Iteration 4: Rewards and Collection (N3)
- [x] R931 HU-401 Reliable currency ledger: Every earn and spend is recorded, purchases are atomic and safe to retry, the balance is never negative under parallel requests and ledger totals reconcile for all accounts. Test: `test_ledger.py`, `test_packs.py`.
- [x] R932 HU-402 Pack shop: Price, card count and odds show, an unaffordable pack shows the coins still needed, and prices and odds live in one module. Test: `test_packs.py`, `packs.spec.ts`.
- [x] R933 HU-403 Pack purchase flow: The server picks cards, a double click buys one pack and a paid pack that was never shown can be fetched and opened. Test: `test_ledger.py`, `packs.spec.ts`.
- [x] R934 HU-404 Pack opening and reveal: Cards reveal one at a time with rarity effects, can be skipped and mark duplicates and new cards. Test: `packs.spec.ts`, `test_packs.py`.
- [x] R935 HU-405 Card design and detail view: Rarity, rating, five stats, career history and player details, a photo fallback and a front/back flip. Test: `flip.spec.ts`, `ultimate.spec.ts`.
- [x] R936 HU-406 Collection: Owned and missing slots differ, filtering and sorting by team, position and rarity works and completion progress shows. Test: `album.spec.ts`, `ultimate.spec.ts`.
- [x] R937 HU-407 Card stat rules: Each of the five stats has a documented formula and an automated check that no card is best at everything without a rarity reason. Test: `test_card_balance.py`, docs/balance.md.

## Iteration 5: Progression and Retention (N4)
- [x] R941 HU-501 XP and level curve: The curve is in one config module and documented, early levels come quickly and no XP is lost or doubled. Test: `test_progression.py`, docs/game-design.md.
- [x] R942 HU-502 Level-up rewards and claiming: The reward shows on level-up, is claimable exactly once and stays until claimed. Test: `test_progression.py`, `test_gifts.py`, `gifts.spec.ts`.
- [x] R943 HU-503 Daily Ultimate Run: Hard, three lives, one reset at 00:00 America/Toronto with a countdown, tie-break by score then fewer questions then earlier finish, top three get one Ultimate pack once, tested with a simulated clock. Test: `test_progression.py`, `test_settlement.py`, `gifts.spec.ts`.
- [x] R944 HU-504 Daily objectives: Objectives change at the daily reset, progress comes from server events and rewards claim once. Test: `test_objectives.py`.
- [x] R945 HU-505 Streaks and records: Best score, longest streak and days played are tracked with plain rules; a missed day removes nothing and no urgency wording. Test: `test_progression.py`, `test_daily.py`.
- [x] R946 HU-506 Leaderboard presentation: Top players and my own rank, daily and all-time, with no private data. Test: `test_progression.py`, `test_leaderboard.py`.
- [x] R947 HU-507 Progression dashboard: Level, XP, objectives, streak, records and collection completion in one view. Test: `hub.spec.ts`, `test_objectives.py`.

## Iteration 6: Competitive Experience (N5)
- [x] R951 HU-601 Battle setup and hidden opponent: The player picks a card and a stat under written rules, the opponent card is not sent before commitment and strength is matched. Test: `test_battles.py`.
- [x] R952 HU-602 Reveal and comparison: Both cards flip, the stat is compared, ties have a shown rule and the reveal can be skipped. Test: `battles.spec.ts`.
- [x] R953 HU-603 Battle results and history: A recap with cards, stat, result and reward, and recent battles listed. Test: `recap.spec.ts`.
- [x] R954 HU-604 Eight-slot squad: QB, 2 WR, 2 RB, TE, FLEX and 1 defence, owned cards only, no duplicates, enforced by the server. Test: `test_squad.py`.
- [x] R955 HU-605 Drag and drop squad: Drag works by mouse and touch with tap-to-place and keyboard alternatives, and invalid drops are explained. Test: `squad.spec.ts`.
- [x] R956 HU-606 Season simulation: Stronger squads win more often but not always, results are saved on the server and a season resumes. Test: `test_season.py`.
- [x] R957 HU-607 Clutch questions: A written close-score rule triggers it, the answer changes the outcome and a refresh cannot reroll it. Test: `test_season.py`.
- [x] R958 HU-608 Fairness and balance review: Simulated matches report win rates by rarity and stat, rewards are capped and the matched win rate is 45 to 60 percent (met on the whole catalogue, 60%; Rare-only hands 44%; equal-strength online about 75%, docs/balance.md). Test: `test_balance.py`.

## Release and handoff (v1.7.0) (N6)
- [x] R960 Full gate and playthroughs pass in chromium, firefox, webkit and a 360 px touch viewport (signed-in journeys not verified in WebKit, docs/phase9-results.md). Test: `npm run check`.
- [x] R961 docs/phase9-results.md, the playtest, final retrospective and DEPLOY-STEPS section M are complete. Test: `docs/phase9-results.md`.
- [x] R962 v1.7.0 is released. Test: `gh release view v1.7.0`.

# Phase 10: polish release and Roll Call (v1.8.0)

R900-R962 belong to Phase 9, so Phase 10 starts at R1000.

## P1 Headshots
- [x] R1001 One picture priority everywhere: nflverse headshot, else a licence-checked Commons portrait with its credit, else the silhouette. A round whose question is the photo uses the headshot only. (Superseded by R1141-R1142 where it speaks of portraits.)
- [x] R1002 No action shots: gone from the photo script, the stored list and the selection. (Superseded by R1141-R1142 where it speaks of portraits.)
- [x] R1003 A picture link always belongs to the matching player id; nothing is guessed. (Superseded by R1141-R1142 where it speaks of portraits.)
- [x] R1004 A missing or broken image shows the silhouette at once without moving the layout, and is retried once.
- [x] R1005 Coverage before and after (all cards and each rarity) and the largest gaps are in docs/image-sources.md. (Superseded by R1141-R1142 where it speaks of portraits.)

## P2 Buttons instead of text links
- [x] R1011 Every anchor and link-styled element is listed in docs/audit/link-audit.md.
- [x] R1012 In-app navigation and actions are design-system buttons: at least 44 px, with hover, focus, pressed, disabled and loading states.
- [x] R1013 Only external credit, licence, footer and privacy-note links stay as links, marked with an icon and an accessible label.
- [x] R1014 CI fails on a new text-style in-app link outside the allowed components.

## P3 Battle lineup
- [x] R1021 Battles use the Season lineup builder (same components): field, pictures, drag and drop, tap and keyboard, overall, warnings. Season behaves as before.
- [x] R1022 "Generate my best lineup" is validated by the server: owned cards only, no duplicates, position rules.
- [x] R1023 One saved squad serves Season and Battles.
- [x] R1024 A "Choose your hand" step auto-selects the best cards, allows swaps and shows STR, SPD, SKL, DEF, CLT.
- [x] R1025 An incomplete squad warns but never blocks a battle, and the opponent stays hidden until commitment.

## P4 Double spin
- [x] R1031 One press spins both wheels side by side; the position wheel lands last, within a fraction of a second.
- [x] R1032 The server decides both results in one request and never answers with a pair that no player satisfies.
- [x] R1033 A refresh keeps the result; re-spin rules and costs are unchanged.
- [x] R1034 A combined banner names the pair; reduced motion, sound, haptics and 360 px work.

## P5 Roll Call (flag `rollcall`)
- [x] R1041 A daily timed list-recall puzzle, the same for everyone, with a title and countdown; time is in config (default 90 s).
- [x] R1042 The server checks every name (accents, "Jr.", unambiguous last name, ambiguity asks); suggestions come from the whole player pool; repeats are ignored.
- [x] R1043 No answer reaches the browser before the end; the reveal marks the missed and explains the list.
- [x] R1044 Score is correct answers plus a speed bonus on the server clock; late submissions are refused.
- [x] R1045 One ranked attempt per day per player; a refresh resumes it with the remaining time.
- [x] R1046 Daily and all-time leaderboards and a share result with no answers.
- [x] R1047 Flat XP and coins by score band, paid once, counted as a daily objective, no packs; an unranked archive practice that cannot be farmed.
- [x] R1048 Puzzle data is generated from allowed sources with attribution, ids matched, no duplicates, 5 to 40 answers, at most 5% unmatched, with spot checks.
- [x] R1049 Seeded daily schedule, no repeat within 60 days, kinds rotate, blocklist, 30-day owner review in docs/rollcall-puzzles.md.
- [x] R1050 Additive migration with row level security and revoked anon/authenticated access; aggregate counters.

## P6 Release
- [x] R1061 Full gate and playthroughs pass in chromium, firefox, webkit and the 360 px phone viewport.
- [x] R1062 README and DEPLOY-STEPS section N are complete.
- [x] R1063 v1.8.0 is released.

# Phase 11: launch readiness (v1.9.0, PHASE11_PROMPT.md)

R1000-R1063 belong to Phase 10, so Phase 11 starts at R1101.

## Q1 Name
- [x] R1101 The public name is "4th & Knowledge", from one constant on the web side and one on the API side, on every screen, title, metadata, share text and image, README and docs; repo, package, domain, database and variable names do not change.
- [x] R1102 A test fails if "Huddle Up" appears in user-facing code.
- [ ] R1103 Original text/CSS/SVG wordmark and tagline; the footer says it is a fan-made game not affiliated with or endorsed by the NFL or any team, and keeps the privacy note; downloaded file names use `4th-and-knowledge`.

## Q2 Waiting for a sleeping server
- [x] R1111 The page shell and loading screen render without the API; one cookie-free `/health` wake-up request per session starts with the app.
- [x] R1112 A full-screen loading screen appears only after about 1.5 s without an answer: original football animation, field-line progress bar, name, rotating tips, step list, elapsed-time hint, and honest wake-up text after about 5 s.
- [x] R1113 Retries with backoff up to about 90 s, then a friendly error with "Try again"; never a blank page, raw error or wordless spinner.
- [x] R1114 Reduced motion, 360 px, dark and light, `role="status"` with polite announcements.
- [x] R1115 Skeletons for the hub and lists, with measured layout shift.

## Q3 Keep-alive
- [x] R1121 `/health` returns ok, app version and migration head, runs one read-only `SELECT 1`, leaks nothing and is not blocked by request limits for normal pinging.
- [x] R1122 `keepalive.yml` requests the `KEEPALIVE_URLS` every 10 minutes with a timeout and no secrets, and says it does nothing when the variable is unset.
- [x] R1123 DEPLOY-STEPS states how to set the variable and the limits honestly.

## Q4 Roll Call
- [x] R1131 The clock is 300 s from one server constant, stored on each attempt; a running attempt keeps its old limit; speed bonus rescaled, best score and rewards unchanged.
- [x] R1132 Server-decided timing help: clock ring and bar, last-30 s pulse, last-10 s heartbeat, time checks at 2:00, 1:00, 0:30; no pause.
- [x] R1133 Every 5th correct answer in a row adds 10 s, at most 60 s per attempt, decided and recorded by the server.
- [x] R1134 One hint per attempt (first letter and position of one missing slot) for a configured point cost.
- [x] R1135 Scoreboard look: flipping slots with headshot or silhouette, combo meter, rolling score, low-time glow, full-list celebration, reveal with headshots, share card, highlighted leaderboard row; gentle wrong-guess shake.
- [x] R1136 Keyboard-only play, input never covered by the mobile keyboard, 16 px inputs, reduced motion, mute, 360 px.
- [x] R1137 Earlier Roll Call rules (R1041-R1050) still hold.

## Q5 Headshots only
- [x] R1141 One function picks every picture: the nflverse headshot or the silhouette; the Wikimedia fallback and its credits are removed.
- [x] R1142 Ingestion loads no portraits and removes the old portrait links; docs/image-sources.md reports the single source, coverage and players without a headshot.

## Q6 Phones
- [x] R1151 iOS Safari and Android Chrome fixes: safe areas, `dvh`, no focus zoom, 44 px targets, sound unlock, haptics where supported, proxied sign-in cookie, overscroll, back button, both orientations.
- [x] R1152 iPhone-sized WebKit and Android-sized Chromium touch projects run sign-up, daily Roll Call, a pack, a battle and the loading screen.
- [x] R1153 docs/phone-check.md has at most 15 real-device checks and says real devices were not tested by the build.

## Q7 Performance
- [x] R1161 First paint, largest paint, layout shift, bytes and requests for home, Play, Roll Call and a pack opening are measured before and after in docs/performance.md.
- [x] R1162 The worst offenders are fixed and CI enforces budgets.

## Q8 Ready to share
- [x] R1171 Title, description, generated `og:image`, `twitter:card` and canonical metadata.
- [x] R1172 README top section and docs/LAUNCH-CHECKLIST.md with a plain draft post; screenshots only with silhouettes.
- [x] R1173 Privacy and safety pass: no stored emails or identifying analytics, friendly 429 and errors, username profanity check, account deletion, visible privacy link.

## Q9 Backup
- [x] R1181 `python -m backup` writes every public table, read-only, to a gzip JSONL file outside the repository, prints row counts, and refuses a path inside the repository.
- [x] R1182 DEPLOY-STEPS documents it, warns about password hashes and says there is no restore tool.

## Q10 Release
- [ ] R1191 Full gate and playthroughs in all five browser projects.
- [ ] R1192 DEPLOY-STEPS section O is complete.
- [ ] R1193 v1.9.0 is released.
