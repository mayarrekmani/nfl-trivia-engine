# SPEC: NFL Trivia Engine v1.0

Every requirement has at least one automated test that names its ID. Tick a box only when that test passes.

## Player identification (Mode 1)
- [ ] R1 Random headshot: a round shows one random player's headshot and no identifying data.
- [ ] R2 Text answers and aliases: full name, nickname, and spelling variants (case, punctuation, suffix, accents) are accepted.
- [ ] R3 Validation by ID: answers resolve through alias records to a stable player ID; names are never identity.
- [ ] R4 Reveal: identity, position, teams, career span and key stats appear only after submission or give-up.
- [ ] R5 Difficulty and no-repeat: difficulty changes the player pool; a player does not recur inside the no-repeat window.
- [ ] R6 Image fallback: a missing or broken headshot shows a fallback and the round stays playable.
- [ ] R7 Active and retired players are both supported and filterable.

## Statistical roulette (Mode 2)
- [ ] R8 Category and threshold: a random eligible category and a threshold drawn from the real distribution.
- [ ] R9 Team constraint: a random team is selected when the rules require one.
- [ ] R10 Answer validation: the statistic and the historical team relationship must both hold.
- [ ] R11 Duplicates: a repeated player is rejected and never scores twice.
- [ ] R12 Round types: unlimited-answer, one-answer and timed rounds; the server enforces the time limit.
- [ ] R13 Round end: accepted answers are shown, with the eligible answers, only after the round ends.

## Random generator (Mode 3)
- [ ] R14 Wheels: team, player, position, season, category and difficulty.
- [ ] R15 Rerolls and range: any wheel can be rerolled; the historical range is configurable.
- [ ] R16 Valid combinations: position-incompatible or empty combinations are never shown; the result is a challenge card.

## Scoring
- [ ] R17 Points, difficulty multipliers and streaks are computed on the server.
- [ ] R18 Optional timer with a time-based bonus.
- [ ] R19 Session history and personal statistics are stored per anonymous session.

## NFL-024: generate statistical landmark
- [ ] R20 Follows the 8-step sequence: category, scope, target, team, verify, regenerate if empty, store, return.
- [ ] R21 At least one eligible answer (and the tier's minimum) is verified before a challenge is returned.
- [ ] R22 Provenance stored: source, release, import timestamp, cutoff, season type, category, validation version, rules.
- [ ] R23 Another challenge can be requested, and recent challenges are not repeated.

## Data quality (brief section 10)
- [ ] R24 Player identity: no duplicate player IDs; aliases resolve to the correct ID.
- [ ] R25 Career totals equal the aggregation of eligible season records and match reference records.
- [ ] R26 Team history follows the documented participation rule.
- [ ] R27 Historical cutoff: no statistic after the cutoff is counted.
- [ ] R28 Data refresh: re-ingesting updates data without duplicating or corrupting history.
- [ ] R29 Postseason is stored separately and counted only when the rules request it.
- [ ] R30 Ingestion runs from one command, keeps raw apart from processed, and records source, release and timestamp.

## API (brief section 7)
- [ ] R31 `GET /players/random` and `GET /players/{id}`.
- [ ] R32 `GET /teams`, `GET /teams/random` and `GET /stats/categories`.
- [ ] R33 `POST /game/session` and `GET /game/session/{id}`.
- [ ] R34 `POST /game/generate` and `POST /game/next`.
- [ ] R35 `POST /game/validate`.
- [ ] R36 `GET /leaderboard` (local, anonymous).
- [ ] R37 No endpoint exposes answers, or the answer count's members, before the reveal stage.

## Non-functional
- [ ] R38 Responsive from 360px to 1920px, keyboard navigable, WCAG AA contrast, reduced motion respected.
- [ ] R39 Loading, empty and error states in every view.
- [ ] R40 Sport-specific rules are separate from shared sessions, scoring and timers.

## Non-goals (v1)
Accounts, authentication, public leaderboards, Career Detective, Grid, awards-based questions, players or
statistics before 1999, blurred or progressive images, other sports, redistributing headshots, cloud deployment.
