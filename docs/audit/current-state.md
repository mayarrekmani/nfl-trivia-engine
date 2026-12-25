# Current-state audit (HU-101), 2026-12-25, v1.6.0

Local build with real data, Chromium, 1280 px and 360 px. Screenshots are on the owner's machine (`qa-output/phase9/shots/`, not committed).
No route scrolls sideways at 360 px. Heights are phone page heights.

| Route | What it does | Status | Note | Phone px |
|---|---|---|---|---|
| `/` | Hub: Play, mode tiles, goals, records, quests | Partial | Play goes to a random mode, not Endless | 4043 |
| `/who` | Name the player from a headshot | Working | Reload drops the open round back to setup | 843 |
| `/roulette` | Name players over a stat line | Working | Same reload behaviour | 1132 |
| `/detective` | Name the player from clues | Working | Same reload behaviour | 740 |
| `/dreamteam` | Spin draft or classic lineup | Partial | Reload loses the draft | 1124 |
| `/grid` | 3x3 grid | Partial | Reload loses the grid; offline error has no retry button | 850 |
| `/connections` | Four players, one link | Partial | Offline error has no retry button | 778 |
| `/endless` | Three lives, mixed questions | Partial | Reload abandons the run; offline error has no retry button | 825 |
| `/daily` | Ultimate Run, daily Grid and Connections links | Partial | Run resumes after reload. Reset is New York time; ties share a rank | 1050 |
| `/leaderboard` | Daily and all-time boards | Partial | No published tie-break; retired Roulette still listed live | 861 |
| `/hall` | Records and history | Working | History is per browser session | 998 |
| `/packs` | Shop, odds, waiting packs, reveal | Working | A paid pack not shown before a reload cannot be reopened (cards are still granted) | 2982 |
| `/collection` | Album with filters | Partial | No team filter; large layout shift | 1718 |
| `/cards` | Redirects to Collection | Working | Layout shift 0.86 on the way (dev build) | 1718 |
| `/squad`, `/season` | One page: squad builder and season | Working | | 1522 |
| `/battles` | Campaign ladder and online or practice battles | Working | Hand is below the fold on phones | 2038 |
| `/account` | Sign up, log in, delete | Working | | 932 |
| `/profile` | Avatar, difficulty, trophies | Partial | 9,000 px tall on a phone | 9166 |
| `/s/[id]` | Shared result | Working | Covered by e2e | |
| unknown | 404 page | Working | | 740 |

Missing: question reporting, level-reward claiming, a dev components page, a one-screen progression dashboard, `review_scores`, image-source document.
