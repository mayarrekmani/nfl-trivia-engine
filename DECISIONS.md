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
