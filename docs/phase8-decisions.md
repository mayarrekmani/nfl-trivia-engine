# Phase 8 decisions

| ID | Decision | Why |
|---|---|---|
| PD0 | Phase 8 requirements start at R800, not R700 | R700-R711 are Phase 7's |
| PD1 | QA7_PROMPT.md was not in the project folder, so M0 ran a 24-check list derived from QA6_PROMPT.md, extended to v1.5.0 (kept in qa-output/, not committed) | The run is unattended; the owner can rerun their own list later |
| PD2 | "New!" tags show only after the player has finished a round | On a first visit every tile carried one, so it said nothing |
| PD3 | One header pattern: three groups (Play, Collect, Compete) as lists on wide screens and inside Menu on phones; no bottom bar | The score bar already owns the bottom of a phone screen |
| PD4 | Vibrate moved from the status strip into the menu | It is a setting, and the strip needed the room for coins, daily run and packs |
| PD6 | Daily goals are picked per day, the same for everyone, and pay coins only; no new table, the wallet's unique (reason, ref) makes a claim once | A per-player pick would let a guest claim one set and then, after signing up, another |
| PD5 | Duplicates stay as they are: nothing converts without the player choosing it (docs/game-design.md). The reveal now says which cards are duplicates and what each would give | Auto-conversion would discard cards the player may want to keep |
| PD7 | Counters hold only what the game's rows cannot tell; first rounds, returns, depth, coins and packs are computed by `report` from existing rows. Until migration 0018 runs, nothing is counted and nothing breaks | No duplicated data, and main deploys before the owner migrates |
