# Technical assessment (HU-104)

## Architecture
```mermaid
flowchart LR
  B[Browser<br>Next.js pages] -->|/api/*| V[Vercel route handler<br>adds proxy secret]
  V --> A[FastAPI on Render]
  A --> E[engine/: rounds, scoring, progress<br>sport neutral]
  A --> N[nfl/: generation, packs, season, battles]
  A --> D[(Supabase PostgreSQL)]
  I[ingest/ + catalogue/<br>weekly GitHub Action] --> D
```

## Data model (main tables)
```mermaid
erDiagram
  accounts ||--o| player_progress : has
  accounts ||--o{ session_owners : owns
  game_sessions ||--o{ questions : has
  questions ||--o{ user_answers : receives
  questions ||--o| xp_awards : paid_once
  player_progress ||--o{ xp_awards : earns
  player_progress ||--o{ wallet_ledger : "coins (sum = balance)"
  player_progress ||--o{ pack_openings : opens
  player_progress ||--o{ card_inventory : holds
  cards ||--o{ card_inventory : in
  player_progress ||--o{ seasons : plays
  seasons ||--o{ season_games : has
  player_progress ||--o{ battle_results : has
  player_progress ||--o{ daily_prizes : wins
```

## Where values are calculated (all on the server)
| Value | Code | Notes |
|---|---|---|
| Points | `engine/scoring.py`, `api/game.py` validate | stored per answer |
| XP | `api/progress.py` claim and `_worth` | once per question (`xp_awards` primary key), daily caps |
| Coins | `nfl/packs.py` earn, `nfl/today.py` claim, `nfl/gifts.py` | ledger rows, unique (player, reason, ref); balance is the sum, never stored |
| Cards | `nfl/inventory.py` grant | only from packs |
| Season, battles | `nfl/season.py`, `nfl/battles.py` | seed and opponent stay on the server |

## Values a browser can send, and the test that tries to abuse each
| Value | Guard | Test |
|---|---|---|
| Points or score with an answer | ignored; replay is 409 | `test_R924_an_answer_cannot_carry_its_own_score` |
| XP or coins with a claim; unfinished round | ignored; 409 | `test_R924_a_reward_claim_takes_only_the_round_id` |
| Price, coins, cards with a purchase | ignored; 402 without coins | `test_R933_a_purchase_cannot_set_its_price_or_cards` |
| Idempotency key | replay returns the first pack | `test_R232_a_replayed_key_changes_nothing` |
| Unowned cards in squad, hand or upgrade | refused | `test_R904_cards_not_owned_cannot_be_fielded` |
| Goal key, locked avatar part, season result, share | refused | `test_R904_goals_locked_parts_and_results_cannot_be_claimed` |
| Another player's session or round | 404 | `test_R600_*` |
| Battle round and card | opponent hidden until lock | `test_R691_the_opponent_is_hidden_until_each_lock` |
| Elapsed time | server clocks only; faster than a person pays nothing | `test_R12_expired_answer_never_counts_even_for_a_wrong_player` |
| Difficulty, round type, season range | legitimate choices; rewards scale with difficulty on the server | `test_difficulty.py` |
| Anonymous player id (`x-player`) | a random secret; knowing it is owning it | `test_ownership.py` |
| Endless personal best and anonymous daily streak in localStorage | forgeable, cosmetic only, never ranked or paid | accepted |

## Weak points found
- Daily prize ties share a rank, so more than three packs can be granted (HU-503).
- The idempotency key lives in page memory, so a reload loses the reveal of a paid pack (HU-403).
- Ledger totals are not reconciled for all accounts by any test (HU-401).

## Coverage and deployment
717 backend tests pass plus one timing flake that passed on rerun; 96% line coverage. Playwright runs Chromium only, desktop and a 360 px viewport without touch (HU-205 adds Firefox, WebKit and touch).
Deployment: merge to main auto-deploys Vercel and Render; migrations are run by hand (docs/DEPLOY-STEPS.md). Migration head 0018.
