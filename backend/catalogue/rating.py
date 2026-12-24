"""Rating v2: pure functions. Each position has six attributes, each a weighted stored stat.

An attribute is the percentile (0-1) of its stat among all seasons (or careers) of the position
group; overall blends it with the career's volume and the player's fame (game-design.md). Stored
with its inputs so a card can be recomputed.
"""

import pandas as pd

from app.engine import tuning as t

# (label, column, weight); columns are built by `metrics`
ATTRS: dict[str, tuple[tuple[str, str, float], ...]] = {
    "QB": (("Pass yards", "passing_yards", 2), ("Pass TD", "passing_tds", 2),
           ("Yards/game", "pass_ypg", 1), ("TD to INT", "td_int", 1),
           ("Rush yards", "rushing_yards", 0.5), ("Games", "games", 0.5)),
    "RB": (("Rush yards", "rushing_yards", 2), ("Rush TD", "rushing_tds", 1.5),
           ("Receptions", "receptions", 1), ("Rec yards", "receiving_yards", 1),
           ("Total TD", "total_tds", 1), ("Games", "games", 0.5)),
    "WR": (("Receptions", "receptions", 1.5), ("Rec yards", "receiving_yards", 2),
           ("Yards/catch", "ypc", 0.5), ("Rec TD", "receiving_tds", 1.5),
           ("Yards/game", "rec_ypg", 1), ("Games", "games", 0.5)),
    "DL": (("Tackles", "def_tackles", 1), ("Sacks", "def_sacks", 2),
           ("Interceptions", "def_interceptions", 0.5), ("Forced fumbles", "def_fumbles_forced", 1),
           ("Takeaways", "takeaways", 1), ("Games", "games", 0.5)),
}  # fmt: skip
ATTRS["TE"] = ATTRS["WR"]
ATTRS["LB"] = (
    ("Tackles", "def_tackles", 2), ("Sacks", "def_sacks", 1.5),
    ("Interceptions", "def_interceptions", 1), ("Forced fumbles", "def_fumbles_forced", 1),
    ("Takeaways", "takeaways", 1), ("Games", "games", 0.5),
)  # fmt: skip
ATTRS["DB"] = (
    ("Interceptions", "def_interceptions", 2), ("Tackles", "def_tackles", 1.5),
    ("Forced fumbles", "def_fumbles_forced", 1), ("Takeaways", "takeaways", 1.5),
    ("Sacks", "def_sacks", 0.5), ("Games", "games", 0.5),
)  # fmt: skip

SUMS = (
    "games passing_yards passing_tds passing_interceptions rushing_yards rushing_tds receptions "
    "receiving_yards receiving_tds def_sacks def_interceptions def_tackles def_fumbles_forced"
).split()


def metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Add the derived columns to rows of summed stats (a season or a career)."""
    d = df.copy()
    d[SUMS] = d[SUMS].fillna(0).astype(float)
    g = d["games"].clip(lower=1)
    d["pass_ypg"] = d["passing_yards"] / g
    d["rec_ypg"] = d["receiving_yards"] / g
    d["rush_ypg"] = d["rushing_yards"] / g
    d["total_yards"] = d["rushing_yards"] + d["receiving_yards"]
    d["td_int"] = d["passing_tds"] / (d["passing_interceptions"] + 1)
    d["ypc"] = d["receiving_yards"] / d["receptions"].clip(lower=1)
    d["total_tds"] = d["rushing_tds"] + d["receiving_tds"]
    d["takeaways"] = d["def_interceptions"] + d["def_fumbles_forced"]
    return d


def percentiles(pool: pd.DataFrame, rows: pd.DataFrame, group: str) -> pd.DataFrame:
    """For each of `rows`, the share of `pool` it ranks at or above, per attribute column."""
    cols = {c for _, c, _ in ATTRS[group]}
    out = pd.DataFrame(index=rows.index)
    for c in cols:
        ref = pool[c].sort_values().to_numpy()
        out[c] = pd.Series(ref).searchsorted(rows[c].to_numpy(), side="right") / len(ref)
    return out


def _mean(values: pd.Series, group: str) -> float:
    a = ATTRS[group]
    return float(sum(w * values[c] for _, c, w in a) / sum(w for _, _, w in a))


def volume(career: pd.DataFrame, pool: pd.DataFrame, group: str) -> pd.DataFrame:
    """For each career, how much of an outstanding career at the position it is, per column (0-1).
    Unlike a percentile this keeps separating the long careers from the merely good ones."""
    cols = {c for _, c, _ in ATTRS[group]}
    out = pd.DataFrame(index=career.index)
    for c in cols:
        full = float(pool[c].quantile(t.CAREER_FULL)) or 1.0
        out[c] = (career[c] / full).clip(0, 1)
    return out


def overall(pcts: pd.Series, career: pd.Series, fame: float, group: str) -> int:
    """v2: the percentile of the card's season or career, the whole career's volume, and fame."""
    w = t.RATING_WEIGHTS
    m = w[0] * _mean(pcts, group) + w[1] * _mean(career, group) + w[2] * (fame / 100) ** 2
    return min(99, t.RATING_BASE + round(t.RATING_SPAN * m))


def attributes(pcts: pd.Series, group: str) -> list[dict[str, int | str]]:
    return [
        {"label": lab, "value": max(1, min(99, round(100 * pcts[c])))} for lab, c, _ in ATTRS[group]
    ]


def with_clutch(base: int, clutch: int) -> int:
    """R642: clutch weighs in the overall rating, put on the rating's own scale first (CLT 40 is
    the lowest rating, 100 the highest) so that it moves players apart without lowering everyone."""
    scaled = t.RATING_BASE + t.RATING_SPAN * max(0, clutch - 40) / 60
    return min(99, round((1 - t.CLUTCH_WEIGHT) * base + t.CLUTCH_WEIGHT * scaled))


def rarity(rating: int) -> str:
    """Rarity follows the rating, so a higher card is never the more common one."""
    return [r for r, floor in zip(t.RARITIES, t.RARITY_FLOORS, strict=True) if rating >= floor][-1]
