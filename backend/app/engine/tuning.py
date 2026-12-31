"""Every Phase 3 tuning number. docs/game-design.md explains them; change both together."""

from datetime import date
from typing import Any

from app.engine.scoring import MULTIPLIER as DIFFICULTY

__all__ = ["DIFFICULTY"]

XP_CORRECT = 100  # times difficulty, times the streak multiplier
XP_GRID_CELL = 60
XP_PER_PERCENT = 4  # Dream Team: percentage of the best lineup
XP_TRIED = 10  # finished without a correct answer, after a real attempt
STREAK_STEP, STREAK_MAX = 0.1, 2.0
# a given-up Dream Team or Grid: this much per validly scored pick, at most the cap
XP_GIVE_UP_PICK, GIVE_UP_XP_CAP = 10, 60

MIN_SECONDS = 1.0  # a faster correct answer is not a person reading
TRIED_DAILY_CAP = 100
MODE_DAILY_CAP = 5_000
CLAIM_HOURS = 24

MAX_LEVEL = 50
LEVEL_BASE, LEVEL_STEP = 60, 40  # level L to L+1: LEVEL_BASE + LEVEL_STEP * (L - 1)
TITLES = (
    (1, "Rookie"),
    (5, "Practice Squad"),
    (10, "Starter"),
    (18, "Pro Bowler"),
    (28, "All-Pro"),
    (40, "Hall of Famer"),
)

FREEZE_EVERY, FREEZE_MAX = 7, 3  # days played

ENDLESS_LIVES = 3
ENDLESS_STEP, ENDLESS_MAX = 0.25, 5.0  # points multiplier per correct answer in a row
# (first step, difficulty); steps count from 0
ENDLESS_RAMP = ((0, "easy"), (3, "medium"), (7, "hard"), (12, "expert"))

# levels that each give one avatar part
UNLOCK_LEVELS = (*range(2, 11), *range(13, MAX_LEVEL, 3))

QUEST_XP, WEEKLY_XP = 150, 600
RARITY_PLAYERS = 20  # fewer players than this and a percentage means nothing

# card rarity: the share of a position group a player must rank above to be Common, Uncommon,
# Rare, Epic; the rest are Legendary
CARD_TIERS = (0.95, 0.80, 0.50, 0.20)

SURPRISES = ("double", "lightning")  # the chance is Settings.surprise_chance
SURPRISE_XP = 2
LIGHTNING_SECONDS = 20

# fame (H2): docs/game-design.md
FAME_WEIGHTS = (0.4, 0.6)  # performance, attention
FAME_PERF = (0.40, 0.25, 0.20, 0.15)  # best career category, best season, games, recency
FAME_GAMES_CAP = 160
FAME_RECENT = (2015, 1999, 0.6)  # newest and oldest last season, and the recency floor
FAME_NEUTRAL_ATTENTION = 50  # attention percentile of a player with no certain article
FAME_DEFENCE = 0.9
FAME_MIN_GAMES = 16  # "enough data" for the hard tier
FAME_TIERS = (("easy", 300), ("medium", 1200))  # cumulative sizes; the rest are hard
FAME_CANDIDATES = 3000  # players whose pageviews are looked up

# difficulty tiers (H3): the fame tiers a round may draw from; hard and expert have no limit
POOL_TIERS = {"easy": ("easy",), "medium": ("easy", "medium")}
# famous answers a stat challenge must have, and famous eligible players per Dream Team slot
FAMOUS_MIN = {"easy": 3, "medium": 2}
FAMOUS_SLOT = {"easy": 3}
EASY_CHOICES = 4  # Who's That Player on easy: one right name among this many
EASY_MIN_SECONDS = 60  # a timed easy photo round gets at least this long

# cards (H4): docs/game-design.md
RATING_VERSION = "v3"
STATS_VERSION = "s1"  # the five card stats (catalogue/stats.py)
CLUTCH_WEIGHT = 0.15  # share of the overall rating that CLT decides
RATING_BASE, RATING_SPAN = 55, 44  # overall = 55 + round(44 x weighted mean percentile)
RARITIES = ("Common", "Uncommon", "Rare", "Elite", "Iconic")
# v2: overall = base + span x (season or career percentile, career volume, fame squared)
RATING_WEIGHTS = (0.40, 0.35, 0.25)
CAREER_FULL = 0.98  # a career stat at this quantile of the position counts as all of it
HARD_TIER_CAP = 84  # a Hard-tier player is never a Legend or an Iconic card
RARITY_FLOORS = (0, 81, 87, 92, 96)  # rating needed for each of RARITIES: about 15/25/30/20/10 %
CATALOGUE_QUOTA = {"QB": 40, "RB": 45, "WR": 55, "TE": 30, "DL": 40, "LB": 40, "DB": 45}
CATALOGUE_DOUBLE = 12  # the most famous active players also get a Peak Season card
BASE_FROM = 2024  # a player with a season this recent gets a Base card, anyone else a Legend
CARD_MIN_GAMES = 8  # a season counts toward the percentile pool from this many games
LEGEND_MIN = 90  # a retired player whose career rates at least this is a Legend, else Peak Season

