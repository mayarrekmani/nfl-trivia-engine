# Balance review (M6, R852)

Simulated with the real engine functions (win chance, season and stage targets, battle pick and judge),
4,000 runs per row. Squad strength is the weighted card rating. No tuning was changed.

## Season (17 games, 9 wins reach the playoffs, then 4 straight)

| Difficulty | Squad | Avg wins | Playoffs | Champion |
|---|---|---|---|---|
| easy | 73 | 6.5 | 16% | 0% |
| easy | 78 | 8.7 | 55% | 0% |
| easy | 84 | 11.3 | 92% | 3% |
| easy | 90 | 13.5 | 100% | 11% |
| easy | 95 | 14.6 | 100% | 22% |
| medium | 73 | 5.0 | 3% | 0% |
| medium | 78 | 7.2 | 26% | 0% |
| medium | 84 | 9.7 | 74% | 1% |
| medium | 90 | 12.0 | 97% | 5% |
| medium | 95 | 13.6 | 100% | 13% |
| hard / expert | 73 | 3.8 | 0% | 0% |
| hard / expert | 78 | 6.0 | 10% | 0% |
| hard / expert | 84 | 8.5 | 50% | 0% |
| hard / expert | 90 | 10.8 | 89% | 2% |
| hard / expert | 95 | 12.6 | 99% | 8% |

## Ladder stage win chance (medium)

| Squad | Stage 1 | Stage 10 | Stage 20 | Stage 30 |
|---|---|---|---|---|
| 73 | 47% | 27% | 12% | 10% |
| 80 | 66% | 45% | 30% | 16% |
| 88 | 85% | 64% | 49% | 35% |
| 95 | 90% | 80% | 65% | 50% |

## Card battles (five cards, stats within 10 of the rating)

| Rating edge | How you play | Win | Draw | Loss |
|---|---|---|---|---|
| -6 | best card each round | 12% | 0% | 88% |
| -6 | random card | 2% | 0% | 98% |
| -3 | best card each round | 32% | 0% | 68% |
| -3 | random card | 9% | 0% | 91% |
| 0 | best card each round | 62% | 7% | 30% |
| 0 | random card | 24% | 6% | 70% |
| +3 | best card each round | 91% | 0% | 9% |
| +3 | random card | 53% | 0% | 47% |
| +6 | best card each round | 98% | 0% | 2% |
| +6 | random card | 75% | 0% | 25% |

## What it says
- Choices matter in battles: playing the best card for the stat beats random play by a wide margin, and
  stronger cards win more often. A few rating points decide a lot.
- A championship is rare even with a 95 squad (13% on medium), because the playoff targets are 89 to 92
  and all four games must be won. Kept as is: it is the long goal, and every season pays for playing.
- Hard and expert have the same opponent strength (offset +3); they differ only in the questions.
  Listed in docs/backlog.md.
- Limits: the simulation ignores clutch questions (a small bonus) and upgrades gained during a season.

## Card stats by rarity (R937)
Mean STR, SPD, SKL, DEF, CLT over the 538 catalogue cards (model s1). `test_card_balance.py` holds the rule.

| Rarity | Cards | STR | SPD | SKL | DEF | CLT |
|---|---|---|---|---|---|---|
| Common | 73 | 73.1 | 71.5 | 71.8 | 32.6 | 63.8 |
| Uncommon | 144 | 76.7 | 72.5 | 87.0 | 47.4 | 71.6 |
| Rare | 152 | 79.4 | 71.5 | 92.8 | 50.9 | 80.0 |
| Elite | 119 | 82.4 | 71.9 | 96.1 | 53.9 | 85.7 |
| Iconic | 50 | 81.9 | 76.3 | 99.1 | 39.9 | 93.3 |

Single stats reach 98 to 100 in most rarities, so a cheap card can win one battle round. No card has all five at 90 or
more. Six have all five at 80 or more, all Rare or better; one (Champ Bailey, Elite) has all five at 85 or more.
