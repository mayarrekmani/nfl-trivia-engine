# Before posting the link

1. **Site awake.** Open https://nfl-trivia-engine.vercel.app in a private window. The home page loads and **Play** starts.
2. **Keep-alive on.** `gh variable list` shows `KEEPALIVE_URLS`, and the latest **keepalive** run under GitHub, Actions is
   green (docs/DEPLOY-STEPS.md, section O).
3. **Backup taken.** `python -m backup` in `backend/` with the live `DATABASE_URL`; the first line must name the live
   host, not `localhost`. Keep the file private.
4. **Phone check done.** docs/phone-check.md on a real iPhone and a real Android phone.
5. **Name check.** Search the web and the app stores for "4th & Knowledge" once more; nothing here did a trademark search.
6. **Database size.** Supabase, your project, **Reports**, **Database**: note the size, and compare it with your plan's
   limit so you can see growth after the post.
7. **Link preview.** Paste the link into LinkedIn's Post Inspector: the title, description and drawn picture show.
8. **Roll Call.** If you turn it on, read docs/rollcall-puzzles.md first.

## Draft post

> I built a football trivia and card game as a personal project: 4th & Knowledge.
>
> Every question is built from real NFL data: statistics from the open nflverse project, plus Wikipedia's All-Pro lists
> for some roll calls. The server checks every answer.
> There are daily challenges, a timed roll call, collectible cards and card battles. No email, no ads, nothing to buy.
>
> I built it with Claude Code, with written requirements, tests and CI for each step.
>
> It runs on free hosting, so the first load can take up to a minute. It is a fan project, not affiliated with the NFL.
> I would like to hear what breaks or what is confusing.
>
> https://nfl-trivia-engine.vercel.app
