"""Card stats, model s1 (R640): STR, SPD, SKL, DEF and CLT from 0 to 100. Pure functions.

A stat is 40 + 60 x the weighted percentile of its inputs inside the position group. The data holds
no 40-yard time, strength test or fourth-quarter split, so some stats are documented proxies
(docs/game-design.md): weight and height, lightness, per-game yardage and postseason production.
"""

import pandas as pd

NAMES = ("str", "spd", "skl", "def", "clt")
# group -> stat -> ((column, weight), ...); a tuple of two numbers is a proxy range by body weight
_BIG = (("weight", 1), ("height", 1))
_PASS_CATCHER: dict[str, tuple] = {
    "str": _BIG,
    "spd": (("ypc", 1), ("light", 1), ("rec_ypg", 1)),
    "skl": (("receptions", 1), ("receiving_yards", 2), ("receiving_tds", 1.5)),
    "def": (10, 35),
}
RECIPES: dict[str, dict[str, tuple]] = {
    "QB": {
        "str": _BIG,
        "spd": (("rush_ypg", 1),),
        "skl": (("passing_yards", 2), ("passing_tds", 2), ("td_int", 1), ("pass_ypg", 1)),
        "def": (10, 30),
    },
    "RB": {
        "str": (("weight", 1), ("rush_ypg", 1)),
        "spd": (("rush_ypg", 1), ("light", 1), ("ypc", 0.5)),
        "skl": (("total_yards", 2), ("total_tds", 1.5)),
        "def": (10, 35),
    },
    "WR": _PASS_CATCHER,
    "TE": _PASS_CATCHER,
    "DL": {
        "str": (("weight", 1), ("def_fumbles_forced", 1), ("def_sacks", 1)),
        "skl": (("takeaways", 1), ("def_sacks", 1)),
        "def": (("def_tackles", 1), ("def_sacks", 2), ("def_interceptions", 0.5)),
    },
    "LB": {
        "str": (("weight", 1), ("def_fumbles_forced", 1), ("def_tackles", 1)),
        "skl": (("takeaways", 1), ("def_sacks", 0.5)),
        "def": (("def_tackles", 2), ("def_sacks", 1.5), ("def_interceptions", 1)),
    },
    "DB": {
        "str": (("weight", 1), ("def_fumbles_forced", 1), ("def_tackles", 1)),
        "skl": (("takeaways", 1), ("def_interceptions", 1)),
        "def": (("def_interceptions", 2), ("def_tackles", 1.5), ("takeaways", 1)),
    },
}
# the data times nobody: a defender's speed is his position's range, higher the lighter he is
SPEED_RANGE = {"DL": (35, 75), "LB": (45, 82), "DB": (60, 96)}
CLUTCH_FAME = 5  # points the best-known player adds to CLT


def postseason(df: pd.DataFrame) -> pd.Series:
    """One number for what a player produced in the playoffs, from summed POST rows."""
    d = df.fillna(0).astype(float)
    return (
        3 * d["games"]
        + d["passing_yards"] / 100
        + 2 * d["passing_tds"]
        + (d["rushing_yards"] + d["receiving_yards"]) / 25
        + 4 * (d["rushing_tds"] + d["receiving_tds"])
        + 3 * d["def_sacks"]
        + 5 * d["def_interceptions"]
        + 3 * d["def_fumbles_forced"]
    )


def rank(pool: pd.Series, value: float) -> float:
    """The share of the pool this value is at or above (0-1); 0 for a missing value."""
    ref = pool.dropna().sort_values().to_numpy()
    if pd.isna(value) or not len(ref):
        return 0.0
    return float(ref.searchsorted(value, side="right") / len(ref))


def stats(
    group: str, row: pd.Series, pool: pd.DataFrame, post: float, posts: pd.Series, fame: float
) -> dict[str, int]:
    """`row` is the card's season or career, `pool` the group's seasons or careers to match."""

    def pct(col: str) -> float:
        if col == "light":
            return 1 - rank(pool["weight"], row["weight"]) if pd.notna(row["weight"]) else 0.5
        if col in ("weight", "height") and pd.isna(row[col]):
            return 0.5  # unknown body: the middle of the position
        return rank(pool[col], row[col])

    out: dict[str, float] = {}
    for name, recipe in RECIPES[group].items():
        if isinstance(recipe[0], int):
            lo, hi = recipe
            out[name] = lo + (hi - lo) * pct("weight")
        else:
            total = sum(w for _, w in recipe)
            out[name] = 40 + 60 * sum(w * pct(c) for c, w in recipe) / total
    if group in SPEED_RANGE:
        lo, hi = SPEED_RANGE[group]
        out["spd"] = lo + (hi - lo) * pct("light")
    # against the position's best playoff career, not by rank: most careers have no
    # playoffs, so ranks would put every playoff regular at the top. The root lifts the middle.
    full = float(posts.max()) or 1.0
    share = min(1.0, post / full) ** (1 / 3)
    out["clt"] = 40 + 55 * share + CLUTCH_FAME * fame / 100
    return {n: max(0, min(100, round(out[n]))) for n in NAMES}
