# Phase 2 decisions

| # | Decision | Reason |
|---|---|---|
| P-1 | Everything new is off unless the API's `FEATURES` variable names it; `npm run dev` and tests turn all on | A merge deploys before the migration runs, so new code must not touch new tables or columns until you say so |
| P-2 | New player data goes in new tables; only the stat tables gain nullable columns | The API loads whole `players` rows, so a new column there would break the live site before the migration |
| P-3 | The ingest loads only the columns the database has, and creates a schema only in an empty database | The Tuesday refresh runs merged code against the live database; it must keep working and must not migrate it |
| P-4 | The baseline migration skips tables that already exist | `alembic upgrade head` is then the one command for both a new and the live database |
| P-5 | New tables get row level security with no policies | Supabase's public API must not read them; the owner connection is not affected |
| P-6 | Tackles are combined tackles: solo, tackles with assist and assists | Reproduces published totals |
| P-7 | Sample answer counts on the real data, team constraint on (easy to expert): tackles 261, 221, 50, 1; forced fumbles 32, 125, 8, 3. The existing tier minimums apply unchanged | Never-empty sets are enforced by the generator |
| P-8 | Career Detective: 100 points, minus 15 per extra clue and 10 per wrong guess, at least 10, times the difficulty; five guesses; no streak or time bonus | The brief asks for clue and guess penalties; five guesses stops guessing through a position |
| P-9 | The photo clue is blurred in the browser and uses the source image address | Same limit as D13: we link images and do not proxy or alter them, so a determined player can unblur it. It is only sent with the last clue |
| P-10 | Name themes are Colors, Animals, Nature and Jobs. The food theme was dropped | On the real data it cannot fill a lineup (one quarterback, no tight end); month names cannot either |
| P-11 | Dream Team suggestions start at three letters and are in name order | The brief asks for eligible players only; this keeps the list from showing who is valuable |
| P-12 | Picks can be changed until the lineup is scored; no value is shown before then | Showing values early would let a player probe for the best ones |
| P-13 | A lineup is scored as a percentage and adds nothing to the session score or the local leaderboard | The best lineup is shown at the end and a rule can be replayed, so points would be free |
| P-14 | Grid squares need at least 3 players; checked on the real data, typical squares hold 3 to 800 | Fewer makes a square near impossible |
| P-15 | The daily is built on the first request of a New York date and stored; a session can play each round once | No scheduler needed, and everyone gets the same puzzle |
| P-16 | An anonymous visitor can replay the daily by clearing storage | There is no identity to hold them to; the leaderboard (accounts) counts one result per account and day |
| P-17 | The streak counts a day when the three rounds or the daily grid are finished | Either is playing that day |
| P-18 | With the progressive option only, the server fetches the headshot and sends a pixelated JPEG (10, 20, then 40 pixels wide) from a URL that names the challenge, not the player | A browser blur can be undone; this departs from D13 for this option only, and nothing is stored |
| P-19 | A progressive round is worth 100%, 70% or 40% of its points by the sharpness reached | A clearer photo is an easier question |
| P-20 | Accounts are a username and password only, argon2id (19 MiB, 2 passes), sessions stored as token hashes | No email or personal data to keep; so there is no password reset |
| P-21 | Signed-in and account requests go through the website (`/api`), everything else straight to the API | First-party cookies work in Safari; anonymous play keeps its speed |
| P-22 | A game session belongs to the account that started it; anonymous rounds cannot be claimed later | Claiming would let someone learn the answers first and then submit a perfect score |
| P-23 | Boards exist per score mode, Daily and All-time. Free play counts; answers under 2 seconds do not | Asked for per mode; the server scores every answer. Free play can still be farmed with outside lookups, which no web game can prevent |
| P-24 | One daily session and one daily grid per account, shared by its devices | One result per account and day. A second account or anonymous play can still preview the puzzle |
| P-28 | From 768px the mode links have their own header row; Daily is listed after the other modes | Ten links did not fit beside the title, and a mode listed first moved the cards as the page loaded |
| P-27 | An account is credited only the first time it is asked a question; an account's sessions take new rounds only from that account | Otherwise a known question can be drawn again, or a daily replayed without the token |
| P-25 | Dream Team has no board | It adds no score (P-13) |
| P-26 | Ten wrong passwords lock a username for 15 minutes; 10 account requests per minute per visitor | Stops guessing. Someone can lock another name out for a while, which is the accepted cost |
