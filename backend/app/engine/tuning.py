"""Every Phase 3 tuning number. docs/game-design.md explains them; change both together."""

from app.engine.scoring import MULTIPLIER as DIFFICULTY

__all__ = ["DIFFICULTY"]

XP_CORRECT = 100  # times difficulty, times the streak multiplier
XP_GRID_CELL = 60
XP_PER_PERCENT = 4  # Dream Team: percentage of the best lineup
XP_TRIED = 10  # finished without a correct answer, after a real attempt
STREAK_STEP, STREAK_MAX = 0.1, 2.0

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
