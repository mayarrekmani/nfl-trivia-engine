# Deployment

The live game at https://nfl-trivia-engine.vercel.app was set up with these steps in December 2026 (v1.0.0; turning on v1.1.0 is in docs/DEPLOY-STEPS.md): the database on Supabase, the API on Render and the website on Vercel. The last section lists what is still untested.

This is a personal prototype. Accounts are a username and password, with no email and no password reset. Rate limiting is per visitor and counted in memory, so it stops one person overloading the API, not a distributed attack. Run one API process: several would each count on their own. Schema changes are Alembic migrations, run by hand (docs/DEPLOY-STEPS.md); the ingest creates tables only in an empty database.

## Database on Supabase

1. Create a project. The game does not use Supabase's Data API, so turn it off.
2. Choose **Connect**, then copy the **Session pooler** connection string (port 5432). It works over IPv4.
3. Keep the string out of Git. `.env.supabase` is ignored. Do not put it in `.env`: the tests create and drop databases on the server that `.env` names.
4. Create and fill the tables with the first ingest, described below.
5. Lock the tables. Supabase's public API can otherwise read them, including the answers of open rounds. Run this in the SQL editor, and again whenever a table is added. The game still works, because it connects as the owner of the tables.

```sql
do $$ declare t text; begin
  for t in select tablename from pg_tables where schemaname = 'public' loop
    execute format('alter table public.%I enable row level security', t);
    execute format('revoke all on public.%I from anon, authenticated', t);
  end loop;
end $$;
```

## API on Render

1. Pick the region closest to the database. One round makes about 20 database queries: in the same region a round starts in about 0.3 seconds, against 2 to 12 seconds from far away.
2. Create a web service from the repository with these settings:
   - Root directory: `backend`
   - Build command: `pip install -r requirements.txt`
   - Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Health check path: `/health`
3. Set environment variables:
   - `DATABASE_URL`: the Supabase connection string. The API accepts the plain `postgresql://` form and switches it to the psycopg driver.
   - `CORS_ORIGINS`: the frontend's address, for example `https://your-app.vercel.app`. No `/` at the end. Use a comma-separated list for several.
   - `CLIENT_IP_HEADER`: `CF-Connecting-IP`. Render reportedly passes on a visitor's own `X-Forwarded-For` value, so do not use that header. Without this setting, all visitors may share one limit.
   - `PYTHON_VERSION`: a full 3.14 version, for example `3.14.0`. The project needs Python 3.14, and Render's default may be older ([Render: setting your Python version](https://render.com/docs/python-version)).

## Frontend on Vercel

1. Import the repository.
2. Set the root directory to `frontend`. Vercel detects Next.js.
3. Set `NEXT_PUBLIC_API_URL` to the API's public address, with no `/` at the end. It is read at build time, so redeploy after changing it.

## First ingest and later ones

The tables are empty until you ingest. From your own machine, set `DATABASE_URL` to the hosted database for this one command and run in `backend`:

```
python -m ingest
```

It took about a minute, and the database is about 46 MB.

To refresh, run the same command again. A refresh runs in one transaction and rolls back if any check fails. nflverse updates nightly during the season.

`.github/workflows/refresh.yml` does this every Tuesday at 14:17 UTC and then checks the result against published records. It needs a repository secret named `LIVE_DATABASE_URL` with the Supabase connection string (**Settings**, **Secrets and variables**, **Actions**). Start it by hand with **Run workflow** on the Actions page. GitHub turns schedules off after 60 days without a commit in a public repository; turn it back on from the same page.

## Raw download cache and headshots

The ingest keeps its raw download and a headshot check cache in `data/raw`. On Render this disk is probably not persistent between deploys or runs, which I have not confirmed. Without the cache, each ingest downloads the data again and sends a HEAD request for every player's headshot link. That check is slower than a cached run. It is needed, because the image host serves a generic helmet for players without a photo, and Who's that player? only serves players with a verified photo. Do not use `--offline` on a fresh instance: it needs the files in `data/raw`.

## Check that it works

1. Open `<api-url>/health`. It should answer.
2. Open `<api-url>/meta`. It should list the seasons, the default cutoff and the data release.
3. Open the Vercel address and play one round in each mode.
4. If the page shows a connection error, check `CORS_ORIGINS` and `NEXT_PUBLIC_API_URL`.
5. Check the rate limit sees real visitors: send 61 quick `POST <api-url>/game/generate` requests with the body `{}` within one clock minute. The last one must answer 429. Repeat with a different made-up `CF-Connecting-IP` header on each request: they must be refused too (Cloudflare answers 403). A phone on mobile data must still be able to start a round.

## Untested

Running the ingest on Render, more than one API process, and heavy traffic.
