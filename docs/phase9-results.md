# Phase 9 results

Baselines are in docs/audit/baseline.md (live v1.6.0). "After" values are measured on a local build and are not the same machine or network, so read them as direction, not proof.

## N1 Game Foundation
| Measure | Before (live, median) | After (local) |
|---|---|---|
| Home layout shift, 360 px | 0.208 | 0.031 |
| Home layout shift, 1280 px | 0.055 | 0.027 |
| Home height, 360 px | 4043 px | 3777 px |
| Controls under 44 px, all screens | several per screen | 0 (responsive.spec.ts) |
| Taps from home to a question | 1 (random mode) | 1 (Endless) |
| Home bytes | 343 to 394 KiB | about the same: not improved, the weight is framework code and fonts |

## Success measures (v1.7.0)
No live player data was read, so most "after" values need the owner: run `python -m report` against the live database
a few weeks after the release. "Local" means measured by the tests or a simulation, not by players.

| Measure | Baseline (N0) | v1.7.0 | How to measure live |
|---|---|---|---|
| Activation (new players who finish a round) | not available | not measured | `report`, "New players" |
| Round completion | not available | not measured | `report` |
| Second-round share | not available | not measured | `report`, rounds per player and day |
| Packs opened per active player | not available | not measured | `report`, "Packs opened" |
| D1 and D7 return | not available | not measured | `report` |
| Daily objective completion | not tracked | not measured | coins paid for `objective` in `report` |
| Rewards granted twice | 0 in tests | 0 in tests (claims, packs, battles, seasons, the daily prize) | ledger rows are unique per reward |
| Battles and seasons completed | not reported | `battle_finished` is counted; seasons are not in `report` | `report`, "Events"; count finished seasons by SQL |
| Matched battle win rate (sensible play) | 62% simulated on ratings, not on real cards | 60% on the real catalogue; 44 to 60% by hand rarity | `python -m balance_battles` |
| Equal-strength battle (online, campaign) | not measured | about 75% | same |

## Playthroughs
Local build. The full suite passes in Chromium desktop and the 360 px touch viewport. For the release, every journey
spec (first session, each mode, packs, collection, squad, season with a clutch question, battles, the daily reset with a
simulated clock) also ran in Firefox, WebKit and a WebKit phone: 240 passed, 18 failed on the first parallel run.
With one worker 10 of the 18 passed (load). The other 8:

- 2 Firefox: the tests that cut the API did not discard Firefox's console message. Test fixed.
- 6 WebKit and WebKit phone: signed-in journeys (buying a pack, the daily board). The session cookie is `Secure` and
  WebKit does not send it over the local build's plain `http`. The live site is `https`. **Not verified in WebKit**;
  it is on the owner checklist (DEPLOY-STEPS M4).

## Found while releasing
- A coin balance of five digits or more slid under the Daily link in the phone header.
- The "Three-minute timer" row on Dream Team's Classic tab was 25 px tall. It had passed for noise because the size
  test only saw that tab now and then; it now opens it.

Both fixed, with tests. WebKit can still fail under a full parallel run on the development machine and passes alone.

## Not done
- Home bytes and height did not improve (see N1).
- The playtest (docs/PLAYTEST.md) has not been run: it needs five people.
