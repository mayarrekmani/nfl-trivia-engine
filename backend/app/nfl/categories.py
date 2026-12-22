"""NFL statistic categories, difficulty tiers and the rules that tie them to positions."""

from dataclasses import dataclass

from app.config import settings

POSITION_GROUPS = ["QB", "RB", "WR", "TE", "DL", "LB", "DB", "OL", "SPEC"]
DIFFICULTIES = ["easy", "medium", "hard", "expert"]
# NFL Roulette (mode "random_generator") is retired: no new rounds. True restores the server side;
# its page is in git history before J5c. Stored rounds and scores stay readable either way.
NFL_ROULETTE = False
MODES = ["player_identification", "statistical_roulette", "random_generator"]

# percentile band (0-1) of the value distribution for stat thresholds, and minimum eligible answers
BANDS = {"easy": (0.25, 0.50), "medium": (0.50, 0.75), "hard": (0.75, 0.90), "expert": (0.90, 0.99)}
MIN_ANSWERS = {"easy": 15, "medium": 8, "hard": 3, "expert": 1}
MIN_ANSWERS_M3 = {"easy": 5, "medium": 3, "hard": 2, "expert": 1}
# player identification ranks players by best category percentile within their position group
ID_BANDS = {
    "easy": (0.90, 1.0),
    "medium": (0.75, 0.90),
    "hard": (0.50, 0.75),
    "expert": (0.25, 0.50),
}


@dataclass(frozen=True)
class Category:
    key: str  # also the player_season_stats column
    label: str
    unit: str
    positions: tuple[str, ...]


CATEGORIES = {
    c.key: c
    for c in [
        Category("passing_yards", "Passing yards", "yards", ("QB",)),
        Category("passing_tds", "Passing touchdowns", "touchdowns", ("QB",)),
        Category("rushing_yards", "Rushing yards", "yards", ("QB", "RB", "WR")),
        Category("rushing_tds", "Rushing touchdowns", "touchdowns", ("QB", "RB", "WR")),
        Category("receptions", "Receptions", "catches", ("RB", "WR", "TE")),
        Category("receiving_yards", "Receiving yards", "yards", ("RB", "WR", "TE")),
        Category("receiving_tds", "Receiving touchdowns", "touchdowns", ("RB", "WR", "TE")),
        Category("def_sacks", "Sacks", "sacks", ("DL", "LB")),
        Category("def_interceptions", "Interceptions", "interceptions", ("DB", "LB")),
        Category("def_tackles", "Tackles", "tackles", ("DL", "LB", "DB")),
        Category("def_fumbles_forced", "Forced fumbles", "forced fumbles", ("DL", "LB", "DB")),
    ]
}
# Columns that exist only after migration 0003, so they stay hidden until the feature is on.
NEEDS_FEATURE = {"def_tackles": "defense", "def_fumbles_forced": "defense"}


def available() -> dict[str, Category]:
    return {
        k: c
        for k, c in CATEGORIES.items()
        if k not in NEEDS_FEATURE or settings.enabled(NEEDS_FEATURE[k])
    }


def friendly(v: float) -> int:
    """Round a raw percentile value to a number a person would say."""
    n = int(v)
    if n < 10:
        return max(1, n)
    if n < 100:
        return 5 * round(n / 5)
    step = 10 ** (len(str(n)) - 2)
    return int(step * round(n / step))
