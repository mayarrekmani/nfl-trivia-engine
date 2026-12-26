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
| HU-201 | #163 | Visual design system | P0 | 5 | Done | a11y.spec.ts (R38, R911), design.spec.ts | Closed in N1 |
| HU-202 | #164 | Reusable components | P0 | 5 | Done | /dev/components, design-system.md, a11y.spec.ts R911 | Closed in N1 |
| HU-203 | #165 | Game hub with one Play action | P0 | 3 | Done | hub.spec.ts R810 R910, ITERATION-2.md | Closed in N1 |
| HU-204 | #166 | Consistent navigation | P0 | 3 | Done | nav.spec.ts R812 R914 | Closed in N1 |
| HU-205 | #167 | Responsive layouts | P0 | 5 | Done | responsive.spec.ts in chromium, firefox, webkit, phone | Closed in N1 |
| HU-206 | #168 | Progression display | P1 | 2 | Done | Hub.tsx XP and next reward from the server | Closed in N1 |
| HU-207 | #169 | Screen transitions | P2 | 2 | Done | transitions.spec.ts, reduced-motion rule | Closed in N1 |
| HU-301 | #170 | Mode and difficulty selection | P0 | 3 | Done | Start screens say mode and level; edges R921 | Built in N2 |
| HU-302 | #171 | Unified question screen | P0 | 5 | Done | edges R922, responsive.spec.ts | Built in N2 |
| HU-303 | #172 | Answer feedback | P0 | 3 | Done | summary.spec R820, sound, transitions | Verified in N2 |
| HU-304 | #173 | Server-side checking and scoring | P0 | 5 | Done | test_leak, test_forgery, test_replay | Verified in N2 |
| HU-305 | #174 | Round progression | P0 | 3 | Done | edges R925, R910 | Built in N2 |
| HU-306 | #175 | End-of-round summary | P0 | 3 | Done | test_R926, Endless run summary | Built in N2 |
| HU-307 | #176 | Errors and edge cases | P0 | 5 | Done | edges R927, useAct retry | Built in N2 |
| HU-308 | #177 | Question quality controls | P1 | 5 | Done | test_reports, question_reports, 0019 | Built in N2 |
| HU-401 | #178 | Reliable currency ledger | P0 | 5 | Done | test_ledger.py | Tests added |
| HU-402 | #179 | Pack shop | P0 | 3 | Done | test_packs R231, packs.spec.ts | Already built |
| HU-403 | #180 | Pack purchase flow | P0 | 3 | Done | GET /packs/opening, packs.spec R933 | Built in N3 |
| HU-404 | #181 | Pack opening and reveal | P0 | 3 | Done | packs.spec R830 R831 | Already built |
| HU-405 | #182 | Card design and detail view | P0 | 3 | Done | flip.spec, ultimate.spec | Already built |
| HU-406 | #183 | Collection | P0 | 3 | Done | Team filter and sort, album.spec R936 | Built in N3 |
| HU-407 | #184 | Card stat rules | P1 | 3 | Done | test_card_balance, balance.md | Added in N3 |
| HU-501 | #185 | XP and level curve | P0 | 3 | Done | tuning.py, game-design.md, test_R941 | Built in N4 |
| HU-502 | #186 | Level-up rewards and claiming | P0 | 5 | Done | POST /progress/gifts/claim, test_R942 | Built in N4 |
| HU-503 | #187 | Daily Ultimate Run | P0 | 8 | Done | Toronto reset, tie-break, test_R943 | Built in N4 |
| HU-504 | #188 | Daily objectives | P0 | 3 | Done | test_objectives (R841) | Already built |
| HU-505 | #189 | Streaks and records | P1 | 3 | Done | Longest day streak, days played | Built in N4 |
| HU-506 | #190 | Leaderboard presentation | P0 | 3 | Done | Boards, test_R946 | Verified in N4 |
| HU-507 | #191 | Progression dashboard | P0 | 3 | Done | Hub: level, XP, goals, streak, records, collection | Built in N4 |
| HU-601 | #192 | Battle setup and hidden opponent | P0 | 5 | Done | test_battles.py R951 R691, game-design "Card battles" | Closed in N5 |
| HU-602 | #193 | Reveal and comparison | P0 | 3 | Done | battles.spec.ts, recap.spec.ts, tie rule on screen | Closed in N5 |
| HU-603 | #194 | Battle results and history | P1 | 2 | Done | test_battles.py R953, recap.spec.ts | Closed in N5 |
| HU-604 | #195 | Eight-slot squad | P0 | 3 | Done | test_squad.py R240 (slots, ownership, duplicates, positions) | Closed in N5 |
| HU-605 | #196 | Drag and drop squad | P0 | 5 | Done | squad.spec.ts R680 R955 | Closed in N5 |
| HU-606 | #197 | Season simulation | P0 | 3 | Done | test_season.py R956 R514 | Closed in N5 |
| HU-607 | #198 | Clutch questions | P0 | 3 | Done | test_season.py R957, test_clutch.py, game-design "Clutch moments" | Closed in N5 |
| HU-608 | #199 | Fairness and balance review | P0 | 5 | Done | test_balance.py, docs/balance.md | Closed in N5 |
