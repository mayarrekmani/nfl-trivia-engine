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
at most 5,000 XP per mode per Toronto day; only rounds created in the last 24 hours can be claimed.

## Levels
Going from level L to L+1 takes `60 + 40 x (L - 1)` XP. Level 50 is the last (about 50,000 XP). The numbers are
`LEVEL_BASE`, `LEVEL_STEP` and `MAX_LEVEL` in `backend/app/engine/tuning.py`. One right answer (100 XP) reaches level 2.
Each new level has a reward (coins, sometimes a pack) that waits until the player claims it, once.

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
Counts Toronto dates with at least one rewarded round. Every 7th day played earns one streak freeze (at most 3).
A missed day uses a freeze; without one the streak restarts at 1. Missing days removes nothing earned.

## The daily reset (R943)
One time for the whole game: 00:00 America/Toronto, enforced by the server. The Ultimate Run, grid, Connections,
goals, quests, streaks and prizes all turn then. The run's board ranks by higher score, then fewer questions asked,
then earlier finish; the first three each get one Ultimate pack, once.

## Surprise rounds (G2)
8% of rounds in the long run (`SURPRISE_CHANCE`), never two in a row: double points or a 20 s lightning
timer (Career Detective and Milestones: double points only). Announced by a banner.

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

# Phase 4

Every number below lives in `backend/app/engine/tuning.py`.

## Fame score (H2)
Performance (0-100) within a position group (a player who shares a name, so has no certain article, gets this percentile as their attention): 40% percentile of the best career category, 25% percentile of the best single season, 20% career games (capped at 160), 15% recency (1.0 for a last season of 2015 or later, down to 0.6 for 1999).
Attention (0-100): percentile of 12 months of Wikipedia pageviews among the candidates.
Fame = 0.4 x performance + 0.6 x attention; a player with no certain article gets a neutral attention of 50. Quarterbacks, running backs, receivers and tight ends get full weight; defenders x 0.9.

| Tier | Who | Difficulty draws from |
|---|---|---|
| easy | the top 300 by fame with a real photo | easy tier |
| medium | the next 900 (top 1,200), plus players without a photo who score at least the easy cut | easy and medium |
| hard | everyone else with a real photo and enough data | all |

Score multipliers stay easy 1, medium 1.5, hard 2.

## Difficulty in every mode (H3)
The player's level (easy, medium or hard; default easy) is remembered in their progress row. The client names a level when it starts a round; the server picks the pool (`app/nfl/tiers.py`) and checks every answer against all players. With the `difficulty` flag off, or with an empty `player_fame` table, nothing is limited.

| Mode | Easy | Medium |
|---|---|---|
| Who's That Player | easy-tier target, four names (three more easy-tier players of the same position), at least 60 s on a timed round | easy and medium tiers, typed |
| Statistical Roulette, NFL Roulette, Milestones | at least 3 easy-tier players among the answers; a roulette reference player is easy-tier | at least 2 from easy and medium |
| Career Detective | easy-tier player, photo clue last as on every level | easy and medium |
| Grid | every cell fits at least 3 easy-tier players (widens to medium if the easy pool cannot make a grid) | easy and medium |
| Connections | four easy-tier players (widens to medium if needed) | easy and medium |
| Dream Team (draft and spin) | at least 3 easy-tier players for every slot (a spin with none left falls back to any spin that can be played) | no limit |
| Endless | the ramp easy, medium, hard, expert stops at the level chosen for the run | same |
| Daily | shared by everyone, so it uses medium | same |

Answers are never limited to the pool: a real player who fits is right whatever their fame. Boards take a difficulty filter, so easy play does not outrank hard play. Tuning: `POOL_TIERS`, `FAMOUS_MIN`, `FAMOUS_SLOT`, `EASY_CHOICES`, `EASY_MIN_SECONDS`.

## Card schema (H4)
card_id, player_id, display_name, position, team_at_edition, card_series (Base, Peak Season, Legend, Special), season_year, overall_rating, rating_source (`custom`; schema also allows `madden_verified`, `editorial`), rating_formula_version, source_reference, rarity, artwork_key, attributes, inputs, created_at, version.

