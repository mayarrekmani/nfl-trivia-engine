# Phase 3 decisions

| # | Decision | Instead of | Why |
|---|---|---|---|
| A1 | Anonymous progress is a server row; the browser keeps only its secret ID | A progress blob in localStorage | XP cannot be edited, replayed or forked in the browser, and no signing secret is needed |
| A2 | XP is claimed per finished round through `POST /progress/claim` | Adding XP to every mode's response | One idempotent path for all modes; the client sends only the round ID |
| A3 | A player could leave a lost round unclaimed to keep the XP streak | Settling inside every round-ending endpoint | The streak only multiplies XP (at most x2, under daily caps); no ranked board uses it |
| A5 | `FEATURES=all` keeps meaning the v1.1.0 features; `everything` is for development and tests | `all` covering new flags | The live site is set to `all`, so new flags would switch on before their tables exist |
| A6 | Replaying a known lineup or daily round can still earn XP, up to the daily cap per mode | Remembering every seen puzzle | XP is cosmetic and capped; ranked boards already count only one attempt |
| A4 | Signing up imports this browser's progress automatically | A separate import button | It can happen only once, and a new account has nothing to conflict with |
| A7 | Endless steps have no timer, and a reload starts a new run | A per-step countdown and resume | Lives already bound a run; outside lookups are a known limit of every board |
| A8 | Endless lives are counted from the stored rounds | A lives counter | Nothing to tamper with or drift |
| A9 | The avatar is stored in the existing progress row | A new table | No migration, and sign-up import and account deletion already cover it |
| A10 | Share images carry no avatar | Storing an owner with each share | Shares are anonymous on purpose |
| A11 | Achievements and quests live in the progress row; counters grow from paid rounds | New tables | No migration; same import and deletion paths as XP |
| A12 | Rarity appears only once 20 players have played | Showing it from the first player | A percentage of three people says nothing |
| A13 | A card is any player named in a paid round, read from the stored answers | A cards table | No migration and nothing to drift; importing moves the paid rounds, so cards follow a sign-up, and so does the XP already counted against today's caps |
| A14 | Rarity ranks within a position group | One ranking across all players | Yards and sacks do not compare |
| A15 | The Daily gets Connections as its own puzzle of the day, like the grid | A fourth daily round | Stored days, the streak rule and share cards stay as they are |
| A16 | Connections uses team, college, draft class, draft status, position and career milestones | Also "same position at the same time" | The position criterion covers what the data can prove |
| A17 | Blocked: single-game milestones | Loading weekly rows into a new table | Ingest reads weekly rows but stores season totals only; a game table needs a migration and a production re-load |
| A18 | Blocked: franchise records and Super Bowl participation | Faking them from partial data | Data starts in 1999 and has no roster per game |
| A19 | Milestones is its own page and an Endless step, regular season only, three attempts | New options inside NFL Roulette | One plain question, no wheels to set |

Milestone answer counts on the loaded data (easy / medium / hard / expert): passing yards 82/56/30/8, passing TDs
68/42/26/11, rushing yards 153/71/38/12, rushing TDs 175/109/79/24, receptions 199/120/74/14, receiving yards
207/101/31/12, receiving TDs 230/111/49/16, sacks 316/199/46/17, interceptions 246/136/39/20.
| A20 | The Hall of Fame is behind `arcade`; each part shows only when its own flag is on | A separate flag | It only reads what the other features already store |
| A21 | Starting a round focuses the answer box without scrolling | Scrolling to the box | Scrolling cut the photo or the reels off; typing brings the box and its suggestions into view |
