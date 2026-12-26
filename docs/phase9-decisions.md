# Phase 9 decisions

| ID | Decision | Instead of | Why |
|---|---|---|---|
| N1-1 | Firefox, WebKit and the WebKit phone run the journey, layout, navigation, squad and Endless specs; the full suite runs in Chromium desktop and the 360 px touch project | Every spec in five projects | CI time would roughly triple for little extra signal |
| N1-2 | Play (hub and Packs page) is one constant, `PLAY`, that resumes the stored Endless run or starts one at the remembered difficulty, Easy for a new player | A setup screen first | R910 |
| N1-3 | The component examples page is `/dev/components`, 404 in production builds | Storybook | No new dependency |
| N2-1 | A report is one row per question: a question belongs to one player's session, so "once per player or session" is the primary key | A reporter column | No identifier stored |
| N2-2 | Difficulty stays a select on Who, Roulette, Detective and Connections and radios elsewhere; each now says what the level means | One control everywhere | Selects also offer Expert and Random |
| N2-3 | Classic Dream Team returns to setup on reload; the spin draft and the grid resume | Resume every mode | Classic is the secondary tab and ends cleanly |
| N6-1 | For the release, every journey spec also ran once in Firefox, WebKit and the WebKit phone; CI keeps the N1-1 subset | Change CI | Same reason as N1-1 |
