# Product decisions

From the owner's product document "Huddle Up Product Experience Review and Scrum Master Roadmap" (Phase 8).

| ID | Decision | Status |
|---|---|---|
| P1 | Primary identity: an NFL game universe centred on trivia, cards, squads and competition | Shipped in v1.6.0 (hub, shared design) |
| P2 | Clash Royale, WWE SuperCard and Clash of Clans inspire cohesion, hierarchy, feedback and progression only; no art, names, layouts, fonts, sounds or wording are copied | Held in v1.6.0 |
| P3 | Immediate scope: experience overhaul before more game modes | Done: no new mode |
| P4 | Delivery: incremental sprints, one per milestone | Done (docs/sprints/) |
| P5 | Success means activation, completion, repeat play and reward-loop engagement; a baseline is needed before any numeric target | Open: counters shipped; targets wait for data (needs DEPLOY-STEPS L) and the playtest |

## Phase 9 (roadmap: six iterations, v1.7.0)

| ID | Decision | Status |
|---|---|---|
| P6 | Phase 9 requirements are numbered R900+, because Phase 8 already used R800-R870 | Logged |
| P7 | The hub's Play button always starts an Endless run with 3 lives at the remembered difficulty (new players: Easy), from one constant; the Ultimate Run stays Hard, ranked and separate | N1 |
| P8 | One daily reset for the whole game: 00:00 America/Toronto, enforced by the server | N4 |
| P9 | Toronto and New York share their offset and clock changes, so stored days keep their meaning and nothing is migrated | N4 |
| P10 | Level rewards are claimed, not paid by themselves. Levels already paid stay paid | N4 |
| P11 | Battles: the player calls one of two offered stats, then both commit a card; the opponent may answer the stat, never the card. Each stat still comes once | N5 |
| P12 | The reveal is skippable by its own Next button, which is usable while the animation runs | N5 |
| P13 | Matching is tuned in the practice opponent (more rating) and its sharpness, not by handicapping the player | N5 |
| P14 | Coins stay uncapped (R601) although seasons and replays can be repeated; changing it needs the owner | N5 |

## Needs owner approval
- A daily limit on coins from repeat wins (P14). Today there is none, as R601 says.
- The two battle win rates outside 45-60% (docs/balance.md): tune after play data, or accept.
