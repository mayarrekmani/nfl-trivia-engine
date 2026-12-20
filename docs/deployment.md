# Deployment

Nothing here has been deployed or tested. These steps are a plan based on the project's configuration. Where Render or Vercel behavior is uncertain, this page says so.

This is a personal prototype. It has no accounts. Rate limiting is per visitor and counted in memory, so it stops one person overloading the API, not a distributed attack. Run one API process: several would each count on their own. There are no database migrations yet: the ingest creates missing tables, but it does not change existing ones. A schema change needs a fresh database.

## Database and API on Render

1. Create a managed PostgreSQL database. Copy its connection URL.
2. Create a web service from the repository with these settings:
   - Root directory: `backend`
   - Build command: `pip install -r requirements.txt`
   - Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Health check path: `/health`
3. Set environment variables:
   - `DATABASE_URL`: the database URL. The API accepts the plain `postgresql://` form and switches it to the psycopg driver.
   - `CORS_ORIGINS`: the frontend's address, for example `https://your-app.vercel.app`. Use a comma-separated list for several.
   - `CLIENT_IP_HEADER`: `CF-Connecting-IP`. Render reportedly passes on a visitor's own `X-Forwarded-For` value, so do not use that header. Without this setting, all visitors may share one limit.
   - `PYTHON_VERSION`: a full 3.14 version, for example `3.14.0`. The project needs Python 3.14, and Render's default may be older ([Render: setting your Python version](https://render.com/docs/python-version)).

## Frontend on Vercel

1. Import the repository.
2. Set the root directory to `frontend`. Vercel detects Next.js.
3. Set `NEXT_PUBLIC_API_URL` to the API's public address. It is read at build time, so redeploy after changing it.

## First ingest and later ones

The tables are empty until you ingest. From a shell on the API service, or from your own machine with `DATABASE_URL` pointing at the hosted database, run in `backend`:

```
python -m ingest
```

Running it locally against the hosted database also works if the database accepts outside connections. Check the database's access settings. Whether a shell is available on your Render plan is unconfirmed.

To refresh, run the same command again. A refresh runs in one transaction and rolls back if any check fails. Schedule it with a Render cron job or any scheduler that can run the command. nflverse updates nightly during the season. A weekly run is enough out of season.

## Raw download cache and headshots

The ingest keeps its raw download and a headshot check cache in `data/raw`. On Render this disk is probably not persistent between deploys or runs, which I have not confirmed. Without the cache, each ingest downloads the data again and sends a HEAD request for every player's headshot link. That check is slower than a cached run. It is needed, because the image host serves a generic helmet for players without a photo, and Who's that player? only serves players with a verified photo. Do not use `--offline` on a fresh instance: it needs the files in `data/raw`.

## Check that it works

1. Open `<api-url>/health`. It should answer.
2. Open `<api-url>/meta`. It should list the seasons, the default cutoff and the data release.
3. Open the Vercel address and play one round in each mode.
4. If the page shows a connection error, check `CORS_ORIGINS` and `NEXT_PUBLIC_API_URL`.
5. Check the rate limit sees real visitors: send 61 quick `POST <api-url>/game/generate` requests with the body `{}` within one clock minute. The last one must answer 429. Repeat with a different made-up `CF-Connecting-IP` header on each request: they must be refused too. A phone on mobile data must still be able to start a round.

## Untested

Everything on this page: the Render and Vercel settings, the Python version on Render, the visitor address header, running the ingest on a hosted instance, the schedule, and the time the first ingest takes there.
