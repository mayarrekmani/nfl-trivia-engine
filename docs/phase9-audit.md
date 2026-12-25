# Phase 9 audit (traceability)

Status: Done, Partial, Missing, Broken or Blocked. Filled from the N0 audit and updated after each milestone.

| HU | Issue | Title | Priority | Points | Status | Evidence | Action |
|---|---|---|---|---|---|---|---|
| HU-101 | #156 | Inventory every route and mode | P0 | 3 | Done | docs/audit/current-state.md | Closed in N0 |
| HU-102 | #157 | New-player journey to the first pack | P0 | 3 | Done | docs/audit/journey.md | Closed in N0 |
| HU-103 | #158 | UX and visual consistency review | P0 | 3 | Done | docs/audit/ux-review.md | Closed in N0 |
| HU-104 | #159 | Technical assessment | P0 | 5 | Done | docs/audit/technical.md, test_forgery.py | Closed in N0 |
| HU-105 | #160 | Bug and edge-case sweep | P0 | 5 | Done | docs/audit/bugs.md | Closed in N0 |
| HU-106 | #161 | Baseline for success metrics | P1 | 3 | Done | docs/audit/baseline.md | Closed in N0 |
| HU-107 | #162 | Prioritised backlog and Sprint 1 objectives | P0 | 2 | Done | docs/audit/backlog.md | Closed in N0 |
| HU-201 | #163 | Visual design system | P0 | 5 | Partial | docs/design-system.md, a11y.spec.ts | Fix U1, U5, U6 |
| HU-202 | #164 | Reusable components | P0 | 5 | Partial | globals.css, design.spec.ts | Add loading states and /dev/components |
| HU-203 | #165 | Game hub with one Play action | P0 | 3 | Partial | Hub.tsx picks a random mode | Play into Endless, one progression panel |
| HU-204 | #166 | Consistent navigation | P0 | 3 | Partial | SiteHeader, nav.spec.ts | Check current location and Back |
| HU-205 | #167 | Responsive layouts | P0 | 5 | Partial | mobile.spec.ts, no sideways scroll | 44 px targets, Firefox and WebKit |
| HU-206 | #168 | Progression display | P1 | 2 | Partial | XpBar.tsx | Preview next reward |
| HU-207 | #169 | Screen transitions | P2 | 2 | Partial | transitions.spec.ts | Verify reduced motion on every screen |
| HU-301 | #170 | Mode and difficulty selection | P0 | 3 | Partial | SetupForm, DifficultyPicker | One picker with explanation |
| HU-302 | #171 | Unified question screen | P0 | 5 | Partial | play layout class, summary.spec.ts | Unify setup and question layout |
| HU-303 | #172 | Answer feedback | P0 | 3 | Partial | Reveal.tsx, sound.spec.ts, R820 | Verify every mode |
| HU-304 | #173 | Server-side checking and scoring | P0 | 5 | Partial | test_leak.py, test_forgery.py | Attack each mode |
| HU-305 | #174 | Round progression | P0 | 3 | Partial | B1, B2 | Resume or end cleanly |
| HU-306 | #175 | End-of-round summary | P0 | 3 | Partial | test_summary.py, summary.spec.ts | Missed answers review |
| HU-307 | #176 | Errors and edge cases | P0 | 5 | Partial | B3, B8, errors.spec.ts | Retry everywhere |
| HU-308 | #177 | Question quality controls | P1 | 5 | Missing | no question_reports table | Build |
| HU-401 | #178 | Reliable currency ledger | P0 | 5 | Partial | wallet_ledger unique ref, test_packs.py | Parallel and reconciliation tests |
| HU-402 | #179 | Pack shop | P0 | 3 | Partial | packs page, t.PACKS | Verify shortfall text and odds |
| HU-403 | #180 | Pack purchase flow | P0 | 3 | Partial | PackOpening idempotency key | Recover an unshown paid pack |
| HU-404 | #181 | Pack opening and reveal | P0 | 3 | Partial | Opening.tsx, packs.spec.ts | Verify rarity effects and duplicate marks |
| HU-405 | #182 | Card design and detail view | P0 | 3 | Partial | PlayingCard, flip.spec.ts | Verify detail fields |
| HU-406 | #183 | Collection | P0 | 3 | Partial | Album.tsx | Team filter and sort |
| HU-407 | #184 | Card stat rules | P1 | 3 | Partial | catalogue/stats.py, game-design.md | Distribution check in balance.md |
| HU-501 | #185 | XP and level curve | P0 | 3 | Partial | engine/tuning.py, game-design.md | Verify and test the curve |
| HU-502 | #186 | Level-up rewards and claiming | P0 | 5 | Missing | gifts.settle pays automatically | Claim flow |
| HU-503 | #187 | Daily Ultimate Run | P0 | 8 | Partial | daily.spec.ts; New York reset, shared ties | Toronto reset, tie-break, simulated clock |
| HU-504 | #188 | Daily objectives | P0 | 3 | Partial | nfl/today.py, test_objectives.py | Reset at the shared time |
| HU-505 | #189 | Streaks and records | P1 | 3 | Partial | progress.play_day, records | Days played and plain rules |
| HU-506 | #190 | Leaderboard presentation | P0 | 3 | Partial | boards.py, test_leaderboard.py | Publish tie-break, privacy test |
| HU-507 | #191 | Progression dashboard | P0 | 3 | Partial | Today.tsx and Hub panels | One view |
| HU-601 | #192 | Battle setup and hidden opponent | P0 | 5 | Partial | battles.py, test_pvp.py | Written rules and matching |
| HU-602 | #193 | Reveal and comparison | P0 | 3 | Partial | Arena, recap.spec.ts | Show the tie rule |
| HU-603 | #194 | Battle results and history | P1 | 2 | Partial | battles.recent, recap.spec.ts | Verify recap fields |
| HU-604 | #195 | Eight-slot squad | P0 | 3 | Partial | squad.py, test_squad.py | Verify slot rules |
| HU-605 | #196 | Drag and drop squad | P0 | 5 | Partial | SquadBuilder.tsx pointer drag and tap | Keyboard and invalid-drop text |
| HU-606 | #197 | Season simulation | P0 | 3 | Partial | season.py, test_season.py | Resume and strength test |
| HU-607 | #198 | Clutch questions | P0 | 3 | Partial | test_clutch.py | Refresh cannot reroll |
| HU-608 | #199 | Fairness and balance review | P0 | 5 | Partial | docs/balance.md | Win rates by rarity and stat, matched target |
