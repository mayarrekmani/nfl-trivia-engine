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
