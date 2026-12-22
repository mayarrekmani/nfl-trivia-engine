"""Build the card catalogue from the loaded database and fame table. Pure of the clock, so a
re-run on the same data gives the same cards."""

from typing import Any

import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.engine import tuning as t

from . import rating

SERIES_SLUG = {"Base": "base", "Peak Season": "peak", "Legend": "legend", "Special": "special"}


def _frames(conn: Connection) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    cols = ", ".join(f"SUM(s.{c}) AS {c}" for c in rating.SUMS)
    seasons = pd.read_sql(
        text(
            f"SELECT p.player_id, p.position_group AS grp, s.season, {cols}, "
            "(ARRAY_AGG(s.team_id ORDER BY s.games DESC))[1] AS team "
            "FROM players p JOIN player_season_stats s USING (player_id) "
            "WHERE s.season_type = 'REG' AND p.position_group = ANY(:g) "
            "GROUP BY p.player_id, p.position_group, s.season"
        ),
        conn,
        params={"g": list(t.CATALOGUE_QUOTA)},
    )
    players = pd.read_sql(
        text(
            "SELECT p.player_id, p.display_name, p.position, p.position_group AS grp, "
            "p.last_season, f.fame_score FROM players p JOIN player_fame f USING (player_id) "
            "WHERE p.position_group = ANY(:g)"
        ),
        conn,
        params={"g": list(t.CATALOGUE_QUOTA)},
    )
    players["fame_score"] = players["fame_score"].astype(float)
    # same-name players stay apart: every join is on player_id
    seasons = rating.metrics(seasons)
    career = rating.metrics(seasons.groupby("player_id")[rating.SUMS].sum().reset_index())
    career["team"] = (
        seasons.sort_values("games")
        .groupby("player_id")["team"]
        .last()
        .reindex(career["player_id"])
        .to_numpy()
    )
    career["grp"] = career["player_id"].map(players.set_index("player_id")["grp"])
    return players, seasons, career


def _card(p: Any, series: str, row: pd.Series, pcts: pd.Series, year: int | None) -> dict[str, Any]:
    overall = rating.overall(pcts, p.grp)
    inputs = {c: round(float(row[c]), 2) for _, c, _ in rating.ATTRS[p.grp]}
    inputs["games"] = int(row["games"])
    where = "career" if year is None else f"{year} REG"
    return {
        "card_id": f"{p.player_id}:{SERIES_SLUG[series]}:{year or 'career'}",
        "player_id": p.player_id,
        "display_name": p.display_name,
        "position": p.position,
        "team_at_edition": row["team"],
        "card_series": series,
        "season_year": year,
        "overall_rating": overall,
        "rating_source": "custom",
        "rating_formula_version": t.RATING_VERSION,
        "source_reference": f"nflverse {where} stats of {p.player_id}",
        "rarity": rating.rarity(overall, p.fame_score, series),
        "artwork_key": f"{p.grp.lower()}-{SERIES_SLUG[series]}",
        "attributes": rating.attributes(pcts, p.grp),
        "inputs": inputs,
    }


def build(conn: Connection) -> list[dict[str, Any]]:
    players, seasons, career = _frames(conn)
    cards: list[dict[str, Any]] = []
    for grp, quota in t.CATALOGUE_QUOTA.items():
        s = seasons[seasons["grp"] == grp]
        pool = s[s["games"] >= t.CARD_MIN_GAMES]
        c = career[career["grp"] == grp]
        cpool = c[c["games"] >= 2 * t.CARD_MIN_GAMES]
        sp, cp = rating.percentiles(pool, s, grp), rating.percentiles(cpool, c, grp)
        s_over = pd.Series({i: rating.overall(sp.loc[i], grp) for i in s.index})
        c_over = pd.Series({i: rating.overall(cp.loc[i], grp) for i in c.index})
        top = players[players["grp"] == grp].sort_values(
            ["fame_score", "player_id"], ascending=[False, True]
        )
        top = top[top["player_id"].isin(c["player_id"])].head(quota)
        for n, p in enumerate(top.itertuples()):
            mine = s[(s["player_id"] == p.player_id) & (s["games"] >= t.CARD_MIN_GAMES)]
            crow = c[c["player_id"] == p.player_id].iloc[0]
            ci = crow.name
            active = p.last_season >= t.BASE_FROM
            if mine.empty:
                continue
            best = s_over[mine.index].idxmax()
            if active:
                recent = mine.sort_values("season").tail(2).index
                latest = s_over[recent].idxmax()
                cards.append(
                    _card(p, "Base", s.loc[latest], sp.loc[latest], int(s.loc[latest, "season"]))
                )
                if n < t.CATALOGUE_DOUBLE and best != latest:
                    cards.append(
                        _card(
                            p, "Peak Season", s.loc[best], sp.loc[best], int(s.loc[best, "season"])
                        )
                    )
            elif c_over[ci] >= t.LEGEND_MIN:
                cards.append(_card(p, "Legend", crow, cp.loc[ci], None))
            else:
                cards.append(
                    _card(p, "Peak Season", s.loc[best], sp.loc[best], int(s.loc[best, "season"]))
                )
    return sorted(cards, key=lambda x: x["card_id"])


def validate(cards: list[dict[str, Any]]) -> list[str]:
    """Problems found; an empty list means the catalogue is clean."""
    bad: list[str] = []
    ids = [c["card_id"] for c in cards]
    if len(ids) != len(set(ids)):
        bad.append("duplicate card_id")
    for c in cards:
        if any(v is None for k, v in c.items() if k not in ("season_year", "team_at_edition")):
            bad.append(f"{c['card_id']}: missing field")
        if not 0 <= c["overall_rating"] <= 99:
            bad.append(f"{c['card_id']}: rating {c['overall_rating']}")
        if len(c["attributes"]) != 6:
            bad.append(f"{c['card_id']}: attributes")
        if c["rarity"] not in t.RARITIES:
            bad.append(f"{c['card_id']}: rarity")
    return bad


def report(cards: list[dict[str, Any]]) -> str:
    df = pd.DataFrame(cards)
    out = [
        "# Card catalogue\n",
        "Written by `python -m catalogue`; do not edit.\n",
        f"{len(df)} cards, {df['player_id'].nunique()} players, rating {t.RATING_VERSION}.\n",
    ]
    for col in ("position", "card_series", "rarity"):
        out.append(f"\n## By {col}\n\n| {col} | cards |\n|---|---|")
        out += [f"| {k} | {v} |" for k, v in df[col].value_counts().items()]
    out.append(f"\nRatings run from {df['overall_rating'].min()} to {df['overall_rating'].max()}.")
    return "\n".join(out) + "\n"
