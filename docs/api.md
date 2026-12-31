# API and game rules

JSON over HTTP, default port 8000. Statistics count from 1999 onward. All validation and scoring is server-side.

## Reference endpoints
- `GET /health` (`status`, app `version`, newest `migration` in the deployed code, not in the database)
- `GET /players/random?position=&status=any|active|retired`: one player's details
- `GET /players/{player_id}`: id, name, position, birth_date, headshot_url, active, first_season, last_season, teams by season, career totals for REG and POST separately
- `GET /players/search?q=`: up to 8 `{player_id, name, position, first_season, last_season}`; at least 2 characters; never a headshot or any hint of eligibility
- `GET /teams`, `GET /teams/random`
- `GET /stats/categories`: key, label, unit, and the position groups each category is valid for
- `GET /meta`: seasons available, default cutoff, data release and import time, position groups, difficulties

## Game endpoints
Settings, used by `/game/session` and as optional overrides in `/game/generate`:

| Field | Values | Default |
|---|---|---|
| mode | `player_identification`, `statistical_roulette` | required |
| difficulty | `easy`, `medium`, `hard`, `expert`, `random` | `medium` |
| round_type | `single`, `unlimited`, `timed` | `single`; always `single` for player_identification unless `timed` |
| time_limit_seconds | 15 to 300 | 60, timed rounds only |
| include_postseason | bool | false |
| season_range | `[start, end]`, 1999 to the latest loaded season | 1999 to the default cutoff |
| randomize_team | bool | true; false means no team constraint |
| player_status | `any`, `active`, `retired` | `any`, player_identification only |

- `POST /game/session`: settings in; `{session_id, settings, stats}` out, 201
- `GET /game/session/{id}`: settings, stats, and history of finished rounds (an unfinished round shows no answers)
- `POST /game/generate`: `{session_id?, ...settings, keep?, avoid?}`; returns a Challenge. Without a session_id it creates a session
- `POST /game/next`: `{session_id}`; next Challenge with the session's settings. Any open round is ended first
- `POST /game/validate`: `{challenge_id, answer}` or `{challenge_id, player_id}`
- `POST /game/reveal`: `{challenge_id}`; ends the round and returns the Reveal. Repeating it returns the same Reveal
- `GET /leaderboard?limit=`: best sessions of everyone who plays on this server, with a score above zero, anonymous

Challenge: `challenge_id, session_id, mode, prompt, rules_text, difficulty, round_type, created_at, starts_at, ends_at, server_now,
attempts_left`, then for stat modes `stat_category, scope (career|season), season, threshold, team, position, reference_player
{player_id, name, value}, eligible_count, season_range, season_cutoff, include_postseason, provenance`, and for player_identification `headshot_url` only.
It never holds an eligible player's ID or name. The reference player is named because that player is excluded from the answers.

Validate returns `{result, message, points, stats, attempts_left, round_over, player?, value?, played_for_team?, reveal?}` where result is
`correct | incorrect | duplicate | unknown_player | expired`. `player` is only the player the user named. `reveal` is present only when round_over.
Reveal: the correct player's details (player_identification), or `accepted`, `eligible` (best 25 by value) and `eligible_count`.

Errors: 404 unknown ID, 409 round already over or `no_valid_combination`, 422 invalid input, 429 too many requests (with `Retry-After` in seconds). Body: `{"detail": "..."}`.

Limits per visitor and clock minute: 60 calls that start a session or round (`/game/session`, `/game/generate`, `/game/next`), and 240 others.

## Rules
- Cutoff: the default is the last season whose Super Bowl has a result. A later season can be chosen; it is labelled in progress.
- `include_postseason` false counts REG only. True counts REG plus POST, and the rules text says so.
- Team constraint: the player has a participation row (docs/data-rules.md) for the team inside the season range and counted season types. It is not tied to when the statistic was earned.
- Career scope sums the season range. Season scope sums one season across teams.
- Categories are offered only for compatible positions: passing for QB; rushing for QB, RB, WR; receiving for RB, WR, TE; sacks for DL, LB; defensive interceptions for DB, LB.
- Threshold: drawn from the tier's percentile band over players with a value above zero in the same scope, then rounded to a friendly number. Easy 25-50, medium 50-75, hard 75-90, expert 90-99.
- Minimum eligible answers: easy 15, medium 8, hard 3, expert 1. If not met, the team or threshold is drawn again; a challenge below the minimum is never returned.
- player_identification tiers rank players with a headshot by their best category percentile within the position group: easy 90+, medium 75-90, hard 50-75, expert 25-50. Three attempts; an unknown name costs none.
- No repeats: a session never repeats its last 50 players or last 20 stat challenges, as far as the pool allows.
- An ambiguous name counts as correct if any player with that alias is eligible and not yet accepted. If the only eligible match was already accepted, it is a duplicate.
- single: one correct answer, or three incorrect, ends the round. unlimited: ends on reveal. timed: the server rejects answers after ends_at, with 1 second of grace.
- starts_at is 4 seconds after creation in timed rounds so the spin does not use up time. ends_at is starts_at plus the limit.

