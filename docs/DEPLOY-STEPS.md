# Turn on v1.1.0 on the live site

Do the steps in order. The site keeps working as v1.0.0 the whole time: the new code is already on `main`, and every new feature stays off until step 14. Plan about 30 minutes.

You need: this project on your computer, set up with `npm run setup`; the file `.env.supabase` in the project folder with the line `DATABASE_URL=<Supabase Session pooler string>`; and your Supabase, Render and Vercel logins.

## A. Upgrade the Supabase database

1. Open the project folder in File Explorer, click the address bar, type `powershell` and press Enter.
2. Point this window, and only this window, at the live database:

   ```powershell
   cd backend
   $env:DATABASE_URL = ((Get-Content ..\.env.supabase) -match '^DATABASE_URL=') -replace '^DATABASE_URL=', ''
   ```

   In this window, run only the commands on this page. Never run the tests here: they create and drop databases.
3. Upgrade the tables, then check the result. The second command must print `0006 (head)`:

   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe -m alembic upgrade head
   .\.venv\Scripts\python.exe -m alembic current
   ```

4. Fill the new columns. It takes one to two minutes and ends with a line that starts with `loaded`:

   ```powershell
   .\.venv\Scripts\python.exe -m ingest
   ```

5. Disconnect: run `Remove-Item Env:DATABASE_URL`, then close the window.
6. Lock the new tables. **Do not skip this: they hold password hashes.** In Supabase open your project, click **SQL Editor**, paste this and click **Run**:

   ```sql
   do $$ declare t text; begin
     for t in select tablename from pg_tables where schemaname = 'public' loop
       execute format('alter table public.%I enable row level security', t);
       execute format('revoke all on public.%I from anon, authenticated', t);
     end loop;
   end $$;
   ```

7. Check the lock. Run this in the same place. It must return `0`:

   ```sql
   select count(*) from pg_class c
   where c.relnamespace = 'public'::regnamespace and c.relkind = 'r'
     and (not c.relrowsecurity or has_table_privilege('anon', c.oid, 'select')
          or has_table_privilege('authenticated', c.oid, 'select'));
   ```

## B. New environment variables

8. Make the shared secret. Run this in PowerShell in the project folder and copy the result somewhere private. Do not commit it or paste it in a chat:

   ```powershell
   backend\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

| Where | Name | What it is | Value |
|---|---|---|---|
| Vercel | `PROXY_SECRET` | Proves to the API that a signed-in request came through your website | The secret from step 8 |
| Render | `PROXY_SECRET` | The same secret, so the API can check it | Exactly the same value |
| Render | `FEATURES` | Which new features are on | `all` |

Nothing else is new. These should already be set, so leave them alone: `DATABASE_URL`, `CORS_ORIGINS`, `CLIENT_IP_HEADER` and `PYTHON_VERSION` on Render, and `NEXT_PUBLIC_API_URL` on Vercel.

Without `PROXY_SECRET`, all signed-in visitors share one request limit, and sign-ups stop at 10 a minute for everyone together. The name must not start with `NEXT_PUBLIC_`, or the secret would be sent to every browser.

## C. Redeploy, website first

9. Vercel: open the project, **Settings**, **Environment Variables**. Add `PROXY_SECRET` for **Production** and save.
10. Vercel: open **Deployments**, click the **...** menu of the newest production deployment, then **Redeploy**. Wait for **Ready**.
11. Render: open the API service, then **Environment**. Add `PROXY_SECRET`, but not `FEATURES` yet.
12. Save and deploy. If the service does not redeploy by itself, use **Manual Deploy**, **Deploy latest commit**. Wait for **Live**.
13. Open the website and play one round of Who's that player. It must still work.
14. Render: add `FEATURES` with the value `all`, then save and deploy again. Wait for **Live**.

To turn features on one at a time, use a comma-separated list instead of `all`: `defense`, `detective`, `dreamteam`, `grid`, `daily` (needs `detective` and `grid`), `progressive`, `accounts`.

## D. Smoke test on the live site

Reload the page first. The first load can take up to a minute, because the free server sleeps.

- [ ] **Home** lists seven modes.
- [ ] **Who's that player?** Start a round and answer it. Then start one with **Sharpen the photo with each wrong guess**: the photo starts blocky and gets clearer after a wrong name.
- [ ] **Statistical Roulette:** play a round. Tackles and forced fumbles now turn up as categories in some rounds.
- [ ] **NFL Roulette:** spin, lock a wheel, reroll another one, answer.
- [ ] **Career Detective:** start a round, press **Next clue**, answer or give up, and see the player.
- [ ] **Dream Team:** start building, fill one slot, press **Give up**, and see the best lineup.
- [ ] **Grid:** start a grid, fill one square, finish it.
- [ ] **Account:** create an account with a test name. Log out, log in, and change the password.
- [ ] **Daily Challenge** (logged in): play the rounds. Reload the page: they stay played. Press **Copy result**, then open the copied link in a private window: it shows the score and no answers.
- [ ] **Daily Grid:** open it on the Daily page and finish it. The streak says 1 day.
- [ ] **Leaderboard** (logged in): answer a Who's that player round correctly, taking longer than 2 seconds. Your name appears under **Daily** and **All-time**.
- [ ] **On a phone:** open the site over mobile data and play one round while logged in.
- [ ] **Account:** delete the test account. Its name leaves the leaderboard.

