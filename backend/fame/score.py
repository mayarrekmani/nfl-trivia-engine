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


def combine(perf: pd.Series, views: dict[str, int], shared: set[str] = frozenset()) -> pd.DataFrame:
    """Blend performance with pageview percentiles; no certain article means a neutral attention.

    A player in `shared` has a namesake, so no article can be trusted. A neutral value kept stars
    such as the two Josh Allens out of the top tiers, so their performance rank stands in.
    """
    attention = pd.Series(views, dtype=float).reindex(perf.index)
    pct = attention.rank(pct=True) * 100
    a, b = t.FAME_WEIGHTS
    stand_in = pd.Series(t.FAME_NEUTRAL_ATTENTION, index=perf.index, dtype=float)
    stand_in[perf.index.isin(shared)] = perf.rank(pct=True) * 100
    fame = a * perf + b * pct.fillna(stand_in)
    return pd.DataFrame(
        {
            "fame_score": fame.clip(0, 100).round(2),
            "sources": pct.notna().map({True: "perf+wiki", False: "perf"}),
        }
    )


def tiers(fame: pd.DataFrame, players: pd.DataFrame, games: pd.Series) -> pd.DataFrame:
    """Add `tier`. The tier sizes count players with a photo. A player without one who scores as
    high as the easy cut is Medium (a star whose card needs a tier; photo modes filter on the photo
    anyway). Everyone else without a photo, or without enough games, gets no row."""
    p = players.set_index("player_id")
    enough = fame.index.intersection(games.index[games >= t.FAME_MIN_GAMES])
    enough = enough.intersection(p.index)
    photo = p["headshot_url"].reindex(enough).notna()
    out = fame.loc[enough].sort_values("fame_score", ascending=False, kind="stable")
    shown = out[photo.reindex(out.index)].copy()
    shown["tier"] = "hard"
    start = 0
    for name, size in t.FAME_TIERS:
        shown.iloc[start : start + size, shown.columns.get_loc("tier")] = name
        start += size
    easy = shown.loc[shown["tier"] == "easy", "fame_score"]
    hidden = out[~photo.reindex(out.index)].copy()
    hidden = hidden[hidden["fame_score"] >= easy.min()] if len(easy) else hidden.iloc[:0]
    hidden["tier"] = "medium"
    both = pd.concat([shown, hidden])
    return pd.DataFrame(both.sort_values("fame_score", ascending=False, kind="stable"))
