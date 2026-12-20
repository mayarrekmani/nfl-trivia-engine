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
- [x] R12 Round types: unlimited-answer, one-answer and timed rounds; the server enforces the time limit. Tests: `test_regressions.py`, `test_validate_stat.py`, `roulette.spec.ts`, `wheels.spec.ts`, `who.spec.ts`.
- [x] R13 Round end: accepted answers are shown, with the eligible answers, only after the round ends. Tests: `test_validate_stat.py`.

## Random generator (Mode 3)
- [x] R14 Wheels: team, player, position, season, category and difficulty. Tests: `test_generate.py`, `wheels.spec.ts`.
- [x] R15 Rerolls and range: any wheel can be rerolled; the historical range is configurable. Tests: `test_generate.py`, `test_regressions.py`, `wheels.spec.ts`.
- [x] R16 Valid combinations: position-incompatible or empty combinations are never shown; the result is a challenge card. Tests: `test_generate.py`, `test_regressions.py`, `wheels.spec.ts`.

## Scoring
- [x] R17 Points, difficulty multipliers and streaks are computed on the server. Tests: `test_validate_stat.py`, `test_scoring.py`, `roulette.spec.ts`, `wheels.spec.ts`, `who.spec.ts`.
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
- [x] R37 No endpoint exposes answers, or the answer count's members, before the reveal stage. Tests: `test_leak.py`, `roulette.spec.ts`, `wheels.spec.ts`, `who.spec.ts`.

## Non-functional
- [x] R38 Responsive from 360px to 1920px, keyboard navigable, WCAG AA contrast, reduced motion respected. Tests: `a11y.spec.ts`, `roulette.spec.ts`, `wheels.spec.ts`, `who.spec.ts`.
- [x] R39 Loading, empty and error states in every view. Tests: `roulette.spec.ts`, `wheels.spec.ts`, `who.spec.ts`.
- [x] R40 Sport-specific rules are separate from shared sessions, scoring and timers. Tests: `test_schema.py`, `test_scoring.py`.

## Non-goals (v1)
Accounts, authentication, public leaderboards, Career Detective, Grid, awards-based questions, players or
statistics before 1999, blurred or progressive images, other sports, redistributing headshots, cloud deployment.
