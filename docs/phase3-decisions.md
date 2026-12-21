# Phase 3 decisions

| # | Decision | Instead of | Why |
|---|---|---|---|
| A1 | Anonymous progress is a server row; the browser keeps only its secret ID | A progress blob in localStorage | XP cannot be edited, replayed or forked in the browser, and no signing secret is needed |
| A2 | XP is claimed per finished round through `POST /progress/claim` | Adding XP to every mode's response | One idempotent path for all modes; the client sends only the round ID |
| A3 | A player could leave a lost round unclaimed to keep the XP streak | Settling inside every round-ending endpoint | The streak only multiplies XP (at most x2, under daily caps); no ranked board uses it |
| A4 | Signing up imports this browser's progress automatically | A separate import button | It can happen only once, and a new account has nothing to conflict with |
