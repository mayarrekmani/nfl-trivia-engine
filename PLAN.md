# PLAN

Order follows the brief: data, then question generation, then interface. Each milestone runs the loop in
CLAUDE.md: failing tests, implementation, full gate, review, safety scan, push.

| Milestone | Scope | Requirements | Owners and directories |
|---|---|---|---|
| M1 | Scaffold, CI, docker-compose, SQLAlchemy models for all 11 tables | R40 (layout) | devops: `.github/`, `docker-compose.yml`; backend: `backend/app/db/`; frontend: `frontend/` scaffold |
| M2 | nflverse ingestion: players, teams, season stats, team history, games, headshot URLs | R24, R28, R30 | data-engineer: `backend/ingest/`, `docs/data-sources.md` |
| M3 | Career aggregation, participation rule, cutoffs, data-quality tests | R25-R29 | data-engineer: `backend/ingest/`, `docs/data-rules.md`; tester: `backend/tests/data/` |
| M4 | Challenge generator and answer validation | R3, R8-R10, R16, R20-R23 | backend: `backend/app/nfl/`, `backend/app/engine/`; tester: `backend/tests/unit/` |
| M5 | FastAPI endpoints, no answer-key leakage | R31-R37 | backend: `backend/app/api/`; tester: `backend/tests/api/` |
| M6 | Mode 1 end to end | R1-R7 | backend: `backend/app/`; frontend: `frontend/app/who/`; tester: `frontend/e2e/` |
| M7 | Mode 2 end to end | R8-R13 | frontend: `frontend/app/roulette/`; tester: `frontend/e2e/` |
| M8 | Mode 3 wheels, rerolls, range | R14-R16 | backend: `backend/app/nfl/`; frontend: `frontend/app/wheels/` |
| M9 | Scoring, streaks, timer bonus, history, design polish | R17-R19, R38, R39 | backend: `backend/app/engine/`; frontend: `frontend/` |
| M10 | Full QA, README, deployment docs, clean-clone test, release | all | tester, reviewer, devops |

## Structure
- `backend/ingest/`: download, transform, load. Never imported by the API.
- `backend/app/engine/`: sport-neutral sessions, scoring, timers.
- `backend/app/nfl/`: NFL categories, difficulty, generation, validation.
- `backend/app/api/`: HTTP only.
- `backend/app/db/`: models and engine.
- `frontend/`: Next.js app and Playwright e2e tests.

Phase 2 modes plug in as new generators beside `backend/app/nfl/`; nothing is built for them now.

# Phase 2

One branch `phase2/pN-name` and one PR per milestone; squash-merge after CI passes. Loop: PHASE2_PROMPT section 5.

| Milestone | Scope | Requirements | Directories |
|---|---|---|---|
| P1 | Alembic baseline, feature flags, daily date/seed, share table | R41-R43 | `backend/app/`, `backend/migrations/`, `docs/` |
| P2 | Tackles and forced fumbles, fantasy points; defensive categories | R44, R45 | `backend/ingest/`, `backend/app/nfl/` |
| P3 | Career Detective, draft and college data | R46-R49 | `backend/app/nfl/detective.py`, `frontend/app/detective/` |
| P4 | Dream Team Builder | R50-R53 | `backend/app/nfl/dreamteam.py`, `frontend/app/dreamteam/` |
| P5 | Grid | R54, R55 | `backend/app/nfl/grid.py`, `frontend/app/grid/` |
| P6 | Daily challenge, streaks, share cards | R56-R59 | `backend/app/nfl/daily.py`, `frontend/app/daily/`, `frontend/app/s/` |
| P7 | Progressive reveal, sound, haptics, wheel polish | R60, R61 | `frontend/` |
| P8 | Accounts and leaderboard, security review | R62-R65 | `backend/app/accounts/`, `frontend/app/account/` |
| P9 | Awards, only with a legitimate source | R66 | |
| P10 | QA, accessibility, README, clean clone, v1.1.0 | all | |

# Phase 3

One branch `phase3/gN-name` and one PR per milestone; squash-merge with the noreply author after CI passes. Loop: PHASE3_PROMPT section 5.

