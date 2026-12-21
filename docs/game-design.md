# Game design

The single source of tuning numbers. `backend/app/engine/tuning.py` holds the same values; change both together.

## Fun loop
Answer, feedback within 100 ms, reward screen (XP counts up, bar fills, streak), "Next" on Enter, one more.
Fun, not manipulative: no random paid or loot mechanics, no fake urgency, cosmetics never affect scoring.

## XP per round (server only, once per round)
| Result | XP |
|---|---|
| Correct answer | 100 x difficulty (easy 1, medium 1.5, hard 2, expert 3) x streak multiplier |
| Grid | 60 per filled square |
| Dream Team lineup | 4 x percentage of the best lineup |
| Finished without a correct answer, after a real attempt | 10 |

Streak multiplier: +0.1 per earlier correct round in a row, at most x2.

Limits: a correct answer under 1.0 s after the round started earns nothing; at most 100 consolation XP a day;
at most 5,000 XP per mode per New York day; only rounds created in the last 24 hours can be claimed.

## Levels
Going from level L to L+1 takes `60 + 40 x (L - 1)` XP. Level 50 is the last (about 50,000 XP).

| From level | Title |
|---|---|
| 1 | Rookie |
| 5 | Practice Squad |
| 10 | Starter |
| 18 | Pro Bowler |
| 28 | All-Pro |
| 40 | Hall of Famer |

## Endless (G4)
Three lives, one guess per step. A wrong answer, a pass or walking away costs a life. Kinds: photo, statistical,
career clues, grid square; the first step is a photo and no kind repeats back to back. Difficulty: easy, then
medium from step 4, hard from step 8, expert from step 13. A correct answer scores 100 x difficulty x
(1 + 0.25 per correct in a row, at most x5); clue steps also lose points per clue. Ranked board: best single run.

## Daily play streak
Counts New York dates with at least one rewarded round. Every 7th day played earns one streak freeze (at most 3).
A missed day uses a freeze; without one the streak restarts at 1.

## Surprise rounds (G2)
8% chance after a finished round, at most once per browser session unless opted in: double points,
lightning timer (20 s) or no hints. Announced by a banner.

## Avatar parts (G5)
helmet shape (3), helmet color (10), facemask (4), jersey color (10), number (0-99), eye black (4), accessory (8), nickname.
Level 1: 2 of each. Levels 2 to 10: one new part per level. Then one every 3 levels, and some by achievement.

## Achievements and quests (G6)
Achievement groups: streaks (8), accuracy (6), speed (6), modes (10), collection (6), secrets (6, hidden).
Daily quests: 3 per day, chosen by date and level band from a pool of "answer N", "get N in mode X",
"reach a streak of N", "fill N grid squares", "finish a lineup over N%". 150 XP each. Weekly: 600 XP.

## Card rarity (G7)
Score = difficulty rank of the player's prominence (more career production and games means easier and more common).
Percentile of prominence among eligible players: top 5% Common, next 15% Uncommon, next 30% Rare,
next 30% Epic, bottom 20% Legendary. Harder to know means rarer.

## Dream Team spin draft (G3)
Slots QB, WR, WR, RB, RB, FLEX, TE, DEF. Wheel packs: teams, colleges, decades, name themes. 2 re-spins.
A constraint is offered only if some empty slot has an eligible player. Best possible: the optimal assignment of
one player per spun constraint to slots. Grades: 97 A+, 90 A, 80 B, 65 C, 50 D, below F.
