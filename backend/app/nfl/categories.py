"""NFL statistic categories, difficulty tiers and the rules that tie them to positions."""

from dataclasses import dataclass

POSITION_GROUPS = ["QB", "RB", "WR", "TE", "DL", "LB", "DB", "OL", "SPEC"]
DIFFICULTIES = ["easy", "medium", "hard", "expert"]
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
    ]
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