## Rating v2
Six attributes per position, each the percentile (0-1) of one stored stat among all seasons (Base, Peak Season) or careers (Legend) of that position group. Volume is their weighted mean. Overall = 55 + round(44 x (0.40 x volume percentile + 0.35 x career percentile + 0.25 x fame)); a career percentile of 0.98 counts as full. A Hard-tier player is capped at 84. A career that began before 1999 is only partly in the data, so its volume is not counted below its career percentile. Base uses the last two seasons' better season; Peak Season the best season; Legend the career, and only from 90 up (below that it becomes a Peak Season card). QB: pass yards, TD, yards per game, TD-to-INT, rushing yards, games. RB: rush yards, rush TD, receptions, receiving yards, total TD, games. WR/TE: receptions, yards, yards per catch, TD, yards per game, games. Defense: tackles, sacks, interceptions, forced fumbles, takeaways, games. K, P and OL have no stats in our data and are left out. A rebuild keeps every earlier card id and re-rates it in place; ownership is never touched.

## Rarity
From the rating alone: Iconic from 96, Elite 92, Rare 87, Uncommon 81, else Common.

## Economy (H6, H7)
Coins per paid round: 20% of the XP the server paid for it (`COIN_RATE`), so difficulty, streak, grid, Dream Team, consolation and the XP caps all carry over (an easy correct answer is 20 coins). Coins have no daily cap (R601). The balance is the sum of the ledger.

| Pack | Price | Cards | Guarantee | Common / Uncommon / Rare / Elite / Iconic |
|---|---|---|---|---|
| Starter (once) | 0 | 5 | 1 Rare or better | 60 / 30 / 9 / 1 / 0 |
| Standard | 100 | 3 | 1 Uncommon or better | 60 / 28 / 9 / 2.5 / 0.5 |
| Premium | 300 | 5 | 1 Rare or better | 35 / 35 / 22 / 6.5 / 1.5 |
| Legend Series (Legend cards) | 500 | 3 | 1 Elite or better | 0 / 20 / 45 / 28 / 7 |

Odds are per card. The first card is the guaranteed one: it uses the listed odds from its minimum rarity up, rescaled to 100%; the other cards use the listed odds. The pack page shows both rows. Starter is a free pack that waits on the Packs page until opened (3 Common, 1 Uncommon, 1 Rare) and is not sold.

## Duplicates and upgrades
Copies beyond the first stay visible as duplicates until the player converts them (a button on the card) into training points (Common 10, Uncommon 20, Rare 40, Elite 80, Iconic 160 each); nothing is converted or discarded without that choice. Points are kept in the player's progress state. Upgrade levels 1-3 cost 40/80/160 points and 50/100/200 coins, each +1 displayed rating, capped at 99; the request names the level it wants (current + 1), so a repeat is refused, not charged. The stored rating and source never change. Goals: each 5 levels 100 coins; each 25 unique cards one Standard pack, waiting unopened.

## Squad
QB, WR, WR, RB, RB, TE, FLEX (RB, WR, TE), DEF (DL, LB, DB). Team overall is the weighted mean: QB 0.22, each WR and RB 0.12, TE 0.08, FLEX 0.08, DEF 0.14.

## Given-up rounds (Phase 5)

A round that was not completed pays no correct credit, streak, quest, achievement or card. A given-up Dream Team or
Grid pays 10 XP per validly scored pick, at most 60; every other mode pays nothing.

## Cards come only from packs (Phase 5)

Nothing else grants a card: rounds, quests, achievements and goals pay coins, XP, training points or an unopened pack.
Cards earned before this change are kept.

Card-use bonus: a completed round in which you name a player whose card you own pays extra XP, by the best rarity
you own of them: Common 5, Uncommon 10, Rare 15, Elite 20, Iconic 30. Once per player per round, at most 60 a round
and 300 a day. It never changes score, coins or leaderboards. "Times used" counts the rounds a card was named in.

# Phase 6

Every number below lives in `backend/app/engine/tuning.py`.

## Card and team power
Card power is the shown rating (rating plus upgrade level, at most 99). Team power is the sum of power times slot
weight (the squad weights above: QB 0.22, DEF 0.14, WR and RB 0.12, TE and FLEX 0.08). An empty slot is 0. A game
needs at least one card. The squad and upgrade levels are copied when the game starts.

## Simulation
Seeded, server only. The gap is `d = (a - b) / ((a + b) / 2)` of the two powers.

| Level | Win chance | Equal | +10% | Cap |
|---|---|---|---|---|
| Game (season) | 0.5 + 2 x d, kept in 10% to 90% | 50% | 70% | 90% |