# collection (H5): the one-time starter grant, as (rarity, copies); positions are spread
STARTER = (("Common", 3), ("Uncommon", 1), ("Rare", 1))

# card-use bonus (R325): XP for naming a player you own a card of, by the best rarity owned
CARD_BONUS = dict(zip(RARITIES, (5, 10, 15, 20, 30), strict=True))
CARD_BONUS_ROUND_CAP, CARD_BONUS_DAILY_CAP = 60, 300

# coins and packs (H6): docs/game-design.md. Coins are 20% of the XP the server paid, so the same
# difficulty and streak scaling apply. Coins have no daily cap (R601).
COIN_RATE = 0.2
# the daily Ultimate Run (L10): Hard throughout, the game's best source of XP and coins
RUN_LEVEL, RUN_XP, RUN_COIN_RATE = "hard", 2, 0.4
PRIZE_PLACES, PRIZE_LOOKBACK_DAYS, PRIZE_PACK = 3, 7, "ultimate"
PRIZE_GRACE_MINUTES = 5  # a day settles this long after it ends
# name -> price, cards, the rarity the first card is at least, odds per rarity (t.RARITIES order,
# percent), and the series the cards come from (None = all). Starter is the H5 grant, not for sale.
PACKS: dict[str, dict[str, Any]] = {
    "standard": {"title": "Standard", "price": 100, "size": 3, "min": "Uncommon",
                 "odds": (60, 28, 9, 2.5, 0.5), "series": None},
    "premium": {"title": "Premium", "price": 300, "size": 5, "min": "Rare",
                "odds": (35, 35, 22, 6.5, 1.5), "series": None},
    "legend": {"title": "Legend Series", "price": 500, "size": 3, "min": "Elite",
               "odds": (0, 20, 45, 28, 7), "series": "Legend"},
    # not sold: the prize for the top of a day's Ultimate Run (R703)
    "ultimate": {"title": "Ultimate", "price": None, "size": 5, "min": "Elite",
                 "odds": (0, 15, 40, 33, 12), "series": None},
}  # fmt: skip

# level-up gifts (R602): coins every level, an unopened pack at these levels
GIFT_COINS = (25, 5)  # base, and per level
GIFT_PACKS = {5: "standard", 10: "premium", 15: "premium", 25: "legend", 35: "legend", 45: "legend"}
# streak surprise (R603): every this many correct rounds in a row, this chance of a free pack
STREAK_PACK_EVERY, STREAK_PACK_CHANCE, STREAK_PACK = 5, 0.25, "standard"

# duplicates and upgrades (H7): docs/game-design.md
TRAINING_POINTS = (10, 20, 40, 80, 160)  # one converted duplicate, by t.RARITIES order
UPGRADE_POINTS = (40, 80, 160)  # to level 1, 2, 3
UPGRADE_COINS = (50, 100, 200)
MAX_RATING = 99
GOAL_LEVELS, GOAL_LEVEL_COINS = 5, 100  # every 5 levels across all cards
ALBUM_PAGE, ALBUM_SLOT_COINS = 12, 5  # slots per album page; a finished page pays per slot
GOAL_UNIQUE, GOAL_UNIQUE_PACK = 25, "standard"  # every 25 different cards

# squad (H8): the weight of each slot in the team overall; they add up to 1
SQUAD_WEIGHTS = {"QB": 0.22, "WR1": 0.12, "WR2": 0.12, "RB1": 0.12, "RB2": 0.12,
                 "FLEX": 0.08, "TE": 0.08, "DEF": 0.14}  # fmt: skip

# Phase 6 (season and card battles): docs/game-design.md
GAME_CURVE = (2.0, 0.10, 0.90)  # slope, floor, cap of the win chance for a whole game
# a season matchup: this share of a card's strength comes from its five stats, by position
STAT_SHARE = 0.3
STAT_MIX = {
    "QB": {"skl": 0.5, "clt": 0.3, "str": 0.1, "spd": 0.1},
    "RB": {"spd": 0.4, "str": 0.35, "skl": 0.15, "clt": 0.1},
    "WR": {"spd": 0.45, "skl": 0.35, "str": 0.1, "clt": 0.1},
    "TE": {"str": 0.35, "skl": 0.35, "spd": 0.2, "clt": 0.1},
    "DEF": {"def": 0.7, "str": 0.1, "spd": 0.1, "clt": 0.1},
}
# clutch moments: a game within CLUTCH_CLOSE of a coin flip has one, within CLUTCH_TIGHT two.
# One right answer adds CLUTCH_BONUS to the win chance of that game.
CLUTCH_CLOSE, CLUTCH_TIGHT, CLUTCH_BONUS = 0.15, 0.07, 0.08
OPPONENT_OFFSET = {"easy": -4, "medium": 0, "hard": 3, "expert": 3}
TARGET_RANGE = (73, 96)
SEASON_TARGET = (74, 0.9)  # game 1, and the rise per game
PLAYOFF_TARGETS = (89, 90, 92, 93)
LADDER_TARGET = (74, 0.65)  # stage 1, and the rise per stage
LADDER_STAGES, BOSS_EVERY, BOSS_EXTRA = 30, 10, 2

