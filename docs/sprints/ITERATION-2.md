# Iteration 2 (N1): Game Foundation

**Sprint goal:** players immediately understand where to go, what to play and what they can work toward.

| ID | Estimate | Backlog bugs |
|---|---|---|
| HU-203 and the Play button (R910) | 3 | |
| HU-201 | 5 | U1, U6 |
| HU-202 | 5 | |
| HU-204 | 3 | |
| HU-205 | 5 | U10 |
| HU-206 | 2 | |
| HU-207 | 2 | |

**Definition of Ready:** stories and criteria in the GitHub issues; N0 audit done; no new designs needed; estimated.

**Definition of Done:** see "Evidence". No database change, so no backup or rollback note.

## Evidence
| ID | Evidence |
|---|---|
| R910 | `hub.spec.ts` R910, `newplayer.spec.ts`, `test_R910_state_hands_back_the_open_question_and_costs_no_life` |
| HU-201 | `a11y.spec.ts` (every screen, light and dark, plus R911); quest bars visible; battle button says why it is disabled |
| HU-202 | `/dev/components`, docs/design-system.md, R911 R912 in `a11y.spec.ts` |
| HU-203 | Play beside the Ultimate Run card, one progression panel, header items have words |
| HU-204 | `nav.spec.ts` R812, R914 |
| HU-205 | `responsive.spec.ts` at 360 and 1280 px in Chromium, Firefox, WebKit and a WebKit phone |
| HU-206 | Hub shows XP to the next level and the next level gift, both from the server |
| HU-207 | `transitions.spec.ts`; the global reduced-motion rule in `globals.css` |

## Review
Demo: open the game as a new visitor, press Play, answer, reload, go home, press Continue playing.
Measured results are in docs/phase9-results.md.

## Retrospective
- Keep: a test that measures every control on every screen found the small targets at once.
- Change: the footer caused most of the layout shift; check where the shift comes from before reserving space.
- Improvement: every new screen goes into the route list in `responsive.spec.ts`.
- Reviewer pass found a lost personal best, a resume with no retry and a missing R916 test; all fixed with tests.

## Needs owner approval
Nothing.

## Handoff to Iteration 3
Reload still loses Grid and Dream Team drafts (B2) and some offline errors have no retry (B3). Endless resume (`/endless/state` returns the open question) is the pattern to reuse.
