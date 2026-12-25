# Baselines (HU-106), 2026-12-25

## Page measures, live v1.6.0, guest
| Measure | Desktop | Phone 360 px | Runs |
|---|---|---|---|
| Home load to network idle | 1.7 s | 1.7 s | median of 5, warm server |
| Home layout shift | 0.055 (0.04 to 0.12) | 0.208 (0.05 to 0.21) | median of 5 |
| Home transferred | 394 KiB | 343 KiB | median of 5 |
| Home height | 2569 px | 4043 px | |
| Lighthouse performance (desktop preset) | 90 (84 to 92) | | 3 runs |
| Lighthouse layout shift | 0.20 (0.16 to 0.31) | | 3 runs |
| Lighthouse blocking time | 0 to 10 ms | | 3 runs |
| Lighthouse accessibility | 100 | | |
| First load while the free server wakes | about 30 s | | QA7, 2026-12-24 |

## Success metrics
| Metric | Baseline | Source |
|---|---|---|
| Activation (new players who finish a round) | not available for live; `python -m report` gives it | owner runs report after DEPLOY-STEPS L |
| Round completion | not yet available live | `report` |
| Second-round share | not yet available live | `report` (finished rounds per player and day) |
| Packs opened per active player | not yet available live | `report` |
| D1 and D7 return | not yet available live | `report` |
| Daily objective completion | not yet tracked | proposal: count claims from `wallet_ledger` reason `objective` |
| Rewards granted twice | 0 in tests; no live check | proposal: reconciliation command in N3 |
| Battles and seasons completed | not yet in `report` | proposal: count `battle_results` and finished `seasons` |
| Matched battle win rate | simulation only (docs/balance.md) | N5 |

The live database is never read by this work, so live values need the owner.
