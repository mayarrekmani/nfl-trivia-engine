# Decisions

| # | Decision | Alternative | Reason |
|---|---|---|---|
| D1 | Python 3.14 venv | 3.12 or 3.13 | nflreadpy, pandas, polars, pyarrow, FastAPI, SQLAlchemy and psycopg all install on 3.14 |
| D2 | PostgreSQL through Docker for dev, tests and CI | SQLite locally | Docker is available, and one dialect avoids differences from production |
| D3 | Database on host port 5433 | 5432 | Avoids clashing with an existing local PostgreSQL |
| D4 | Root npm scripts drive both stacks | Make, bash | Works on Windows, macOS and Linux without extra tools |
| D5 | The gate runs independent parts at the same time, and pytest uses xdist | One sequential run | Same checks, shorter wait |
| D6 | The build prompt stays out of the public repo, like the brief | Commit it | It is working instructions, not product documentation |
| D7 | Commits use the GitHub noreply address | Personal address | Git history is public |
| D8 | Team history and season totals come from weekly stat rows | Season-level rows or rosters | Season-level rows keep only a traded player's last team; roster membership is not participation |
| D9 | Default cutoff is the last completed season; the current one is optional and labelled | Always latest | Totals in an unfinished season change every week |
| D10 | `include_postseason` means regular season plus postseason, stated in the rules text | Postseason only | Matches the brief's "included only when requested"; the rows stay separate in the database |
| D11 | Mode 3's player wheel sets a reference player whose real total is the target | A separate player question | All six wheels then form one valid challenge and reuse the Mode 2 engine |
| D12 | Added `/game/reveal`, `/players/search` and `/meta` to the brief's endpoints | Overload existing ones | Ending a round, autocomplete and data provenance need their own calls |
| D13 | The headshot's source URL is visible to the browser during a round | Proxy images | The images are linked, not redistributed; the URL must not contain a name |
| D14 | Tier thresholds and minimum answer counts are in docs/api.md | Percentile only | A percentile alone can leave too few answers |
| D15 | ESLint 9 | ESLint 10 | The plugins in eslint-config-next do not support 10 yet |
| D16 | Reference tests allow 0.02% on career yards and nothing on other counts | Exact yards, or expected failures | nflverse differs from published yardage by 1 to 11 yards; an expected failure would also hide further drift |
| D17 | Sacks stay a category although nflverse can differ by half a sack from published totals (Ware, Peppers) | Drop sacks, or patch values | All nflverse sources agree with each other; no number is edited by hand, and the rules text names the source |
| D18 | The default cutoff needs a Super Bowl with a final score, through `games.game_type` | Latest postseason week | An unfinished postseason must not count as a completed season |
| D19 | Team logo and colour columns stay although the UI shows no logos | Remove them | The brief lists a logo reference, and the API returns the colours |
| D20 | Active means not marked retired and a stat row in the two newest seasons | Source status ACT only | Injured, suspended and unsigned players were shown as retired |
| D21 | A small table of everyday first-name short forms adds aliases | Only names from the source | "Matt Stafford" is not in any source name column; it maps names to names, never to answers |
| D22 | The import checks every headshot link with a HEAD request and drops placeholders (one picture shared by more than 10 links) | Trust status 200, or check in the browser | The NFL host answers 200 with a generic helmet for players without a photo; no image is downloaded or stored |
| D23 | Who's That Player mostly covers players active since 2017 | A second image source | nflverse has no real photo for almost anyone whose last season was 2016 or earlier, and other sources may not be scraped |
| D24 | A name with a suffix matches that exact player first | Ignore suffixes | "Frank Gore Jr." and his father are different players |
| D25 | Rerolling a wheel also redraws the player wheel unless it is locked, and may move other unlocked wheels when nothing else fits | Hold the other five wheels exactly | Held exactly, most rerolls landed on the same value again, because the player fixes the position and limits the rest |
| D26 | Rerolling ends the open round without points and resets the streak, like giving up | Free rerolls | Free rerolls would let a player skip every hard challenge and keep the streak bonus |
| D27 | Repeating a wrong answer in the same round returns the same result at no cost | Count it again | A retry after a lost connection must not use up a second attempt |
| D28 | Browser tests use their own database, ports and build | Share the development ones | Tests never touch real data or a running `npm run dev` |
| D29 | Requests are limited per visitor address, counted in memory | Redis, or a rate-limit package | One API process needs neither; the address header is a setting because visitors can fake `X-Forwarded-For` |
| D30 | Phase 2 uses a branch, a PR and a squash-merge per milestone; nothing is pushed to main directly. Phase 2 decisions are in docs/phase2-decisions.md | Push to main | main deploys to the live site |
| D31 | 2026-12-20: the owner knowingly accepts that the author lines of the squash commits of #23 to #33 on public main show a personal email address. This is an exception to the "no personal data in history" item of the Phase 2 Definition of Done | Rewrite history and force-push | The owner explicitly declined a history rewrite. A scan of all branches, tags and the working tree found no other personal data or secrets |
| D32 | 2026-12-20: PRs are merged with the noreply address given explicitly (command in CLAUDE.md). If GitHub refuses it, the branch is squashed to one commit locally and main is fast-forwarded to it, without force | Plain `gh pr merge --squash` | A plain squash-merge uses the account's primary address while "Keep my email addresses private" is off, and D31 covers only #23 to #33 |
| D33 | Phase 3 decisions are in docs/phase3-decisions.md | One file | Same pattern as D30 |
| D34 | Phase 4 decisions are in docs/phase4-decisions.md | One file | Same pattern as D30 |
| D35 | Phase 5 decisions are in docs/phase5-decisions.md | One file | Same pattern as D30 |
| D36 | NFL Roulette is removed; `NFL_ROULETTE` in `app/nfl/categories.py` restores the server side (R329) | Delete the generator too | Owner asked for removal that can be undone |
| D37 | Phase 6 decisions are in docs/phase6-decisions.md | One file | Same pattern as D30 |
| D38 | Phase 7 decisions are in docs/phase7-decisions.md | One file | Same pattern as D30 |
| D39 | Phase 8 decisions are in docs/phase8-decisions.md and docs/product-decisions.md | One file | Same pattern as D30 |
| D40 | Phase 9 decisions are in docs/phase9-decisions.md and docs/product-decisions.md | One file | Same pattern as D30 |
| D41 | Phase 10 decisions are in docs/phase10-decisions.md and docs/product-decisions.md | One file | Same pattern as D30 |
| D42 | Phase 11 decisions are in docs/phase11-decisions.md and docs/product-decisions.md | One file | Same pattern as D30 |