| Milestone | Scope | Requirements | Directories |
|---|---|---|---|
| G1 | Progression engine, schema, tuning module, flags, reward pipeline | R100-R105 | `backend/app/engine/`, `backend/app/api/progress.py`, `backend/migrations/`, `frontend/lib/progress.ts` |
| G2 | Arcade hub, HUD, juice, sounds, surprise rounds | R106-R110 | `frontend/` |
| G3 | Dream Team spin draft | R111, R112 | `backend/app/nfl/dreamspin.py`, `frontend/app/dreamteam/` |
| G4 | Endless | R113 | `backend/app/nfl/endless.py`, `frontend/app/endless/` |
| G5 | Avatar, profile | R114 | `frontend/components/avatar/`, `frontend/app/profile/` |
| G6 | Achievements, quests | R115, R116 | `backend/app/engine/`, `frontend/` |
| G7 | Cards and collection | R117 | `backend/app/nfl/cards.py`, `frontend/app/cards/` |
| G8 | Connections | R118 | `backend/app/nfl/connections.py`, `frontend/app/connections/` |
| G9 | New challenge types | R119 | `backend/app/nfl/` |
| G10 | Hall of Fame, tuning, accessibility, README, v1.2.0 | R120 | all |

# Phase 4

One branch `phase4/hN-name` and one PR per milestone; squash-merge with the noreply author after CI passes. Loop: PHASE4_PROMPT section 4. Decisions: docs/phase4-decisions.md.

| Milestone | Scope | Requirements | Directories |
|---|---|---|---|
| H1 | Favorite team and jersey number fix (no flag) | R200-R202, R253 | `frontend/app/profile/`, `backend/app/api/avatar.py`, `backend/app/engine/avatar.py` |
| H2 | Fame score, tiers, migration | R210-R212 | `backend/fame/`, `backend/ingest/`, `backend/migrations/` |
| H3 | Difficulty in every mode | R213-R215 | `backend/app/nfl/`, `backend/app/api/`, `frontend/` |
| H4 | Card schema, catalogue, photos, card component | R220-R224, R252 | `backend/catalogue/`, `backend/photos/`, `frontend/components/card/` |
| H5 | Collection, starter grant, earned cards | R225, R226 | `backend/app/nfl/`, `backend/app/api/`, `frontend/app/collection/` |
| H6 | Coins, ledger, packs | R230-R232 | `backend/app/`, `frontend/app/packs/` |
| H7 | Duplicates, upgrades, rewards | R233, R234 | same as H6 |
| H8 | Squad builder | R240, R241 | `backend/app/`, `frontend/app/squad/` |
| H9 | Performance, phones, docs, v1.3.0 | R250, R251 | all |

# Phase 5

One branch `phase5/jN-name` and one PR per milestone; squash-merge with the noreply author after CI passes. Loop: PHASE5_PROMPT section 3. Decisions: docs/phase5-decisions.md.

| Milestone | Scope | Requirements |
|---|---|---|
| J1 | Integrity and answer leaks | R301, R302, R303 |
| J2 | Packs and coins | R304, R305, R306 |
| J2b | Cards only from packs, card-use bonus | R323, R324, R325 |
| J3 | Cards, ratings, catalogue, squad | R307, R308, R309, R310, R311, R312 |
| J4 | Gameplay correctness and wording | R313, R314, R315, R316, R317, R318, R319 |
| J5 | Layout | R320 |
| J5b | A real, visible wheel | R326, R327 |
| J5c | Remove NFL Roulette and image blur | R328, R329 |
| J6 | Card polish | R321 |
| J6b | Sticker-album Collection | R330 |
| J7 | Release v1.3.1 | R322 |


# Phase 6

One branch `phase6/kN-name` and one PR per milestone; squash-merge with the noreply author after CI passes. Loop: PHASE6_PROMPT section 7. Decisions: docs/phase6-decisions.md.

| Milestone | Scope | Requirements |
|---|---|---|
| K1 | Shared engine: power, opponents, simulation, boosts, auto-fill | R500-R504 |
| K2 | Season server, migration 0013, rewards, caps | R510-R514 |
| K3 | Season interface, hub, Hall of Fame trophy | R515, R516 |
| K4 | Battles server, migration 0014, rewards | R520-R522 |
| K5 | Battles interface | R523 |
| K6 | Achievements, playthroughs, docs, v1.4.0 | R530, R531 |

# Phase 7

One branch `phase7/lN-name` and one PR per milestone; loop in PHASE7_PROMPT section 3. Decisions: docs/phase7-decisions.md.

