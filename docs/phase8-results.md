# Phase 8 results (v1.6.0, 2026-12-24)

## Before and after
Before: live v1.5.0 (docs/phase8-discovery.md). After: the live site running the Phase 8 code, measured as a guest (the baseline sweep used a new account), same button and height code, Lighthouse desktop preset. One machine, a few runs: read the timings as rough.

| Measure | Before | After | Verdict |
|---|---|---|---|
| Clicks, home to first answered question | 4 | 3 | Better |
| Play or Start round to first question | 2.7 s | 0.8-0.9 s | Better |
| Home load, first visit | about 2.3 s | 3.1 s phone, 6.8 s desktop (one cold hit each) | Not shown to be better |
| Distinct button styles, desktop main areas | 10 | 10 | Not improved: shared tokens changed the look, not the count (tabs, tiles and text buttons count too) |
| Phone page height: home | 3513 px | 3724 px | Worse: goals and records were added |
| Phone page height: packs, battles, profile | 2671, 2625, 8911 px | 2887, 2702, 8913 px | Not improved |
| Lighthouse accessibility (home, /who, /packs) | 100 | 100 | Same |
| Lighthouse performance (home, /who, /packs) | 100, 100, 96 | 50-85, 60-85, 60-83 | Worse or noise: blocking time ranged from 0 to 9,930 ms between identical runs |
| Largest contentful paint, home and /packs | 0.9 s, 2.7 s | 0.2-0.3 s, 0.6 s | Better |
| Layout shift, home | 0.038 | 0.06-0.21 | Worse (backlog). A 0.30 shift from the desktop scrollbar was found here and fixed (#154) |
| Transferred, home | 305 KiB | 395-430 KiB | Worse |
| Server errors during the walk | 0 | 0 | Same |

## Playthroughs
The Playwright suite runs every mode at 1440 px and 360 px against a local build, including the new player (`newplayer.spec.ts`), daily goals, packs, battle and season recaps, keyboard and reduced motion. It passes in CI on main.

## What each area got
| Area | Evidence |
|---|---|
| Hub and design system | docs/sprints/SPRINT-1.md |
| Trivia feedback and round summaries | docs/sprints/SPRINT-2.md |
| Pack flow | docs/sprints/SPRINT-3.md |
| Progression and daily goals | docs/sprints/SPRINT-4.md |
| Competitive recaps | docs/sprints/SPRINT-5.md |
| Guided first session and counters | docs/sprints/SPRINT-6.md |

Screenshots named in the sprint files are kept on the owner's machine (qa-output/, not committed). Whether players feel the difference is unknown until docs/PLAYTEST.md is run and the counters have data.
