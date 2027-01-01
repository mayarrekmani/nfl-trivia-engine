# Turn on v1.3.0 on the live site (sections A to G bring it to v1.2.0, section H adds v1.3.0)

Do the steps in order. The site keeps working the whole time: the new code is already on `main`, and every new feature stays off until its name is in `FEATURES`. Plan about 45 minutes.

Sections A to D bring the site to v1.1.0 plus the v1.2.0 database. If v1.1.0 is already live, do only steps 1 to 3 and 5 to 7, then go to section G.

You need: this project on your computer, set up with `npm run setup`; the file `.env.supabase` in the project folder with the line `DATABASE_URL=<Supabase Session pooler string>`; and your Supabase, Render and Vercel logins.

## A. Upgrade the Supabase database

1. Open the project folder in File Explorer, click the address bar, type `powershell` and press Enter.
2. Point this window, and only this window, at the live database:

   ```powershell
   cd backend
   $env:DATABASE_URL = ((Get-Content ..\.env.supabase) -match '^DATABASE_URL=') -replace '^DATABASE_URL=', ''
   ```

   In this window, run only the commands on this page. Never run the tests here: they create and drop databases.
3. Upgrade the tables, then check the result. The second command must print `0007 (head)` (0007 adds the two XP and progress tables):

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

To turn features on one at a time, use a comma-separated list instead of `all`: `defense`, `detective`, `dreamteam`, `grid`, `daily` (needs `detective` and `grid`), `accounts`.

## D. Smoke test on the live site

Reload the page first. The first load can take up to a minute, because the free server sleeps.

- [ ] **Home** lists seven modes.
- [ ] **Who's that player?** Start a round and answer it.
- [ ] **Statistical Roulette:** play a round. Tackles and forced fumbles now turn up as categories in some rounds.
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

  **Without Docker (v1.9.0 on):** do steps 1 and 2 (they set `DATABASE_URL`), then:

  ```powershell
  .venv\Scripts\python -m backup
  ```

  Check the first line names the live host, then do step 5.

  It only reads, writes `4th-and-knowledge-backup-DATE.jsonl.gz` to your home folder (`--out` picks another place
  outside the repository) and prints the rows per table. The file holds password hashes: keep it private. It keeps the
  data, not the schema, and **there is no restore tool**: restoring it would take a script written for the purpose. For
  a file that `psql` can restore, use `pg_dump` above.