| Milestone | Scope | Requirements |
|---|---|---|
| L1 | Bug fixes, QA leftovers, economy | R600, R601, R602, R603, R604, R605, R606, R607 |
| L2 | Name, home page, how-to | R610, R611, R612 |
| L3 | Smoother transitions | R620, R621 (R630 moved to L4) |
| L4 | Card stats and rating | R640, R641, R642, R643 |
| L5 | Dream Team upgrades | R650, R651, R652 |
| L6 | Grid upgrades | R660, R661, R662 |
| L7 | Packs, collection, cleanup | R670, R671, R672, R673 |
| L8 | Season mode rebuild | R680, R681, R682, R683, R684 |
| L9 | Card battles, SuperCard style | R690, R691, R692, R693, R694, R695 |
| L10 | Daily Ultimate Run | R700, R701, R702, R703 |
| L11 | Checks and release | R710, R711 |

# Phase 8: Product experience overhaul (v1.6.0)

One branch `phase8/mN-name` and one PR per milestone; loop in PHASE8_PROMPT section 3. Each is a sprint with docs/sprints/SPRINT-N.md. Decisions: docs/phase8-decisions.md and docs/product-decisions.md. No new game modes.

| Milestone | Sprint goal | Backlog | Requirements |
|---|---|---|---|
| M0 | Discovery: live QA, journey, baseline (docs only) | | R800 |
| M1 | What QA found is fixed | | R801 |
| M2 | Huddle Up feels like one game | HU-01, HU-02 | R810-R812 |
| M3 | Trivia is satisfying from start to finish | HU-03 | R820-R822 |
| M4 | Rewards are exciting and understandable | HU-04 | R830-R832 |
| M5 | The next meaningful goal is always visible | HU-05, HU-06 | R840-R842 |
| M6 | Card strategy and outcomes are understandable | HU-07 | R850-R852 |
| M7 | A guided first session, measured in aggregate | | R860-R862 |
| M8 | Release v1.6.0 | | R870 |

# Phase 9: Roadmap iterations (v1.7.0)

One branch `phase9/nN-name` and one PR per milestone; loop in PHASE9_PROMPT section 4. Sprint files are docs/sprints/ITERATION-N.md, traceability is docs/phase9-audit.md, decisions are docs/phase9-decisions.md and docs/product-decisions.md. No new game modes.

| Milestone | Goal | Requirements |
|---|---|---|
| N0 | Iteration 1: Discovery and current-state audit | R901, R902, R903, R904, R905, R906, R907 |
| N1 | Iteration 2: Game Foundation | R910, R911, R912, R913, R914, R915, R916, R917 |
| N2 | Iteration 3: Core Gameplay | R921, R922, R923, R924, R925, R926, R927, R928 |
| N3 | Iteration 4: Rewards and Collection | R931, R932, R933, R934, R935, R936, R937 |
| N4 | Iteration 5: Progression and Retention | R941, R942, R943, R944, R945, R946, R947 |
| N5 | Iteration 6: Competitive Experience | R951, R952, R953, R954, R955, R956, R957, R958 |
| N6 | Release and handoff (v1.7.0) | R960, R961, R962 |

# Phase 10: polish and Roll Call (v1.8.0)

One branch `phase10/pN-name` and one PR per milestone; loop in PHASE10_PROMPT.md. Decisions: docs/phase10-decisions.md. The only new mode is Roll Call.

| Milestone | Goal | Requirements |
|---|---|---|
| P0 | Kickoff (docs only) | |
| P1 | Headshots for everyone, no action shots | R1001-R1005 |
| P2 | Buttons instead of text links | R1011-R1014 |
| P3 | Battle lineup built like Season | R1021-R1025 |
| P4 | Double spin spins both wheels at once | R1031-R1034 |
| P5 | Roll Call daily mini game | R1041-R1050 |
| P6 | Release v1.8.0 | R1061-R1063 |

# Phase 11: launch readiness (v1.9.0)

One branch `phase11/qN-name` and one PR per milestone; loop in PHASE11_PROMPT.md. Decisions: docs/phase11-decisions.md. No new game modes.

| Milestone | Goal | Requirements |
|---|---|---|
| Q0 | Kickoff (docs only) | |
| Q1 | New name: 4th & Knowledge | R1101-R1103 |
| Q2 | Loading screen for the sleeping server | R1111-R1115 |
| Q3 | Keep-alive and `/health` | R1121-R1123 |
| Q4 | Roll Call: 5 minutes, timing help, new look | R1131-R1137 |
| Q5 | Headshots only | R1141-R1142 |
| Q6 | Phones and Safari | R1151-R1153 |
| Q7 | First-impression speed | R1161-R1162 |
| Q8 | Ready to share | R1171-R1173 |
| Q9 | Backup without Docker | R1181-R1182 |
| Q10 | Release v1.9.0 | R1191-R1193 |
