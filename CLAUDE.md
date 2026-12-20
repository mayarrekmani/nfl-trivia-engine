# NFL Trivia Engine

Read PROGRESS.md first, then PLAN.md. Never re-read spec.pdf: SPEC.md holds the numbered requirements.

## Stack
Next.js + React + TypeScript (`frontend/`); Python 3.14 + FastAPI + Pydantic + SQLAlchemy 2 (`backend/`);
PostgreSQL 17 through docker-compose on port 5433; Pandas + nflreadpy for ingestion; Pytest + Playwright.

## Commands (run from the repo root, any OS)
- `npm run setup`: venv, Python and Node packages, Playwright browser, database up
- `npm run ingest`: download nflverse data, transform, load
- `npm run dev`: API on 8000, web on 3000
- `npm run check`: the full gate; independent parts run at the same time
- `npm run lint`, `npm run typecheck`, `npm run test`, `npm run build`, `npm run e2e`: single parts

`scripts/run.mjs` implements these; it finds the venv's Python on Windows and POSIX.

## Conventions
- Tests name the requirement they cover, e.g. `test_R11_duplicate_is_rejected`.
- Tests that write to the database use their own database per pytest-xdist worker, so they can run in parallel.
- `backend/app/engine/` is sport-neutral and never imports `backend/app/nfl/`.
- `backend/ingest/` is never imported by the API.
- Player and team links use IDs. Names are only for display and alias lookup.
- No statistic or answer is hardcoded outside the reference-record tests.
- Regular season and postseason are separate rows and are never summed unless the rules say so.
- Nothing sent to the browser before the reveal may identify an answer (IDs, names, headshot of eligible players).
- Shortcuts carry a comment: `shortcut: <limit>, <when to upgrade>`.
- Ambiguous choices go in DECISIONS.md. Data rules live in docs/data-rules.md.

## Milestone loop
Failing tests, implementation, `npm run check`, reviewer pass, secret and local-path scan of staged changes,
conventional commit, push, close issues, update PROGRESS.md (max 30 lines). At most 5 attempts per failure.

## Public repo
Never commit .env, spec.pdf, docs/spec.txt, PROMPT.md, data files, headshots, personal data or absolute local paths.

Merge a PR only with the noreply address, because a plain squash-merge can publish the owner's personal one (D31, D32):
`gh pr merge <number> --squash --author-email "$(git config user.email)"`
If GitHub refuses the address, do not retry without it. The owner must turn on "Keep my email addresses private" and
"Block command line pushes that expose my email" in GitHub under Settings, Emails. Until then, see D32.