## Scoring (sport-neutral)
- Correct: 100 points, times 1, 1.5, 2 or 3 for easy, medium, hard, expert.
- Streak: plus 10% for each earlier correct answer in a row, up to plus 50%.
- Timer bonus: up to plus 50%, in proportion to the time left.
- Points are rounded to a whole number. Duplicates and unknown names score nothing and leave the streak alone.
- An incorrect answer, or a round ended with no correct answer, resets the streak.

## Clarifications
- `season_cutoff` always equals the end of the season range, including when that season is in progress.
- `team` is an object: `{team_id, name, nickname, color, color2}`, or null without a team constraint.
- `keep` keys: `team` (team_id), `position`, `season`, `category`, `difficulty`, `player` (player_id of the reference player). A kept player must fit the other wheels, otherwise 409.
- Provenance holds `source, source_release, source_updated_at, imported_at, season_cutoff, season_type (REG or REG+POST), stat_category, validation_version, rules`. `rules` is the full rule set used to judge answers, without any eligible player.
- The streak and timer bonuses add together: `round(100 * multiplier * (1 + streak_bonus + timer_bonus))`.
- `expired` ends the round: `round_over` is true and the reveal is included.
- `/game/session`, `/game/generate` and `/game/next` return 201.
- `round_type: unlimited` with player_identification becomes `single`; the returned settings show it.
- Session history lists every round; an open one has `status: "open"` and no answers.

