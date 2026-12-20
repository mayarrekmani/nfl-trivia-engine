# Manual deploy steps (Phase 2)

Nothing here is needed to keep the current site working: new features stay off until you do these.

## Order for turning on everything at once (v1.1.0)

Merging deploys the website and the API. With `FEATURES` empty they behave as v1.0.0 did, whichever deploys first.

1. Migrate the live database and import (section 1), then lock the tables.
2. Set `PROXY_SECRET` on Render and on Vercel (P8 below), then redeploy the website.
3. Set `FEATURES=all` on Render and redeploy the API (section 2).
4. Open the site and check the home page lists seven modes.

## 1. Migrate the live database (after P1, and again after any milestone that adds a migration)

From your machine, in `backend`, with `DATABASE_URL` set to the Supabase session pooler string for this command only:

```
pip install -r requirements.txt
alembic upgrade head
python -m ingest
```

Then rerun the table-locking SQL in `docs/deployment.md` (Database on Supabase, step 5): migrations add tables.

## 2. Turn features on (Render, API service)

Set `FEATURES` to a comma-separated list, or `all`, then redeploy the API. Do step 1 first. The website reads the list from the API, so Vercel needs no change.

## Per milestone

- P1: after merging, run the migration (section 1). It adds the `share_links` table. No variables needed yet.
- P2: run the migration and then `python -m ingest` (it fills the tackle, forced fumble and fantasy point columns). Then add `defense` to `FEATURES`.
- P3: run the migration and `python -m ingest` (fills `player_bio`), lock the new table, then add `detective` to `FEATURES`.
- P4: no new migration (uses P2 and P3 data). Add `dreamteam` to `FEATURES`.
- P5: no new migration (uses P2 and P3 data). Add `grid` to `FEATURES`.
- P6: run the migration (adds `daily_puzzles`), lock the new table, then add `daily` to `FEATURES` (with `detective` and `grid`). The website's server fetches `NEXT_PUBLIC_API_URL` for share pages, so no new variable.
- P7: no migration. Add `progressive` to `FEATURES`. Render installs the new `pillow` package from requirements.txt on deploy.
- P8: accounts and leaderboard.
  1. On Render run `pip install -r requirements.txt` (automatic on deploy; adds `argon2-cffi`).
  2. Run the migration (section 1; adds `accounts`, `account_sessions`, `session_owners`), then lock the new tables with the SQL in `docs/deployment.md`. Do not skip this: these tables hold password hashes and must not be readable through Supabase's public API.
  3. Make one long random value, for example with `python -c "import secrets; print(secrets.token_urlsafe(32))"`. Set it as `PROXY_SECRET` on Render (API) and on Vercel (website, all environments that use this API). Never commit it. Without it, all signed-in visitors share one request limit.
  4. Redeploy the website, so its `/api` route picks up the variable.
  5. Add `accounts` to `FEATURES` on Render and redeploy the API.