# season mode: (coins, XP, training points) for each reward
SEASON_GAMES, PLAYOFF_WINS, BONUS_WINS = 17, 9, 12
SEASON_WIN = (20, 30, 0)
SEASON_PLAYED = (0, 100, 20)
SEASON_BONUS = (200, 100, 100)
PLAYOFF_PAY = ((50, 50, 20), (75, 50, 20), (100, 50, 20), (150, 50, 20))
PLAYOFF_NAMES = ("Wild Card", "Divisional", "Conference", "Super Bowl")
CHAMPION_PACK = "premium"
# per day: XP, training points, packs (coins are not capped)
REWARD_CAPS = {"season": (1_000, 200, 1), "battle": (1_000, 200, 3), "rollcall": (50, 0, 0)}

# card battles (v1.5.0): five cards, one stat a round. docs/game-design.md
HAND = 5
BATTLE_STATS = ("str", "spd", "skl", "def", "clt")
BATTLE_BONUS = 5  # added to a stat that suits the card's position
BATTLE_BONUS_FOR = {
    "str": ("RB", "TE", "DL"),
    "spd": ("WR", "DB"),
    "skl": ("QB",),
    "def": ("DL", "LB", "DB"),
    "clt": ("QB",),
}
FOE_SHARPNESS = 0.8  # how often the opponent plays its best card for the called stat
STATS_OFFERED = 2  # stats the player chooses between each round
HISTORY = 10  # recent battles kept per player
# rating points the practice opponent has over the player's five, by the five's mean rating: a
# point counts for more near the top (R958, docs/balance.md). (from this rating, edge)
PRACTICE_EDGE = ((95.0, 2.0), (90.0, 1.0), (87.5, 3.5), (0.0, 3.0))
BATTLE_TIMEOUT_HOURS, COOLDOWN_HOURS, MATCH_BAND = 24, 24, 5
PRACTICE_WIN = (5, 10, 0)  # coins, XP, training points
ONLINE_PAY = {"won": (40, 80, 0), "draw": (15, 20, 0), "lost": (0, 0, 0)}
TROPHIES = {"won": 3, "draw": 1, "lost": 0}
WINS_PER_PACK, ONLINE_PACK = 5, "standard"

# campaign: coins and training points
FIRST_CLEAR_COINS = (30, 2)  # base, and per stage
FIRST_CLEAR_TRAINING = (10, 1)
REPLAY_COINS = 5
STAGE_PACKS = {10: "standard", 20: "premium", 30: "legend"}
BOSS_NAMES = {
    10: "The Practice Field Legends",
    20: "The Iron Curtain",
    30: "The Hall of Fame Squad",
}

# daily objectives (R841): title, goal, coins, the feature it needs. Coins only; claimed once a day.
OBJECTIVES: dict[str, tuple[str, int, int, str | None]] = {
    "answers": ("Answer 10 questions correctly", 10, 30, None),
    "rounds": ("Finish 5 rounds", 5, 20, None),
    "modes": ("Play 3 different modes", 3, 25, None),
    "pack": ("Open a pack", 1, 15, None),
    "daily": ("Play the Ultimate Run", 1, 20, "daily"),
    "battle": ("Finish a card battle", 1, 20, "battles"),
    "season": ("Play a season game", 1, 20, "season"),
    "rollcall": ("Play today's Roll Call", 1, 20, "rollcall"),
}
OBJECTIVES_PER_DAY = 3

# Roll Call (R1041-R1047): a daily list to recall against the clock. Flat, modest rewards.
ROLLCALL_SECONDS = 300
ROLLCALL_STREAK = 5  # every this many right in a row adds time (R1133)
ROLLCALL_STREAK_SECONDS = 10
ROLLCALL_STREAK_CAP = 60  # most extra seconds in one attempt
ROLLCALL_HINT_COST = 50  # points taken for the one hint (R1134)
ROLLCALL_GRACE_SECONDS = 2  # for an answer already on its way when the clock ran out
ROLLCALL_POINTS = 100  # per name
ROLLCALL_SPEED_BONUS = 50  # more per name, in proportion to the time left when it was given
# (least share of the list found, XP, coins), best first; one name is enough for the lowest
ROLLCALL_BANDS = ((1.0, 50, 40), (0.5, 25, 20), (0.01, 10, 10))
ROLLCALL_EPOCH = date(2026, 12, 26)  # day 0 of the schedule
ROLLCALL_BLOCKLIST: frozenset[str] = frozenset()  # puzzle ids the owner vetoed
