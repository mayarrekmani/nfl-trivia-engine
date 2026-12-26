# Data sources

Everything comes from nflverse through `nflreadpy` 0.1.5. Nothing is scraped from Pro Football Reference, ESPN or NFL.com, and the pipeline must never be changed to do so.

| Dataset | nflverse release tag | Coverage | Update cadence | Used for |
|---|---|---|---|---|
| Players (`load_players`) | `players` | about 26,500 players back to the 1970s; `gsis_id` is unique | when rosters change | `players`, aliases |
| Teams (`load_teams`) | `teams` | 32 current teams plus the historical codes OAK, SD, STL, LAR | rarely | `teams` |
| Weekly player stats (`load_player_stats`, `summary_level="week"`) | `stats_player` | 1999 onward; about 475,000 rows to 2025 | nightly in season; nflverse corrects past rows | season stats, team history, career totals |
| Schedules (`load_schedules`) | `schedules` | 1999 onward | daily in season | `games` |

Each release publishes `timestamp.txt`. The import stores it as `source_updated_at` in `data_imports`, with the release tag, the import time and the row count. Raw parquet files go to `data/raw/` and processed tables to `data/processed/`; both are git-ignored.

## Question families

All come from the nflverse import. The refresh date is `data_imports.imported_at`, shown in the site footer as "Data updated", and each round stores it in `questions.provenance`.

| Family | Built from |
|---|---|
| Who's That Player, Career Detective | players, weekly stats, headshot URL |
| Statistical Roulette, Milestones, Endless stat steps | weekly stats aggregated to seasons and careers |
| Grid | career and season stats, teams, draft and college from players |
| Connections | players (college, draft), stats, teams |
| Dream Team | career stats, team history |

Players can report a question (R928). `python -m reports` (with `DATABASE_URL` set) lists reports with counts.

## Caveats

- Statistics start in 1999. Older players are not covered and need a separately verified source.
- The season-level summary has one row per player and season with only the last team, so it cannot give team history. Weekly rows are the only source of team history.
- A season in progress is partial; nflverse also revises past rows, so a re-import can change totals.
- `def_sacks` agrees with play-by-play sack credits; see `docs/data-rules.md` for the DeMarcus Ware check.
- Headshot URLs point at images served by the NFL. nflverse does not grant redistribution rights to them. Hotlink them for display only; do not download, store or republish the images, and be ready to remove them if the owner objects.

## Awards (blocked)

Awards categories (MVP, Pro Bowl, All-Pro, Rookie of the Year) are not offered. Checked in December 2026: `nflreadpy` has no awards dataset. The only related fields are the Pro Bowl and All-Pro counts in `load_draft_picks`, which nflverse takes from Pro Football Reference, cover drafted players only and carry no open licence of their own. They are not used. The feature can be added if an openly licensed source with yearly winners appears.

## Roll Call lists (`python -m rollcall_data`, last built 2026-12-26)
The script writes `backend/rollcall_data/puzzles.json` (ids, names and hints only) and the review list
`docs/rollcall-puzzles.md`. It reads `data/raw`, so run `python -m ingest` first.

| Family | Source |
|---|---|
| Team leaders, top tens, 10+ sacks, decade leaders | nflverse weekly player stats, regular season only |
| Super Bowl starters | nflverse snap counts, 2012 on: the 11 most-used on offense and on defense, labelled "starters by snaps" |
| AP first-team All-Pro, 1999 on | English Wikipedia "All-Pro Team" pages, CC BY-SA 4.0, credited on the reveal |

Pro-Football-Reference is not read. Pro Bowl lists are not offered (T13). To remove a list, add its id to
`ROLLCALL_BLOCKLIST` in `backend/app/engine/tuning.py`.
