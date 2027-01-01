# 4th & Knowledge

A free, fan-made football trivia and card game that builds every question from real NFL statistics: name players,
fill grids, collect cards and play them against each other, with the server checking every answer.

**[Play it](https://nfl-trivia-engine.vercel.app)** (the free server sleeps when idle, so a first visit can take up to a minute)

Not affiliated with or endorsed by the NFL or any team. The repository keeps its first name, nfl-trivia-engine.

## Features
- Eight trivia modes, a daily run and a daily timed Roll Call, with leaderboards.
- Collectible cards rated by one published formula, a squad builder, a season mode and card battles.
- Optional accounts with no email address; play works without one.
- Works on phones and by keyboard, with reduced motion, mute, light and dark themes.

## Tech stack
Next.js, React and TypeScript; Python 3.14, FastAPI, Pydantic and SQLAlchemy; PostgreSQL; Pandas and nflreadpy for
ingestion; Pytest and Playwright. Hosted on Vercel, Render and Supabase.

## How it was built
Built with Claude Code in numbered phases. Each phase starts from written requirements ([SPEC.md](SPEC.md)), each
milestone writes tests first, passes lint, type checks, backend tests and browser tests in CI, gets a separate review
pass and merges through a pull request. Choices are logged in [DECISIONS.md](DECISIONS.md) and docs/.

## Data and photos
Statistics come from [nflverse](https://github.com/nflverse). The only player photos are the headshot links in that data,
loaded by your browser and never stored here; a player without one gets a drawn silhouette
([docs/image-sources.md](docs/image-sources.md)). Crests, card art and the link preview are drawn in code. What the game
stores about you is on its Privacy page. Limits are listed [below](#known-limitations).

## The modes

- **Who's that player?** You see a headshot and name the player. Three attempts. Difficulty changes how well known the players are.
- **Statistical Roulette.** You get a statistic, a threshold and often a team, for example "Name a player with 4,000+ career passing yards who played for the Steelers." Any player who fits is a correct answer. A repeated player does not score twice. Some rounds ask for a single-season mark instead.

- **Career Detective.** Clues about one career arrive one at a time; fewer clues score more. The photo comes last.
- **Dream Team Builder.** Fill an eight-slot lineup under one rule (a random team, a season, a name theme) and compare it with the best possible one.
- **Grid.** Nine squares, nine guesses: name a player who meets both the row and the column. Rarer picks score more.
- **Daily Challenge.** An Ultimate Run (hard, three lives, no end) and one grid, the same for everyone each Toronto day, with a leaderboard, a prize pack for the top three, a streak and a spoiler-free result you can share.

- **Endless.** Practice: three lives, mixed questions and rising difficulty.
- **Connections.** Four players, four possible links, one of them true for all four.
- **Dream Team spin draft.** A wheel sets the rule for each of the eight picks.

## v1.9.0: ready to share
- The name 4th & Knowledge, a loading screen for the sleeping server, and a keep-alive workflow.
- Roll Call runs five minutes, with a streak time bonus and one hint.
- Headshots are the only photos. Phone and Safari fixes, a lighter first visit, link previews, a privacy page.
- A backup command that needs no Docker (`python -m backup`).

## v1.8.0: Roll Call and polish

- **Roll Call.** A new daily game: name everyone on a list in 5 minutes, with extra seconds for a streak and one hint. The server keeps the list and the clock, one ranked try a day, a leaderboard, and unranked practice with past lists. Lists come from nflverse data and Wikipedia's All-Pro pages ([docs/data-sources.md](docs/data-sources.md)).
- **Pictures.** The headshot first, else a checked free portrait with its credit, else a silhouette.
- **Buttons.** Every in-app link is a button.
- **Battles** use the same squad builder as Season, with **Generate my best lineup**.
- **Double spin** spins both wheels with one press.

## v1.7.0: play, collect, compete

- **Play** goes straight into an Endless run and resumes it; a run ends with a summary, retries survive a lost connection, and a question can be reported.
- **Rewards.** A pack you paid for can always be opened after a lost reply; the collection sorts and filters by team.
- **Progression.** Level rewards wait to be claimed, the day resets at midnight Toronto time with a countdown, and ties on the daily board are broken by written rules.
- **Battles.** Each round you call one of two stats before both sides commit a card, and every battle is kept in a recent list.

Results and what was not measured: [docs/phase9-results.md](docs/phase9-results.md).

## v1.6.0: one game, not a set of pages

A home hub with one Play button and your level, coins, daily run and packs in view; clear verdicts and round summaries; pack reveals that mark what is new; daily goals and personal bests; battle and season recaps; a guided first session. No new modes. What improved and what did not: [docs/phase8-results.md](docs/phase8-results.md).


## v1.5.0: card battles, a squad builder and the Ultimate Run

- **Card battles.** Five cards a side, five rounds. You call one of two stats, both sides lock a card in secret, and the higher number takes the round. A 30-stage campaign, and online battles against other players' saved hands with a trophy ladder.
- **Season mode.** Build your squad by dragging cards onto the field, then play or sim a 17-game season and the playoffs. The server decides every game from card stats; close games offer one question that can tilt them.
- **Ultimate Run.** The daily: Hard questions, three lives, no end, the same for everyone. The day's top three win an Ultimate pack.
- **Cards** now carry five stats (strength, speed, skill, defense, clutch) computed from real statistics.
- Rewards are only coins, XP, training points, trophies and unopened packs, decided by the server. No money, and a loss costs nothing. Rules: [docs/game-design.md](docs/game-design.md). The flags are `season`, `battles` and `pvp`.


These pictures were taken with a made-up test league.

## v1.3.1: fixes from playing the live site

Pack buying works, giving up pays nothing for unfinished work, cards come only from packs (naming a player you own pays bonus XP), ratings were recalibrated and the missing stars added, Dream Team spins a real prize wheel, the cards were redesigned, and the Collection is a sticker album. NFL Roulette and the photo blur are gone.

## Difficulty and Ultimate Team (v1.3.0)

- **Difficulty.** Easy, Medium, Hard. Easy only uses well-known players (a documented fame score from our own stats and Wikimedia page views, [docs/fame-tiers.md](docs/fame-tiers.md)) and gives four name choices in Who's that player? Medium and Hard add the less famous.
- **Ultimate Team.** Collectible cards rated 0 to 99 by one published formula from real stats (custom rating v3, [docs/game-design.md](docs/game-design.md)). Each card has a back with a history written from our own data. Cards come only from packs: a free Starter pack of five waits for you, finished rounds pay coins, pack odds are shown first, naming a player whose card you own pays bonus XP, turn extra copies into training points for three capped upgrades, and fill an eight-slot squad (QB, 2 WR, 2 RB, TE, FLEX, DEF) on the Season page, with a weighted overall and a share image drawn in code. Your collection is a sticker album with numbered slots and a coin reward for each finished page.
- No real money, no trading, no auctions. No EA, Madden or league art or ratings: ratings are our own and the card art is drawn in code. Headshots are linked from the NFL's host, never stored here.

The new parts are behind the flags `difficulty`, `ultimate`, `packs` and `squad`.

## The arcade

XP, levels and streaks computed on the server, a mascot you dress with parts you unlock, achievements and daily quests, and a Hall of Fame with your records. No loot boxes, no paid items; cosmetics never change a score.

The statistics include tackles, forced fumbles and PPR fantasy points. Sounds are synthesized in the browser and can be muted.

Accounts are optional: a username and password, no email. They put your scores on the Daily and All-time leaderboards and keep your streak across devices. There is no password reset.

The modes after the first three are switched on by the `FEATURES` setting ([docs/DEPLOY-STEPS.md](docs/DEPLOY-STEPS.md)).

Rounds can have one answer, unlimited answers or a time limit. Points, streaks and the timer bonus are computed on the server.

## Screenshots
Made from an invented test league, so there are no real players or photos.

| Home | Who's that player? | Roll Call |
|---|---|---|
| ![Home](docs/screenshots/home.png) | ![Who's that player?](docs/screenshots/who.png) | ![Roll Call](docs/screenshots/rollcall.png) |

| Pack opening | Season | Card battles |
|---|---|---|
| ![Pack opening](docs/screenshots/pack.png) | ![Season](docs/screenshots/season.png) | ![Card battles](docs/screenshots/battles.png) |

## Prerequisites

- Python 3.14
- Node.js (CI uses 24) with npm
- Docker, for the local PostgreSQL 17 database

## Quick start

From the repository root, on Windows, macOS or Linux:

```
npm run setup
npm run ingest
npm run dev
```

Then open http://localhost:3000. The API runs on http://localhost:8000.

`npm run setup` creates the Python virtual environment, installs the Python and Node packages and the Playwright browser, and starts the database on port 5433. `npm run ingest` downloads the nflverse data and loads it. The first ingest needs network access and takes a few minutes. Use `npm run ingest -- --offline` to reuse the files already in `data/raw`.

## How the data and answers work

All data comes from [nflverse](https://github.com/nflverse), through `nflreadpy`. Statistics start in 1999.

- **Participation rule.** A player played for a team in a season when at least one weekly stat row exists for that player, team and season. Rosters, contracts and practice squads do not count. A traded player counts for every team they played for.
- **Cutoff.** Nothing after the cutoff season is counted. The default cutoff is the last season whose Super Bowl has a result, because totals in a season in progress change every week. You can choose the season in progress, and it is labelled.
- **Postseason.** Regular season and postseason are stored in separate rows. A challenge counts the regular season only, unless its rules text says regular season plus postseason.
- **Provenance.** Each challenge stores the source, the data release, the import time, the cutoff, the season type, the category and the full rule set used to judge answers.
- **Answer checking.** The server looks up the submitted name in an alias table (spelling, accents, punctuation, suffixes, everyday short forms such as "Matt"). The name resolves to a player ID, and the ID is checked against the statistic and the team history.
- **Why answers never reach the browser early.** A challenge holds no eligible player's ID, name or photo, only the rules. The reference player is named because that player is excluded. The list of correct answers is sent only after the round ends. The headshot link in Mode 1 contains no name. The search box returns names only, with no hint of eligibility.

More detail: [docs/data-rules.md](docs/data-rules.md), [docs/data-sources.md](docs/data-sources.md), [docs/api.md](docs/api.md) and [DECISIONS.md](DECISIONS.md).

## What is counted

The game keeps one total per event per day (rewards shown, battles and seasons started and finished, squads saved) and nothing about who: no third-party analytics, no tracking cookie, no IP address. From `backend/`, `python -m report [days]` (with `DATABASE_URL` set) prints those totals together with first rounds, D1 and D7 returns, coins earned and spent and packs bought and opened, computed from the game's own rows. Only totals are printed. A five-player playtest script is in [docs/PLAYTEST.md](docs/PLAYTEST.md).

## Scoring

A correct answer scores 100 points times the difficulty multiplier: 1 for easy, 1.5 for medium, 2 for hard, 3 for expert. A streak adds 10% for each earlier correct answer in a row, up to 50%. The timer bonus adds up to 50% in proportion to the time left. Points are rounded to a whole number. Duplicates and unknown names score nothing and keep the streak. A wrong answer resets it.

## Configuration

Defaults work locally. Copy `.env.example` to `.env` only to override them.

| Variable | Default | Used by |
|---|---|---|
| `DATABASE_URL` | `postgresql+psycopg://trivia:trivia@localhost:5433/trivia` | API, ingest, tests |
| `CORS_ORIGINS` | `http://localhost:3000` | API (comma-separated list) |
| `FEATURES` | empty (`npm run dev` and the tests use `everything`) | API: comma-separated list of the newer modes |
| `PROXY_SECRET` | empty | API and website server: lets signed-in requests be limited per visitor |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | frontend, read at build time |

## Testing

- `npm run check` runs the full gate: lint, type check, backend tests with coverage and the production build together, then the end-to-end tests.
- `npm run lint`, `npm run typecheck`, `npm run test`, `npm run build` and `npm run e2e` run one part each.

Backend tests need the database from `npm run setup`. Each test worker uses its own database. GitHub Actions runs the same checks (`.github/workflows/ci.yml`).

## Project structure

```
backend/app/      FastAPI app
  engine/         sport-neutral sessions, scoring, timers
  nfl/            NFL rules, names, categories
  accounts/       accounts, sessions, leaderboards
backend/ingest/   download, transform and load (never imported by the API)
backend/tests/    pytest, named after requirement IDs
frontend/         Next.js app and Playwright tests
scripts/run.mjs   task runner behind the npm scripts
docs/             API, data rules, data sources, design, deployment
data/             raw and processed downloads (git-ignored)
```

## Deployment

A personal prototype with basic rate limiting, live at https://nfl-trivia-engine.vercel.app. The website runs on Vercel, the API on Render and the database on Supabase. See [docs/deployment.md](docs/deployment.md).

## Data source and headshots

Statistics and player data come from nflverse. The All-Pro lists and page views come from Wikipedia and Wikimedia through their public APIs; no other site is read.

Headshots are linked from the URLs in the nflverse data. They are never downloaded, stored or redistributed by this project. The images belong to their owners. Check their terms before any public use, and remove the headshots if the owner objects. This project is unofficial and has no NFL affiliation.

## Known limitations

- Only 1999 onward is covered.
- No awards questions: there is no openly licensed awards source.
- Leaderboards cannot stop players from looking answers up, or from using a second account.
- Totals can differ slightly from published records: up to 11 career yards and half a sack.
- The data source has real photos for few players whose last season was 2016 or earlier, so Who's that player? mostly covers recent players.
- Real phones were not tested by the build (docs/phone-check.md).
- 425 of the 538 cards have a headshot (see docs/image-sources.md); the others show a silhouette. K, P and OL have no cards because the data holds no stats for them.
- Ratings are our own formula, not any video game's, so they will not match them.
- Nicknames the source does not hold, such as Hollywood Brown, are not accepted.

## License

MIT. See [LICENSE](LICENSE).