## Response fields
Exact keys, from the Pydantic models in `backend/app/api/schemas.py`. `?` means the key is always present and may be null.
- Settings: `mode, difficulty, round_type, time_limit_seconds, include_postseason, season_range [start, end], randomize_team, player_status`.
- Stats: `score, streak, best_streak, correct, attempts`.
- Session (`POST /game/session`): `session_id, settings, stats`. `GET /game/session/{id}` adds `history`.
- History round: `challenge_id, mode, prompt, difficulty, created_at, status (open|finished), points, answers`. `answers` is empty while open; each is `{submitted, result, points}`.
- Challenge `team`: `team_id, name, nickname?, color?, color2?`. `GET /teams` and `/teams/random` add `logo_url?`.
- Challenge: the keys listed under Game endpoints, with `reference_player {player_id, name, value}`, `team` as above, `season_range [start, end]`, and `provenance` (see Clarifications). Keys that do not apply to the mode are null.
- Player details (`GET /players/{id}`, `/players/random`, and `reveal.player`): `player_id, name, position, birth_date, headshot_url, active, first_season, last_season, teams [{season, season_type, team_id, games}], career {REG: {...}, POST: {...}}`. A career block holds `games` (games with a recorded stat, not games played), `passing_interceptions`, passing_yards, passing_tds, rushing_yards, rushing_tds, receptions, receiving_yards, receiving_tds, def_sacks, def_interceptions` (plus def_tackles and def_fumbles_forced with the `defense` feature), or is empty when the player has no rows of that type.
- Search hit: `player_id, name, position, first_season, last_season`.
- Validate: `result, message, points, stats, attempts_left?, round_over, player? {player_id, name, position}, value?, played_for_team?, reveal?`.
- Reveal: `player?` (player details, player identification), or `accepted [{player_id, name, value, points}]`, `eligible [{player_id, name, value}]`, `eligible_count` (statistical modes). Unused keys are null.
- Leaderboard entry: `rank, mode, score, best_streak, correct, attempts, created_at`.
- Category: `key, label, unit, position_groups`. Meta: `seasons, default_cutoff, data_release, imported_at, position_groups, difficulties`.

## Input rules
- `keep` accepts only `team, position, season (integer), category, difficulty, player`; other keys or types give 422. An unknown team, position, category or player, a season outside the range or the data, or a kept player outside the difficulty's band gives 409 `no_valid_combination` at once. With `difficulty: random` a kept player gets a tier it fits.
- Text with NUL or lone surrogates, or over 100 characters, gives 422. A 422 body is `{"detail": "<field>: <message>; ..."}` and never repeats the input.
- `avoid` has the same keys and validation as `keep`; the new challenge never uses those values (`{"keep": {"team": "PIT", "season": 2012}, "avoid": {"position": "WR"}}` rerolls the position). It applies to statistical_roulette (position has no effect there), and `difficulty` only when the setting is `random`. The same key with the same value in `keep` and `avoid` gives 422. If nothing fits: 409 `no_valid_combination`, and the open round stays open. Candidates are filtered before drawing.
- Prompts and rules text write "the" before team names.
- An answer is matched by its exact normalised name first; the form without a suffix (Jr., III) is tried only when nobody has the exact one.
- Retrying an answer: if the same resolved player was already submitted in this round and judged `incorrect`, the same result comes back without using another attempt, scoring, or changing the streak or stored answers (a lost response can be retried safely). A player already judged `correct` stays `duplicate`.
- One time limit (1.5 s) covers the whole generate request, not each difficulty tier.

## Career Detective (feature `detective`)
- `POST /detective/start {difficulty?, session_id?}`: 201 challenge with `clues` holding the first clue only.
- `POST /detective/clue {challenge_id}`: `{clues, total}` with one more clue; 409 when the round is over or all are out.
- Guess with `/game/validate` (five wrong guesses end the round); give up with `/game/reveal`.

## Dream Team (feature `dreamteam`)
- `GET /dreamteam/options`: `{themes}`.
- `POST /dreamteam/start {constraint, theme?, timed?, session_id?}`: 201 with `challenge_id, constraint, slots, picks`; 409 when nothing can be filled.
- `GET /dreamteam/search?challenge_id&slot&q` (3+ characters): eligible players for the slot, in name order.
- `POST /dreamteam/pick {challenge_id, slot, player_id | answer}`: `{ok, reason, picks}`.
- `POST /dreamteam/finish {challenge_id}`: `{percent, points, lineup, optimal}`; repeatable.

## Grid (feature `grid`)
- `POST /grid/start {session_id?}`: 201 grid with `rows, cols, cells, guesses_left`.
- `POST /grid/guess {challenge_id, row, col, player_id | answer}`: the grid plus `result` (correct, incorrect, rejected) and `message`.
- `POST /grid/finish {challenge_id}`: ends the round; empty squares list up to three players who fit.

## Daily and sharing (feature `daily`; the rounds also need `detective`, the grid `grid`)
- `POST /daily/state {session_id?}`: `{date, seconds_to_next, run, stats, streak, prizes: [{id, day, rank}]}`. `run` is
  null before the first step. (`rounds` is always empty, for pages from before v1.5.0.)
- `POST /daily/run {session_id?}`: the Ultimate Run's open step, or the next one:
  `{session_id, step, lives, score, correct, marks, over, counts, challenge}`. `challenge` is null when the lives are gone.
- A prize is opened with `POST /packs/open/{id}`.
- `POST /grid/start {daily: true, session_id?}`: today's shared grid.
- `POST /daily/share {session_id, kind: daily|grid}`: `{id, mode, day, score, total}`, computed from stored rounds; 409 until the run or grid is over.
- `GET /share/{id}`: the same five fields.

## Retired
NFL Roulette (`random_generator`): `/game/session`, `/game/generate` and `/game/next` answer 422 `this mode has been retired` (`NFL_ROULETTE` in `app/nfl/categories.py`). Its stored rounds and leaderboard stay readable.

## Accounts and leaderboard (feature `accounts`)
The website calls these through its own `/api/...` route, so the `sid` cookie (httpOnly, Secure, SameSite=Lax, 30 days) is first-party. Sign-up and log-in need the header `x-requested-with: nfl-trivia`; every other change needs `x-csrf-token` from the profile.
- `POST /account/signup`, `POST /account/login` `{username, password}`: the profile `{username, csrf, streak, standings}`.
- `GET /account/me`; `POST /account/logout`.
- `POST /account/password {password, new_password}`: ends every other session.
- `POST /account/delete {password}`: removes the account, its sessions, rounds, answers and scores.
- `GET /boards?mode=&period=daily|all`: `{entries: [{rank, username, score}], you}`, the top 100 and your own row. Modes: daily, grid, player_identification, statistical_roulette, random_generator, career_detective.
- Game sessions started with a valid cookie and token count for that account; others stay anonymous.
- There is no password reset: no email is kept.

## Endless (feature `endless`)
`POST /endless/next {session_id?}` ends any open step (losing it) and returns the next one with `lives`, `score`,
`streak` and `multiplier`; `challenge` is null at zero lives. `POST /endless/state {session_id}` returns the same
without a step. Steps are answered with `/game/validate` and `/game/reveal` (and `/detective/clue`). Their `mode` is
one of the round kinds or `grid_cell`. `/boards?mode=endless` ranks each account's best single run.

## Avatar (features `arcade` and `avatar`)
`GET /avatar` returns the look, level, the level each part needs (null: by achievement) and the chosen team's name (`favorite_team`). In the look, `number` is a string (`"00"`, `"0"` to `"99"`), `team` is a team ID or `""`, and `jersey` -1 means the team color.
`POST /avatar` saves a look; locked parts and refused nicknames are 422.

## Achievements and quests (features `arcade` and `quests`)
Claims return the achievements and quests just finished; the progress snapshot lists current quests.

`GET /progress/lineups` (flag `arcade`, header `x-player` or a sign-in): your five best rewarded Dream Team rounds, `[{percent, grade, day, players}]`, for the Hall of Fame.
`GET /quests/trophies` returns every achievement; unearned secrets are masked.

## Player cards (features `arcade` and `cards`)
Claims return cards for players named for the first time. `GET /cards` returns the collection (newest first) with
completion by position group and team. Only already named players are ever listed.

## Connections (feature `connections`)
`POST /connections/start {session_id?, difficulty?, daily?}` returns four players and four options. Answer with
`/game/validate`, sending the option text as `answer`; one guess. The reveal carries `connection`.

## Milestones (feature `challenges2`)
There is no endpoint of their own: about one Statistical Roulette round in four (`MILESTONE_CHANCE`) from
`/game/generate` or `/game/next` asks for a player who reached a season total in any one season (`mode: "milestone"`).
Only with one answer, regular season and the full season range. A line nobody reached is never asked.

## Preparing the next round
`/game/generate`, `/detective/start` and `/connections/start` accept `ahead: true`: the server makes the next round
and answers 204 with nothing about it. The same request without `ahead` hands it out and starts its clock then.

## Sticker album (v1.3.1)
`POST /ultimate/collection` also returns `pages: [{key, title, series, slots: [{no, card_id, display_name, position}]}]` (every catalogue card) and `rewards.pages`, the titles of pages finished and paid on this call (5 coins a slot, once).

## Season mode (feature `season`, needs `ultimate` and `packs`)
`GET /season` returns the current season, its schedule, the squad's power and the daily caps, and creates nothing.
`POST /season/start`, `/season/game` (kick off the next game: the opponent and lineups are fixed here),
`/season/question` (the one clutch question of a close game, answered like any round), `/season/play {season, game}`,
`/season/sim {season, game}` (from that game to the end, stopping once before the playoffs) and `/season/abandon`. `play` is safe to repeat: it returns the stored result and pays nothing again.
The client never sends a result, score, seed or card power.

## Card battles (feature `battles`, needs `ultimate`, `packs` and `squad`)
`GET /battles` returns the campaign (`stages`, `cleared` stars, `next`, `bosses`), the open or last `battle`, the
five-card `hand`, the daily caps, and `online` (null without the `pvp` flag): `signed_in`, `trophies`, `week`, `all`.
Every POST answers with the same shape:

- `/battles/hand {cards}`: save five owned cards, one per player (422 otherwise).
- `/battles/start {stage}`: a campaign stage. 409 while another battle is open.
- `/battles/match`: an online or practice opponent.
- `/battles/lock {battle, round, card}`: play one round. Repeating a played round changes nothing.
- `/battles/forfeit {battle}`: give up.

A battle shows the player's hand, the announced `stat`, the score and the played `rounds`. An opponent card appears only
in its round, after the player's lock. Seeds never leave the server.

## Squad auto-fill (feature `squad`)
`POST /squad/auto` saves the strongest lineup the player's cards allow.

## Lineup pictures and double spin (v1.5.0)
Every pick in a Dream Team lineup carries `picture` (a Commons photo with `credit` and `credit_url`, else the headshot)
and `card_id` (the player's best catalogue card, or null). `POST /dreamteam/spin/start` accepts `double: true` (ignored
for today's draft): each spin also returns `slot` and `slot_wheel`, and `/dreamteam/spin/pick` answers 409 for any other slot.

Grid (v1.5.0): each header carries `value`, `color` and `color2` (team and college crests are drawn by the browser);
a filled cell carries `picture`, `credit` and `credit_url`.
Collection (v1.5.0): each owned card also carries `picture`, `credit` and `credit_url`.

## Roll Call (flag `rollcall`)
The browser sends names; the list and the clock stay on the server. Anonymous players send `X-Player`.

| Call | Body | Returns |
|---|---|---|
| `GET /rollcall` | | today's title, size, seconds, `status` (new, running, done), the attempt if any, the 30 practice days |
| `POST /rollcall/start` | `{day?}` | the attempt; an open one is returned as it stands. A past `day` is practice |
| `POST /rollcall/guess` | `{attempt, text}` or `{attempt, player_id}` | `result` (correct, repeat, wrong, choose, vague), `choices`, the attempt; 409 after time |
| `POST /rollcall/hint` | `{attempt}` | the attempt with `letter` on one missing slot; 409 on a second hint or after time |
| `POST /rollcall/finish` | `{attempt}` | the attempt with the full list, `rule` and `source` |
| `GET /rollcall/board` | | `today` and `all` top tens (accounts only) |

Until the attempt ends a slot carries only its hint; names appear as they are found.