- **Pausing:** Supabase pauses a free project after about a week with little activity, and emails first ([project pausing](https://supabase.com/docs/guides/platform/free-project-pausing)). The whole game stops until you restore it on the dashboard. The weekly refresh may not be enough to prevent this.
- **Size:** the free limit is 500 MB. After the upgrade the database is about 80 MB. Each round stores about 2 to 3 KB, and old anonymous rounds are never deleted, so there is room for very roughly 100,000 rounds. Look at the database size in Supabase every month.
- **Sleep:** a free Render service sleeps after 15 minutes without visitors and needs up to a minute to wake. It has 750 hours a month for all your free services together, enough for one that never sleeps ([Render free plan](https://render.com/docs/free)).
- **Request limits:** they are counted in the server's memory, so they restart when it sleeps or redeploys. Keep one instance.
- **Forgotten passwords:** there is no reset, because no email is stored.

## G. Turn on the arcade, one flag at a time

`FEATURES=all` still means only the v1.1.0 features. Finish steps 1 to 7 first (the database must be at `0007 (head)` and the lock check must return `0`).

For each row, in this order: on Render open **Environment**, add the name to the end of `FEATURES` (for example `all,arcade`), save, deploy, wait for **Live**, then do the smoke test. After the last row `FEATURES` is `all,arcade,dreamspin,endless,avatar,quests,cards,connections,challenges2`. No row needs another database change.

| # | Add | Needs | Smoke test |
|---|---|---|---|
| 15 | `arcade` | step 7 returned `0` | On a fresh browser press **Play random**, answer, see the XP reward, press Enter for the next round. **Hall of Fame** in the menu lists your record. |
| 16 | `dreamspin` | `dreamteam` | **Dream Team**, **Start the draft**, press **Re-spin** once, pick one player, **Give up**, see a grade. |
| 17 | `endless` | | **Endless**, **Start a run**, press **Pass** three times, see **Run over** with your score. |
| 18 | `avatar` | `arcade` | Tap the mascot in the progress strip, change the jersey number, press **Save**, see it in the strip. |
| 19 | `quests` | `arcade` | Answer one question correctly, see the **First down** message, open the trophy case on your profile. |
| 20 | `cards` | `arcade` | Name one player correctly, see the new card on the reward screen, open **Cards**. |
| 21 | `connections` | `grid` | **Connections**, **Start round**, pick a choice, see **The connection**. |
| 22 | `challenges2` | | **Statistical Roulette**; about one round in four asks for a single-season mark (Milestones, merged in v1.5.0). |

Last checks:

- [ ] `<your API address>/meta`: `features` lists every name you added.
- [ ] **Daily Challenge:** **Give up** on a round shows the answer before the next round.
- [ ] **On a phone:** play one round of each new mode. Nothing scrolls sideways.

`arcade` also turns on the home hub, the progress strip, reward screens, banners and occasional surprise rounds. Change how often with the Render variable `SURPRISE_CHANCE` (default `0.08`; `0` turns them off).

To undo any of it, remove the name from `FEATURES` and redeploy (section E). Progress stays in the database.

## H. Turn on v1.3.0 (difficulty, Ultimate Team, packs, squad)

The project now includes v1.5.0, so wherever this section says `alembic upgrade head`, the answer is `0017 (head)`, which is correct.

Do this after section G is done and the site is on the v1.2.0 flags. The new code is already on `main`. The profile fix (favorite team, jersey number) needs no step: it is live once Vercel and Render have deployed `main`. Everything else stays off until its name is in `FEATURES`. Plan about 30 minutes.

You need the same things as at the top of this page.

### H1. Upgrade the database

1. Do steps 1 and 2 of section A (open PowerShell in the project folder, point only that window at the live database).
2. Upgrade the tables, then check the result. The second command must print `0012 (head)`. The migrations only add tables and columns (`player_fame`, `cards`, `card_photos`, `card_inventory`, `wallet_ledger`, `pack_openings`, and the column `card_inventory.level`):

   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe -m alembic upgrade head
   .\.venv\Scripts\python.exe -m alembic current
   ```

3. Load the fame table, the card catalogue and the photo links (one to two minutes, ends with a line that starts with `loaded`). Cards are never deleted, so you can run it again later:

   ```powershell
   .\.venv\Scripts\python.exe -m ingest
   ```

4. Disconnect: run `Remove-Item Env:DATABASE_URL`, then close the window.
5. Lock the new tables. In Supabase open **SQL Editor**, paste the block from step 6 of section A and click **Run**. It covers every table in `public`, so it covers the new ones.
6. Check the lock with the query from step 7 of section A. It must return `0`. Then check the new tables are there and locked:

   ```sql
   select relname, relrowsecurity from pg_class
   where relnamespace = 'public'::regnamespace and relkind = 'r'
     and relname in ('player_fame', 'cards', 'card_photos', 'card_inventory', 'wallet_ledger', 'pack_openings');
   ```

   It must list six rows, each with `relrowsecurity` set to `t`.

### H2. Turn the features on, one at a time

For each row, in this order: on Render open **Environment**, add the name to the end of `FEATURES`, save, deploy, wait for **Live**, then do the smoke test. After the last row `FEATURES` is `all,arcade,dreamspin,endless,avatar,quests,cards,connections,challenges2,difficulty,ultimate,packs,squad`. Do not run the tests against the live database.

| # | Add | Needs | Smoke test |
|---|---|---|---|
| 23 | `difficulty` | H1 done | On the home page pick **Easy** and play **Who's That Player**: four name choices, and the player is one you know. Switch to **Hard**: you type the name. |
| 24 | `ultimate` | H1 done | Open **Collection**: you start with five cards, faces showing. Open one, press **F** or click it: the back shows a history and where the headshot comes from. |
| 25 | `packs` | `ultimate` | Answer five questions correctly. **Packs** shows your coins. Buy a **Standard** pack: the odds were visible first, the pack opens full screen, cards come one by one, **Skip** shows the rest. The coins drop by 100. |
| 26 | `squad` | `ultimate` | **Squad** in the menu: press **Generate my best lineup**, reload, they are still there. **Download squad image** saves a PNG. |

Last checks:

- [ ] `<your API address>/meta`: `features` lists every name you added.
- [ ] **Favorite team and jersey number:** change both on your profile, reload, sign out and in again. They stay.
- [ ] **On a phone:** open Collection, Packs and Squad. Nothing scrolls sideways.
- [ ] **Account:** a throwaway account can be deleted (its cards and coins go with it).

To undo any of it, remove the name from `FEATURES` and redeploy (section E). Cards, coins and squads stay in the database and come back when the flag is on again. Photos are NFL headshot links; a broken one shows the silhouette.

## I. Update to v1.3.1 (fixes from the live QA)

The project now includes v1.5.0, so wherever this section says `alembic upgrade head`, the answer is `0017 (head)`, which is correct.

Vercel and Render deploy `main` by themselves, so the new code is probably live already. What is left is one data reload (new card ratings and the missing players) and a smoke test. **No database migration and no new flags.** Plan about 15 minutes.

### I1. Check the deploy

1. Vercel: open the project, **Deployments**. The newest production deployment says **Ready** and is from `main`.
2. Render: open the API service, **Events**. The newest deploy says **Live**. If not, **Manual Deploy**, **Deploy latest commit**.

### I2. Reload the data

1. Do steps 1 and 2 of section A (PowerShell in the project folder, point only that window at the live database). First run `git pull` in the project folder so you have the new card file.
2. Run these. `alembic current` must print `0012 (head)`; if it prints something lower, do section H first. The last command takes a few minutes and ends with a line that starts with `loaded`:

   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe -m alembic current
   .\.venv\Scripts\python.exe -m ingest
   ```

   Ratings are updated in place under the same card IDs, so every card a player owns stays theirs. Some change rarity. `python -m catalogue` is **not** needed: the new card file is already in the repository.
3. Run `Remove-Item Env:DATABASE_URL`, then close the window. No new tables, so nothing to lock.

### I3. Flags

Nothing to add. If `FEATURES` on Render lists `progressive`, you may delete that word; it is ignored now.

### I4. Smoke test on the live site

Reload the page first; the first load can take a minute.

- [ ] **Packs:** finish rounds until you have 100 coins, buy a **Standard** pack. It opens, the coins drop by 100 once, and a reload buys nothing.
- [ ] **Starter:** in a private window the home page says **Open your first pack!**.
- [ ] **Cards only from packs:** answer a round in the private window before opening the Starter. Collection stays empty.
- [ ] **Giving up:** start a Dream Team, press **Give up**. No streak, no cards.
- [ ] **Squad:** the **DEF** slot accepts a DE, CB or S card; the overall changes as you pick; **Save squad**, reload, same number.
- [ ] **Career Detective:** open the browser's developer tools (F12), **Network**. Start a round: no image address in the answer until the photo clue. Easy has as many clues as Medium.
- [ ] **Hall of Fame** loads, and a card there has the same rating and rarity as in Collection.
- [ ] **Ultimate:** Josh Allen, Lamar Jackson, Justin Jefferson, Adrian Peterson and Calvin Johnson each have a card. A back names the headshot's source. An old San Diego season says **San Diego Chargers**.
- [ ] **Collection** is an album: missing slots are grey with a name, **Next page** and the arrow keys turn pages.
- [ ] **Dream Team spin draft:** pick a wheel pack, press **Spin the wheel**: a round wheel lands on a rule.
- [ ] **NFL Roulette:** not in the menu; `/wheels` goes to the home page. No photo anywhere is blurred.
- [ ] **On a phone:** Easy **Who's That Player** shows all four choices; Collection, Packs and Squad do not scroll sideways.

To undo: use **Instant Rollback** on Vercel and **Rollback** on Render (section E). The reloaded ratings stay, which is harmless.

## J. Turn on v1.4.0 (season mode and card battles)

The project now includes v1.5.0, so wherever this section says `alembic upgrade head`, the answer is `0017 (head)`, which is correct.

Do this after sections H and I. Vercel and Render deploy `main` by themselves, so the new code is probably live already, with both new modes off. What is left: two database migrations, the table lock, and two flags. Plan about 20 minutes. You need the same things as at the top of this page.

### J1. Upgrade the database

1. Do steps 1 and 2 of section A (PowerShell in the project folder, point only that window at the live database). First run `git pull` in the project folder so you have the new migrations.
2. Upgrade, then check. The last command must print `0014 (head)`. The migrations only add three tables (`seasons`, `season_games`, `battle_progress`):

   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe -m alembic upgrade head
   .\.venv\Scripts\python.exe -m alembic current
   ```

   No data reload is needed: `python -m ingest` is not part of this update.
3. Run `Remove-Item Env:DATABASE_URL`, then close the window.

### J2. Lock the new tables

1. In Supabase open **SQL Editor**, paste the block from step 6 of section A and click **Run**.
2. Run the query from step 7 of section A. It must return `0`.
3. Run this. It must list three rows, each with `relrowsecurity` set to `t`:

   ```sql
   select relname, relrowsecurity from pg_class
   where relnamespace = 'public'::regnamespace and relkind = 'r'
     and relname in ('seasons', 'season_games', 'battle_progress');
   ```

### J3. Turn the features on, one at a time

Both need `ultimate`, `packs` and `squad`, which section H turned on. For each row: on Render open **Environment**, add the name to the end of `FEATURES`, save, deploy, wait for **Live**, reload the site, then do the smoke test. After both, `FEATURES` is `all,arcade,dreamspin,endless,avatar,quests,cards,connections,challenges2,difficulty,ultimate,packs,squad,season,battles`.

| # | Add | Smoke test |
|---|---|---|
| 27 | `season` | **Season mode** is in the menu. Press **Generate my best lineup**, **Start season 1**, **Sim game** (in a close game, **Take the clutch question** first). The result shows the chance to win. Reload: the next game is waiting and your coins did not change. |
| 28 | `battles` | **Card battles** is in the menu. Press **Fight stage 1**, choose a card, **Lock in**, **Next round**. Reload: that round stays played. Play the other four: **Victory!**, **Defeat** or **Draw**. |

Last checks:

- [ ] `<your API address>/meta`: `features` lists `season` and `battles`.
- [ ] **On a phone:** open Season mode and Card battles. Nothing scrolls sideways.
- [ ] **Account:** a throwaway account that played a game and a battle can be deleted.

To undo, remove `season` and `battles` from `FEATURES` and redeploy (section E). Seasons, stars and rewards stay in the database. Do not run `alembic downgrade`.

## K. Turn on v1.5.0

Do this after section J. Vercel and Render deploy `main` by themselves, so the new code is probably live already. Until the steps below are done, cards show their old numbers.

### K1. Upgrade the database and reload the data

Back up the database first: the `pg_dump` command in section F.

1. Do steps 1 and 2 of section A. First run `git pull` in the project folder.
2. Upgrade, then check. The last command must print `0017 (head)` (four new tables: `session_players`, `battle_hands`, `battle_results`, `daily_prizes`):

   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe -m alembic upgrade head
   .\.venv\Scripts\python.exe -m alembic current
   ```

3. Reload the data, so cards get their five stats and new ratings. Cards players already own stay theirs. It ends with a line that starts with `loaded`:

   ```powershell
   .\.venv\Scripts\python.exe -m ingest
   ```

4. Run `Remove-Item Env:DATABASE_URL`, then close the window.

### K2. Lock the new tables

1. In Supabase open **SQL Editor**, paste the block from step 6 of section A and click **Run**.
2. Run the query from step 7 of section A. It must return `0`.
3. Run this. It must list four rows, each with `relrowsecurity` set to `t`:

   ```sql
   select relname, relrowsecurity from pg_class
   where relnamespace = 'public'::regnamespace and relkind = 'r'
     and relname in ('session_players', 'battle_hands', 'battle_results', 'daily_prizes');
   ```

### K3. Turn on online battles

On Render open **Environment**, add `,pvp` to the end of `FEATURES`, save, deploy and wait for **Live**.

Smoke test: **Card battles** shows an **Online** panel and a **Trophy ladder**. Signed out, its button reads **Play a
practice match**. Signed in, it reads **Find an opponent**; until a second account has battled, you meet the Practice
opponent. To undo, remove `pvp` from `FEATURES` and redeploy. Do not run `alembic downgrade`.

### K4. Check the Ultimate Run

No flag to add: it replaces the three daily rounds (`daily`, `endless` and `detective` are already on).

Smoke test: **Daily Challenge** shows **Ultimate Run**. Start it, answer or pass until the three lives are gone: the
leaderboard opens. Back on the Daily page the run shows its score and **Copy result**. The day after a logged-in account
finished in the top three, their Daily page offers **Claim your Ultimate pack** (answers given in under 2 seconds do not count).

### K5. Check the other changes

Do these on a phone or a narrow window. Nothing should scroll sideways.

| Page | What to see |
|---|---|
| Home | The name **4th & Knowledge**, three groups of buttons. In a private window the walkthrough opens once. |
| Packs | The pack shelf with odds. Open the free Starter in the private window: the cards turn up one by one. |
| Collection | Faces in the sticker slots; **Show only owned** works; a card flips. |
| Season | Drag a card onto the field, or **Generate my best lineup**. In a private window, or if no season is running: **Start season 1**, **Sim to end of season**. |
| Grid | Larger squares with pictures and drawn crests. |
| Dream Team | Player pictures; a filled field circle opens the card. |
| Hall of Fame | A **History** tab. |
| Leaderboard | **Ultimate Run (daily)** with Daily and All-time. |
| `<API address>/meta` | `features` includes `season`, `battles` and `pvp`. |

### K6. Undo

- **A single feature:** remove its name (`pvp`, `battles` or `season`) from `FEATURES` on Render and redeploy (section E).
- **The whole release:** try the flags first. To go back to the v1.4.0 code, undo it with a pull request. The free plans
  keep too few old deploys to rely on **Rollback**. In PowerShell in the project folder:

  1. On Render, remove `battles` and `pvp` from `FEATURES`. v1.4.0 gets an error on Card battles for anyone who
     battled on v1.5.0.
  2. Make the undo branch. The two `checkout` lines keep the database files, which must stay because the live database
     already has the new tables:

     ```powershell
     git checkout main
     git pull
     git checkout -b undo-v1.5.0
     git revert --no-commit v1.4.0..v1.5.0
     git checkout v1.5.0 -- backend/migrations backend/app/db
     git commit -m "revert: go back to v1.4.0"
     git push -u origin undo-v1.5.0
     gh pr create --fill
     ```

  3. Wait for the checks on the pull request, then merge it with the command in `CLAUDE.md` (never the plain
     button). Vercel and Render deploy it by themselves. History is not rewritten.

  One limit: an account that battled online or won a prize may not be deletable until v1.5.0 is back.
- **The database:** leave it. Do not run `alembic downgrade`. The data reload is not undone either; v1.4.0 ignores
  the extra stats.

## L. Turn on v1.6.0

Do this after section K. Vercel and Render deploy `main` by themselves, so the new screens are probably live already.
The only database change is one table of daily totals. Until you do L1, nothing is counted and nothing breaks.

### L1. Upgrade the database

Back up the database first: the `pg_dump` command in section F.

1. Do steps 1 and 2 of section A. First run `git pull` in the project folder.
2. Upgrade, then check. The last command must print `0018 (head)`:

   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe -m alembic upgrade head
   .\.venv\Scripts\python.exe -m alembic current
   ```

3. Run `Remove-Item Env:DATABASE_URL`, then close the window.

No data reload (`ingest`) and no new flag.

### L2. Lock the new table

1. In Supabase open **SQL Editor**, paste the block from step 6 of section A and click **Run**.
2. Run the query from step 7 of section A. It must return `0`.
3. Run this. It must list one row with `relrowsecurity` set to `t`:

   ```sql
   select relname, relrowsecurity from pg_class
   where relnamespace = 'public'::regnamespace and relname = 'daily_counts';
   ```

### L3. Smoke tests

| Do this | What to see |
|---|---|
| Open the site in a private window and skip the walkthrough | One large **Play** button and "Start here". Nothing scrolls sideways on a phone. |
| Press **Play**, wait a second, answer | A verdict, XP and coins, and "Your first reward". |
| Open the Starter pack | Cards marked **NEW**, then a link to the hub. |
| Home | **Today's goals** and **Your records**. |
| Make a throwaway account, save a squad on Season, then delete the account | The squad is confirmed as saved. |
| Run the report below | It prints totals, and `squad_saved` is at least 1. |

The report (read only) is run from the window of L1, before step 3:

```powershell
.\.venv\Scripts\python.exe -m report
```

### L4. Undo

The free plans keep too few old deploys to rely on **Rollback**, so undo with a pull request, as in K6 with
`v1.5.0..v1.6.0`, keeping the database files:

```powershell
git checkout main
git pull
git checkout -b undo-v1.6.0
git revert --no-commit v1.5.0..v1.6.0
git checkout v1.6.0 -- backend/migrations backend/app/db
git commit -m "revert: go back to v1.5.0"
git push -u origin undo-v1.6.0
gh pr create --fill
```

Merge it with the command in `CLAUDE.md`. Leave the database as it is: do not run `alembic downgrade`.

## M. Turn on v1.7.0

Do this after section L. Vercel and Render deploy `main` by themselves, so the new screens are probably live already.
The only database change is one table, `question_reports` (migration 0019). Until you do M1, the screens work and
only **Report this question** answers that it did not send.

### M1. Back up, then upgrade the database

1. Back up first: run the `pg_dump` command in section F. Check that the file it made is not empty.
2. Do steps 1 and 2 of section A. First run `git pull` in the project folder.
3. Upgrade, then check. The last command must print `0019 (head)`:

   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe -m alembic upgrade head
   .\.venv\Scripts\python.exe -m alembic current
   ```

4. Run `Remove-Item Env:DATABASE_URL`, then close the window.

No data reload (`ingest`), no new flag and no new setting.

### M2. Lock the new table

1. In Supabase open **SQL Editor**, paste the block from step 6 of section A and click **Run**.
2. Run the query from step 7 of section A. It must return `0`.
3. Run this. It must list one row with `relrowsecurity` set to `t`:

   ```sql
   select relname, relrowsecurity from pg_class
   where relnamespace = 'public'::regnamespace and relname = 'question_reports';
   ```

### M3. Check the live site

Open the site in a private window.

| Do this | What to see |
|---|---|
| Press **Play**, answer, reload the page | An Endless run with three lives; the reload keeps it. |
| Open **Report this question** and pick a reason | It says the report was saved. |
| Open the Starter pack, then **Collection** | The five cards, with sorting and a team filter. |
| **Season**: generate your best team, start, sim a game | A result and the next game. |
| **Battles**: start a fight, call the second stat, lock a card | The called stat is compared; **Recent battles** lists it at the end. |
| Home on a phone | Nothing scrolls sideways and the top bar does not overlap. |

To read question reports, run `.\.venv\Scripts\python.exe -m reports` in the window of M1, before step 4.

### M4. Your acceptance checklist

- [ ] On an iPhone or in Safari: sign up, buy or open a pack, and play a daily run. These were not tested in Safari.
- [ ] **Play** always starts Endless.
- [ ] A level reward waits for you to claim it, and claiming twice pays once.
- [ ] The Daily page counts down to midnight Toronto time.
- [ ] A battle and a season game both finish and pay what the screen says.
- [ ] You accept that coins have no daily limit (rule R601). Repeat wins pay 5 coins each, so they can be farmed slowly.
- [ ] You accept the battle win rates in docs/balance.md, including the two outside the 45 to 60% target.
- [ ] You looked at the screenshots in `docs/screenshots/`.

### M5. Undo

Undo the code with a pull request. Keep the database files and leave `question_reports` where it is: the old code
ignores it. Do not run `alembic downgrade`. If the upgrade itself fails, restore the `pg_dump` of M1.

```powershell
git checkout main
git pull
git checkout -b undo-v1.7.0
git revert --no-commit v1.6.0..v1.7.0
git checkout v1.7.0 -- backend/migrations backend/app/db
git commit -m "revert: go back to v1.6.0"
git push -u origin undo-v1.7.0
gh pr create --fill
```

Merge it with the command in `CLAUDE.md`.

## N. Turn on v1.8.0

Do this after section M. Vercel and Render deploy `main` by themselves, so the new screens are probably live already.
Roll Call stays hidden until you add its flag in N4. Plan about 20 minutes.

### N1. Back up, then upgrade the database and reload the data

1. Back up first: run the `pg_dump` command in section F. Check that the file it made is not empty.
2. Do steps 1 and 2 of section A. First run `git pull` in the project folder.
3. Upgrade, then check. The last command must print `0020 (head)` (one new table, `rollcall_attempts`):

   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe -m alembic upgrade head
   .\.venv\Scripts\python.exe -m alembic current
   ```

4. Reload the data. This brings in the new player portraits. It takes one to two minutes and the last line starts
   with `loaded`:

   ```powershell
   .\.venv\Scripts\python.exe -m ingest
   ```

5. Run `Remove-Item Env:DATABASE_URL`, then close the window.

**Roll Call data:** there is nothing to load. The puzzle lists are the file `backend/rollcall_data/puzzles.json`, which
deploys with the code. To rebuild them later (after a season ends), run `python -m ingest` and then
`python -m rollcall_data` on your own computer **without** the live `DATABASE_URL`, read
`docs/rollcall-puzzles.md`, and merge the changed files with a pull request. To veto one list, add its id to
`ROLLCALL_BLOCKLIST` in `backend/app/engine/tuning.py`.

### N2. Lock the new table

1. In Supabase open **SQL Editor**, paste the block from step 6 of section A and click **Run**.
2. Run the query from step 7 of section A. It must return `0`.
3. Run this. It must list one row with `relrowsecurity` set to `t`:

   ```sql
   select relname, relrowsecurity from pg_class
   where relnamespace = 'public'::regnamespace and relname = 'rollcall_attempts';
   ```

### N3. Read the next 30 days

Open `docs/rollcall-puzzles.md` and read the 30 titles. Veto anything you do not want before N4.

### N4. Turn Roll Call on

1. In Render open the API service, then **Environment**.
2. In `FEATURES` add `,rollcall` at the end of the current value. Do not remove anything.
3. Save and deploy. Wait for **Live**.

### N5. Check the live site

Open the site in a private window.

| Do this | What to see |
|---|---|
| Home | A **Today's Roll Call** card with the title, the time and "Not played yet". |
| **Start the clock**, type a name from the list, then a wrong one | The first fills a slot; the second says "Not on the list". |
| Reload the page | The same attempt, with less time left. |
| **Give up** | The full list with the missed names marked, the source line, **Share result** and the leaderboard. |
| On a phone, type a name | The keyboard does not cover the box. This was not tested on a real phone. |
| **Who's that player?** and a card in **Collection** | Headshots show, a missing photo is a silhouette. |
| **Dream Team** spin draft, a Double spin | One button spins both wheels together. |
| **Battles** | The same squad builder as Season, with **Generate my best lineup**. |

### N6. Undo

First try the flag: remove `rollcall` from `FEATURES` on Render, save and deploy. Attempts and rewards stay.

To undo the whole release, keep the database files and leave `rollcall_attempts` where it is: the old code ignores
it. Do not run `alembic downgrade`. If the upgrade itself fails, restore the `pg_dump` of N1.

```powershell
git checkout main
git pull
git checkout -b undo-v1.8.0
git revert --no-commit v1.7.0..v1.8.0
git checkout v1.8.0 -- backend/migrations backend/app/db
git commit -m "revert: go back to v1.7.0"
git push -u origin undo-v1.8.0
gh pr create --fill
```

Merge it with the command in `CLAUDE.md`.

## O. Turn on v1.9.0

Do this after section N. Vercel and Render deploy `main` by themselves, so the new name and screens are probably live
already. There is **no database migration** and no new table, so there is nothing to lock. Plan about 20 minutes.

### O1. Back up

Use either command from section F: `python -m backup` (no Docker) or `pg_dump` (Docker). For the first one:

1. Do steps 1 and 2 of section A. First run `git pull` in the project folder.
2. In the `backend` folder:

   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe -m backup
   ```

   The first line must name the Supabase host, not `localhost`. The last lines show the row total and the file in your
   home folder. The file holds password hashes: keep it private. There is no restore tool.

### O2. Reload the pictures

In the same window:

```powershell
.\.venv\Scripts\python.exe -m ingest
Remove-Item Env:DATABASE_URL
```

It takes one to two minutes and the last line starts with `loaded`. This empties the old portrait links: a player
without an NFL headshot now shows the silhouette. Then close the window.

### O3. Keep the site warm

A GitHub Actions workflow (`keepalive`) can request your site every 10 minutes, so the free API server does not fall asleep. It does nothing until you set one repository variable. Either run this, with your own two addresses:

    gh variable set KEEPALIVE_URLS --body "https://YOUR-API.onrender.com/health https://YOUR-SITE.vercel.app/"

or click: GitHub repository, **Settings**, **Secrets and variables**, **Actions**, the **Variables** tab, **New repository variable**, name `KEEPALIVE_URLS`, value the two addresses separated by a space. To check: **Actions**, **keepalive**, **Run workflow**; the log shows `200` for each. To stop: delete the variable.

What to expect:

- `/health` also runs one tiny read on the database, so the database counts as active.
- GitHub runs schedules late when it is busy, sometimes by more than 15 minutes, so the server can still sleep now and then. The loading screen covers that.
- GitHub turns scheduled workflows off after 60 days with no repository activity. Turn it on again under **Actions**, **keepalive**, **Enable workflow**.
- Render's free monthly hours are enough for one service that is always awake, not for several.
- An external uptime monitor that requests `/health` every 10 minutes is an alternative; set it to send GET requests, not HEAD.

Then run `gh variable list`: it must show `KEEPALIVE_URLS`.

### O4. Check the live site

Open the site in a private window.

| Do this | What to see |
|---|---|
| Home | The name **4th & Knowledge**, a footer saying it is fan-made, and **Privacy**. |
| `https://YOUR-API.onrender.com/health` | `"status":"ok"`, `"version":"1.9.0"`, `"migration":"0020"`. |
| Open the site after a quiet spell, with keep-alive off | A loading screen with words, then the home page. |
| **Roll Call** (if its flag is on) | 5:00 on the clock, a **Hint** button, slots that flip when you name someone. |
| Open a card in **Collection** | A headshot or the silhouette, and no photo credit line. |
| Paste the address into LinkedIn's Post Inspector | Title, description and a drawn picture. |
| On your phones | Work through docs/phone-check.md. Real phones were not tested by the build. |

Then read docs/LAUNCH-CHECKLIST.md before you post.

### O5. Undo

Keep-alive: delete the `KEEPALIVE_URLS` variable. The code: there are no new tables, so a revert is enough.

```powershell
git checkout main
git pull
git checkout -b undo-v1.9.0
git revert --no-commit v1.8.0..v1.9.0
git commit -m "revert: go back to v1.8.0"
git push -u origin undo-v1.9.0
gh pr create --fill
```

Merge it with the command in `CLAUDE.md`. The old portraits come back with the next `python -m ingest` of the reverted
code. Do not run `alembic downgrade`.