## Opponents
A franchise name, 8 catalogue cards in a season and 5 of them in a battle (never one of the player's) picked near a target rating. The target
moves with the difficulty chosen when the season or battle starts: easy -4, medium 0, hard and expert +3, and is
kept between 73 and 96 (the catalogue runs from 68 to 99).
Season game g of 17: 74 + 0.9 x (g - 1) (74 to 88.4). Wild Card 89, Divisional 90, Conference 92, Super Bowl 93.
Ladder stage s of 30: 74 + 0.65 x (s - 1) (74 to 92.9); bosses at 10, 20 and 30 add 2.

## Season matchups use the five stats (v1.5.0)
A card's season strength is 70% its shown rating and 30% a mix of its five stats by position (`STAT_MIX`):
QB skill 50, clutch 30, strength 10, speed 10; RB speed 40, strength 35, skill 15, clutch 10; WR speed 45, skill 35,
strength 10, clutch 10; TE strength 35, skill 35, speed 20, clutch 10; DEF defense 70, strength, speed, clutch 10 each.
A card without stats is its rating. Team power shown on screen stays the rating average; the win chance uses strength.

## Clutch moments (v1.5.0, replaces the pregame boost)
A game whose win chance is within 15 points of even has one key moment, within 7 points two. The player may answer
one question for that game, a photo, stat or career-clue round at the season's difficulty. A right answer adds 8
points to the win chance: the same seeded roll, a higher line, so it can only turn a loss into a win. Skipping or
missing costs nothing. "Sim to end of season" plays without asking and stops once before the playoffs.

## Season
17 games, home and away alternating from a random start, against 17 different franchises. 9 wins make the
playoffs (Wild Card, Divisional, Conference, Super Bowl); one playoff loss ends the season. The other 31 teams'
records are simulated from the season's seed.

| Season reward | Coins | XP | Training points | Pack |
|---|---|---|---|---|
| Regular-season win | 20 | 30 | 0 | |
| All 17 played | 0 | 100 | 20 | |
| 12 or more wins | 200 | 100 | 100 | |
| Wild Card / Divisional / Conference / Super Bowl win | 50 / 75 / 100 / 150 | 50 each | 20 each | |
| Champion | | | | Premium |

Daily caps for season rewards: 1,000 XP, 200 training points, 1 Champion pack.

# Phase 7

Numbers go to `backend/app/engine/tuning.py`; change both together.

## Card stats (model s1)
Each stat is 0 to 100: `40 + 60 x weighted percentile` of the card's season (Base, Peak Season) or career (Legend)
inside its position group. Columns come from `player_season_stats` and `player_bio`. "light" is 1 - weight percentile.

| Group | STR | SPD | SKL | DEF | CLT |
|---|---|---|---|---|---|
| QB | weight, height | rushing yards per game | pass yards x2, pass TD x2, TD to INT, pass yards per game | proxy 10-30 | postseason |
| RB | weight, rush yards per game | rush yards per game, light, yards per catch x0.5 | rush + receiving yards x2, TD x1.5 | proxy 10-35 | postseason |
| WR, TE | weight, height | yards per catch, light, receiving yards per game | receptions, receiving yards x2, TD x1.5 | proxy 10-35 | postseason |
| DL | weight, forced fumbles, sacks | 35-75, lighter is faster | takeaways, sacks | tackles, sacks x2, interceptions x0.5 | postseason |
| LB | weight, forced fumbles, tackles | 45-82, lighter is faster | takeaways, sacks x0.5 | tackles x2, sacks x1.5, interceptions | postseason |
| DB | weight, forced fumbles, tackles | 60-96, lighter is faster | takeaways, interceptions | interceptions x2, tackles x1.5, takeaways | postseason |

Proxy ranges are placed by body weight. The data has no 40-yard time, strength test or fourth-quarter split.
CLT is `40 + 55 x cube root(min(1, p / Max))`, where p is career postseason production (3 per game, passing yards/100, 2 per pass TD,
rushing and receiving yards/25, 4 per other TD, 3 per sack and forced fumble, 5 per interception) and Max is the
greatest of the group's careers, plus up to 5 for fame. Playoffs before 1999 are not in the data, so a
player who started earlier counts at least `Max x (fame/100)^6`. Offensive linemen, kickers and punters have no cards.
Overall = 0.85 x the v2 rating + 0.15 x CLT moved onto the rating's 55-99 scale (rating v3), rounded, at most 99.

## Card battles (SuperCard style)
- Five cards a side, five rounds. Each stat is played once, in an order drawn from the battle's seed.
- The hand is the five the player saved, else their best five owned (squad cards first), one card per player.
- Each round the player is offered the next two unplayed stats and calls one (the last round has one left).
- Then both sides commit a card. The opponent takes their best card for the called stat 8 times in 10, else any, from
  the seed, the stat and their own cards: never from the player's card, and nothing of it is sent before the commit.
- A card's number is the called stat plus its upgrade level, plus 5 for its position: STR for RB, TE, DL; SPD for WR,
  DB; DEF for DL, LB, DB; SKL and CLT for QB. A card without stats (before the reload) is its rating.
- **Ties:** higher number wins; level numbers go to the higher overall rating; level on both is nobody's.
- The last 10 battles of every kind are listed with the result, the score, the best card and stat, and what was paid.
- **Practice matching:** the computer's five average 3 rating points above the player's (3.5 from 87.5, 1 from 90, 2 from
  95), so sensible play wins about half the time (docs/balance.md).
- Most rounds wins; level is a draw.
- **Campaign:** the 30 stages, bosses at 10, 20 and 30. Stars are rounds won minus rounds lost, at most 3. Stars earned
  before v1.5.0 are kept.
- **Online** (flag `pvp`, signed-in accounts): the saved hand of another account within 5 mean rating, not met in the
  last 24 hours, the ones a little stronger than you first. Nobody near, or a guest: a computer "Practice opponent". Only display names are
  shown. Weekly (from Monday) and all-time trophy ladders.
- A battle untouched for 24 hours is closed as a loss. A loss never costs anything.

| Battle reward | Coins | XP | Training points | Trophies | Pack |
|---|---|---|---|---|---|
| Campaign, first clear of stage s | 30 + 2 x s | 0 | 10 + s | | 10 Standard, 20 Premium, 30 Legend |
| Campaign, replay win | 5 | 0 | 0 | | |
| Practice win | 5 | 10 | 0 | | |
| Online win | 40 | 80 | 0 | 3 | every 5th win: Standard |
| Online draw | 15 | 20 | 0 | 1 | |

Daily caps for battle rewards: 1,000 XP, 200 training points, 3 packs. First-clear packs happen once ever.

## Ultimate Run (daily)
The Daily's main game. One endless run a Toronto day: the Endless mix of questions, Hard at every step, one guess each,
3 lives. The first player to reach a step creates it and everyone else gets the same one. A reload shows the same step
again. When the last life goes the player is taken to today's leaderboard.
- **Ranking:** points as in Endless (Hard base times the run's own streak multiplier). Daily shows each account's run of
  the day, All-time its best run. Answers under 2 seconds, or after the run's day has ended, do not count.
- **Pay:** a correct step pays twice the normal XP, and coins at 40% of it, once per player per day and step. The mode's
  5,000 XP daily cap still applies.
- **Streak:** a day counts once a step was answered (a pass does not count), or the daily grid was finished.
- **Prize:** rank 3 or better on a finished day wins one Ultimate pack. Ties share the rank, so there can be more than
  three winners. Settled by the first visit five minutes or more after midnight, up to 7 days back, once per player per day; claimed from
  the Daily or Packs page. Signed-in accounts only.
- **Endless** stays as practice, with no leaderboard tab.

## Rewards
| Source | XP | Coins | Extra |
|---|---|---|---|
| Ultimate Run, per correct step | 2x the normal XP | 40% of XP | |
| Other rounds | as before | 20% of XP | streak surprise pack |
| Level up | | 25 + 5 x level | Standard at 5; Premium at 10 and 15; Legend at 25, 35, 45 |
| Daily top 3 | | | one Ultimate pack |
| PvP win | 80 | 40 | |

Ultimate pack: 5 cards, first card Elite or better, odds Common 0, Uncommon 15, Rare 40, Elite 33, Iconic 12. Not sold.
No daily coin cap (rate limits, server validation and idempotency remain).

## Daily goals (Phase 8)
Three of these each day (Toronto date), the same for everyone, coins only, claimed once: answer 10 questions correctly (30), finish 5 rounds (20), play 3 different modes (25), open a pack (15), play the Ultimate Run (20), finish a card battle (20), play a season game (20). A goal whose feature is off is left out. Only rounds that paid XP count.
