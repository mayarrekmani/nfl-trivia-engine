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