## E. If something goes wrong

- **Turn a feature off:** on Render remove its name from `FEATURES`, or empty `FEATURES` to turn off everything new, then save and deploy. Accounts and scores stay in the database. This fixes most problems.
- **Go back to older code:** on Vercel open an older deployment's **...** menu and choose **Instant Rollback**. On Render open **Events** and use **Rollback** on an older deploy. The migrations only add tables and columns, so the old code keeps working. v1.0.0 was tested on an upgraded database: all three original modes played.
- **Do not run `alembic downgrade` on the live database.** It deletes accounts, scores and daily puzzles.
- **Step 3 fails:** it runs as one transaction, so nothing was changed. Keep the error text.
- **Step 4 fails:** the import rolls back and the old statistics stay.
- **Sign-up answers 429 at once:** `PROXY_SECRET` differs between Render and Vercel, or Vercel was not redeployed after adding it.

## F. What your plans mean for accounts and leaderboards

Check your plan on each dashboard. These points are about the free plans, as documented in December 2026.

- **Where accounts live:** only in Supabase. Render's disk is wiped on every deploy, restart and sleep, but the game stores nothing there, so no scores are lost.
- **No backups:** Supabase's free plan has no automatic backups ([pricing](https://supabase.com/pricing)). Statistics can be imported again. Accounts and scores cannot. Save a copy now and then: with Docker running, do steps 1 and 2, then run the following and finish with step 5. The file holds password hashes, so keep it private.

  ```powershell
  docker run --rm -e DB=$env:DATABASE_URL -v "${HOME}:/out" postgres:17 sh -c 'pg_dump -n public -f /out/nfl-trivia-backup.sql $DB'
  ```

- **Pausing:** Supabase pauses a free project after about a week with little activity, and emails first ([project pausing](https://supabase.com/docs/guides/platform/free-project-pausing)). The whole game stops until you restore it on the dashboard. The weekly refresh may not be enough to prevent this.
- **Size:** the free limit is 500 MB. After the upgrade the database is about 80 MB. Each round stores about 2 to 3 KB, and old anonymous rounds are never deleted, so there is room for very roughly 100,000 rounds. Look at the database size in Supabase every month.
- **Sleep:** a free Render service sleeps after 15 minutes without visitors and needs up to a minute to wake. It has 750 hours a month for all your free services together, enough for one that never sleeps ([Render free plan](https://render.com/docs/free)).
- **Request limits:** they are counted in the server's memory, so they restart when it sleeps or redeploys. Keep one instance.
- **Forgotten passwords:** there is no reset, because no email is stored.

# Turn on the arcade (v1.2.0, grows with each milestone)

The site keeps working while these are undone: every Phase 3 feature stays off until its flag is in `FEATURES`.
`FEATURES=all` still means only the v1.1.0 features, so nothing changes until you add the new names, as in step 5.

1. Do steps 1 and 2 above (PowerShell window pointed at the live database).
2. Run `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`, then `.\.venv\Scripts\python.exe -m alembic upgrade head`, then `.\.venv\Scripts\python.exe -m alembic current`. It must print `0007 (head)`.
3. Run `Remove-Item Env:DATABASE_URL` and close the window.
4. In Supabase run the SQL of step 6 above again (it covers the new tables), then the check of step 7. It must return `0`.
5. In Render add `arcade` to `FEATURES`, save and deploy. Wait for **Live**.
6. Smoke test: play one round, then open `<your API address>/meta`. `features` must list `arcade`.

`arcade` also turns on the home hub, the progress strip, reward screens and banners, and occasional surprise rounds
(change how often with the Render variable `SURPRISE_CHANCE`, default `0.08`; `0` turns them off).
Smoke test: on a fresh browser press **Play random**, answer, see the XP reward, then press Enter for the next round.

`dreamspin` (Dream Team spin draft; needs `dreamteam`, no database change): add it to `FEATURES` in Render and redeploy.
Smoke test: **Dream Team**, **Start the draft**, press **Re-spin** once, pick one player, then **Give up** and see a grade.

`endless` (Endless mode; no database change; career and grid steps appear only with `detective` and `grid`): add it to `FEATURES` in Render and redeploy.
Smoke test: **Endless**, **Start a run**, press **Pass** three times and see **Run over** with your score.

`avatar` (mascot and profile; needs `arcade`, no database change): add it to `FEATURES` in Render and redeploy.
Smoke test: tap the mascot in the progress strip, change the jersey number, press **Save** and see it in the strip.

`quests` (achievements and quests; needs `arcade`, no database change): add it to `FEATURES` in Render and redeploy.
Smoke test: answer one question correctly, see the **First down** toast, then open the profile's trophy case.

`cards` (player cards; needs `arcade`, no database change): add it to `FEATURES` in Render and redeploy.
Smoke test: name one player correctly, see the new card on the reward screen, then open **Cards**.

`connections` (needs the player details data used by `grid`; no database change): add it to `FEATURES` in Render and redeploy. Endless picks it up too.
Smoke test: **Connections**, **Start round**, pick a choice and see **The connection**.

`challenges2` (single-season milestones; no database change): add it to `FEATURES` in Render and redeploy.
Smoke test: **Milestones**, **Start round**, **Give up** and see the list of players.
