# Data sources

Everything comes from nflverse through `nflreadpy` 0.1.5. Nothing is scraped from Pro Football Reference, ESPN or NFL.com, and the pipeline must never be changed to do so.

| Dataset | nflverse release tag | Coverage | Update cadence | Used for |
|---|---|---|---|---|
| Players (`load_players`) | `players` | about 26,500 players back to the 1970s; `gsis_id` is unique | when rosters change | `players`, aliases |
| Teams (`load_teams`) | `teams` | 32 current teams plus the historical codes OAK, SD, STL, LAR | rarely | `teams` |
| Weekly player stats (`load_player_stats`, `summary_level="week"`) | `stats_player` | 1999 onward; about 475,000 rows to 2025 | nightly in season; nflverse corrects past rows | season stats, team history, career totals |
| Schedules (`load_schedules`) | `schedules` | 1999 onward | daily in season | `games` |

Each release publishes `timestamp.txt`. The import stores it as `source_updated_at` in `data_imports`, with the release tag, the import time and the row count. Raw parquet files go to `data/raw/` and processed tables to `data/processed/`; both are git-ignored.

## Caveats

- Statistics start in 1999. Older players are not covered and need a separately verified source.
- The season-level summary has one row per player and season with only the last team, so it cannot give team history. Weekly rows are the only source of team history.
- A season in progress is partial; nflverse also revises past rows, so a re-import can change totals.
- `def_sacks` agrees with play-by-play sack credits; see `docs/data-rules.md` for the DeMarcus Ware check.
- Headshot URLs point at images served by the NFL. nflverse does not grant redistribution rights to them. Hotlink them for display only; do not download, store or republish the images, and be ready to remove them if the owner objects.

## Awards (blocked)

Awards categories (MVP, Pro Bowl, All-Pro, Rookie of the Year) are not offered. Checked in December 2026: `nflreadpy` has no awards dataset. The only related fields are the Pro Bowl and All-Pro counts in `load_draft_picks`, which nflverse takes from Pro Football Reference, cover drafted players only and carry no open licence of their own. They are not used. The feature can be added if an openly licensed source with yearly winners appears.
