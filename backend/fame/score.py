"""Fame score: pure functions over data frames, so the same input gives the same table."""

import pandas as pd

from app.engine import tuning as t

CATEGORIES = (
    "passing_yards", "passing_tds", "rushing_yards", "rushing_tds", "receptions",
    "receiving_yards", "receiving_tds", "def_sacks", "def_interceptions", "def_tackles",
)  # fmt: skip


def _pct(s: pd.Series, groups: pd.Series) -> pd.Series:
    return s.groupby(groups).rank(pct=True)


def performance(players: pd.DataFrame, seasons: pd.DataFrame) -> pd.Series:
    """0-100 per player_id. `seasons` holds regular-season rows only, one per player and year."""
    s = seasons.copy()
    s[list(CATEGORIES)] = s[list(CATEGORIES)].fillna(0).astype(float)
    career = s.groupby("player_id")[[*CATEGORIES, "games"]].sum()
    p = players.set_index("player_id")
    g = p["position_group"].reindex(career.index).fillna("?")
    best_career = pd.concat([_pct(career[c], g) for c in CATEGORIES], axis=1).max(axis=1)
    sg = s["player_id"].map(p["position_group"]).fillna("?")
    best_season = (
        pd.concat([_pct(s[c], sg) for c in CATEGORIES], axis=1)
        .max(axis=1)
        .groupby(s["player_id"])
        .max()
    )
    new, old, floor = t.FAME_RECENT
    last = p["last_season"].reindex(career.index).fillna(old)
    recency = (floor + (1 - floor) * (last.clip(old, new) - old) / (new - old)).clip(floor, 1)
    w = t.FAME_PERF
    score = 100 * (
        w[0] * best_career
        + w[1] * best_season.reindex(career.index).fillna(0)
        + w[2] * (career["games"].clip(upper=t.FAME_GAMES_CAP) / t.FAME_GAMES_CAP)
        + w[3] * recency
    )
    return score.where(~g.isin(["DL", "LB", "DB"]), score * t.FAME_DEFENCE)


def combine(perf: pd.Series, views: dict[str, int]) -> pd.DataFrame:
    """Blend performance with pageview percentiles; no certain article means a neutral attention."""
    attention = pd.Series(views, dtype=float).reindex(perf.index)
    pct = attention.rank(pct=True) * 100
    a, b = t.FAME_WEIGHTS
    fame = a * perf + b * pct.fillna(t.FAME_NEUTRAL_ATTENTION)
    return pd.DataFrame(
        {
            "fame_score": fame.clip(0, 100).round(2),
            "sources": pct.notna().map({True: "perf+wiki", False: "perf"}),
        }
    )


def tiers(fame: pd.DataFrame, players: pd.DataFrame, games: pd.Series) -> pd.DataFrame:
    """Add `tier`. Players without a photo or enough games get no row."""
    p = players.set_index("player_id")
    ok = fame.index.intersection(p.index[p["headshot_url"].notna()])
    ok = ok.intersection(games.index[games >= t.FAME_MIN_GAMES])
    out = fame.loc[ok].sort_values("fame_score", ascending=False, kind="stable")
    rank = pd.Series(range(len(out)), index=out.index)
    out["tier"] = "hard"
    start = 0
    for name, size in t.FAME_TIERS:
        out.loc[(rank >= start) & (rank < size), "tier"] = name
        start = size
    return pd.DataFrame(out)
