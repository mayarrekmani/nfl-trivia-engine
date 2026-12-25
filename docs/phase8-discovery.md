# Phase 8 discovery (Sprint 0, 2026-12-24, live v1.5.0)

Method: scripted Playwright walk as a new visitor at 1280x800 and 360x740, plus one Lighthouse run per page. It is one tester following a script, not user research: statements about what players feel are hypotheses until the protocol in M7 (docs/PLAYTEST.md) is run.

## Journey of a new visitor
| Step | What happens | Friction |
|---|---|---|
| Arrive | Seven-card walkthrough over the home page (Skip or Next) | Read or dismiss before seeing the game |
| Home | "Play random", difficulty, three groups of tiles, quests | No single obvious start; phone page is 3513 px tall |
| Start trivia | Tile, then setup form, then "Start round" | An extra setup screen before the first question |
| Answer | Four choices on Easy | A wrong choice stays clickable (QA bug 1) |
| XP and coins | "+100 XP", "+20 coins", level-up dialog, achievement toasts | Several overlays at once cover the result and "Next round" |
| Open a pack | Free Starter pack from the Packs page | Found through a small link on the home page |
| View cards | Full-screen reveal, link to the album | No NEW or duplicate marks, no "5 of 538" in the reveal |
| Return | Header logo to home | Nothing says what to do next |

## Friction, ranked
**P0** (blocks the sense of one game)
1. No hub: no primary action and no player status (coins are not on the home page at all).
2. 19 navigation links, two near-duplicates ("Cards", "Collection"), cryptic status strip.
3. Overlays stack after a round and hide the next action.
4. The round end has no single summary: XP, coins, level and pack progress are loose lines, then a long stats table.

**P1**
5. Wrong choice can be picked again.
6. Setup screen between the home tile and the first question.
7. Pack reveal does not say what is new, what it did to the collection, or the balance.
8. No daily goals; personal bests are thin ("Best round 0 XP").

**P2**
9. Phone battle: hand below the fold; no explanation of why a round was won.
10. "NEW!" on every tile.
11. Raw label "milestone", "Jersey number: 0", "1 days".

## Baseline
| Measure | Value |
|---|---|
| Home load, warm server | about 2.3 s; first load after sleep 33 s |
| Start round to first question | 2.7 s |
| Clicks, home to first answered question (new visitor) | 4: skip walkthrough, mode tile, Start round, answer |
| Distinct button and link-button styles on desktop main areas | 10 |
| Page height at 360 px: home, packs, battles, profile | 3513, 2671, 2625, 8911 px |
| Lighthouse home | performance 100, accessibility 100, FCP 0.9 s, LCP 0.9 s, TBT 50 ms, CLS 0.038, 305 KiB |
| Lighthouse /who | performance 100, accessibility 100, LCP 0.9 s, CLS 0, 263 KiB |
| Lighthouse /packs | performance 96, accessibility 100, LCP 2.7 s, 255 KiB |
| Walkthrough outcome | First round, Starter pack and cards reached; no dead end; no 5xx |

## Product-document hypotheses
| Hypothesis | Verdict |
|---|---|
| Feels like a website containing trivia rather than a game world | Partly confirmed: plain form screens and tables between game moments. Player perception not tested |
| Systems are disconnected | Confirmed: no screen shows level, coins, daily run and waiting packs together |
| Rewards are hard to understand | Partly: pack odds are clear before buying; duplicates, caps and "what next" are not |
| Players lack a next goal | Confirmed on the screens seen |
| Low activation or retention | Not measurable: no counters exist yet (M7) |

## Constraints
Production deploys from main before the owner migrates, so new tables are optional at runtime (L1b). Free hosting sleeps. No new game modes. Aggregate measurement only.
