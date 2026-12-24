# ruff: noqa: B023  (the helpers are called only inside the iteration that defines them)
"""Build the card catalogue from the loaded database and fame table. Pure of the clock, so a
re-run on the same data gives the same cards."""

from typing import Any

import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.engine import tuning as t
from app.nfl.data import FIRST_SEASON

from . import rating, stats

SERIES_SLUG = {"Base": "base", "Peak Season": "peak", "Legend": "legend", "Special": "special"}


# Marquee names the fame quota misses: Jerry Rice, Deion Sanders, Jaylen Waddle
NAMED = ("00-0013639", "00-0014324", "00-0036613")


def career_team(seasons: pd.DataFrame) -> pd.Series:
    """Each player's team by games played for it; a tie goes to the first team code."""
    games = seasons.groupby(["player_id", "team"], as_index=False)["games"].sum()
    games = games.sort_values(["games", "team"], ascending=[False, True], kind="stable")
    return games.drop_duplicates("player_id").set_index("player_id")["team"]


def _frames(conn: Connection) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    cols = ", ".join(f"SUM(s.{c}) AS {c}" for c in rating.SUMS)
    seasons = pd.read_sql(
        text(
            f"SELECT p.player_id, p.position_group AS grp, s.season, {cols}, "
            "(ARRAY_AGG(s.team_id ORDER BY s.games DESC, s.team_id))[1] AS team "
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
            "p.last_season, p.headshot_url IS NOT NULL AS photo, f.fame_score, f.tier, "
            "b.rookie_season, b.weight, b.height "
            "FROM players p LEFT JOIN player_fame f USING (player_id) "
            "LEFT JOIN player_bio b USING (player_id) "
            "WHERE p.position_group = ANY(:g)"
        ),
        conn,
        params={"g": list(t.CATALOGUE_QUOTA)},
    )
    players["fame_score"] = players["fame_score"].astype(float)
    # same-name players stay apart: every join is on player_id
    seasons = rating.metrics(seasons)
    career = rating.metrics(seasons.groupby("player_id")[rating.SUMS].sum().reset_index())
    career["team"] = career_team(seasons).reindex(career["player_id"]).to_numpy()
    career["grp"] = career["player_id"].map(players.set_index("player_id")["grp"])
    body = players.set_index("player_id")[["weight", "height"]].astype(float)
    seasons = seasons.join(body, on="player_id")
    career = career.join(body, on="player_id")
    post = pd.read_sql(
        text(
            f"SELECT s.player_id, {cols} FROM player_season_stats s "
            "WHERE s.season_type = 'POST' GROUP BY s.player_id"
        ),
        conn,
    ).set_index("player_id")
    career["post"] = stats.postseason(post).reindex(career["player_id"]).fillna(0).to_numpy()
    return players, seasons, career


def _card(
    p: Any,
    series: str,
    row: pd.Series,
    pcts: pd.Series,
    career: pd.Series,
    year: int | None,
    five: dict[str, int],
    card_id: str | None = None,
) -> dict[str, Any]:
    fame = 0.0 if pd.isna(p.fame_score) else float(p.fame_score)
    overall = rating.with_clutch(rating.overall(pcts, career, fame, p.grp), five["clt"])
    if p.tier == "hard" or pd.isna(p.tier):
        overall = min(overall, t.HARD_TIER_CAP)
    # an existing card keeps its ID; a Legend that no longer rates as one becomes a Peak Season
    if series == "Legend" and overall < t.LEGEND_MIN:
        series = "Peak Season"
    inputs = {c: round(float(row[c]), 2) for _, c, _ in rating.ATTRS[p.grp]}
    inputs["games"] = int(row["games"])
    inputs["stats"] = five
    inputs["stats_model"] = t.STATS_VERSION
    where = "career" if year is None else f"{year} REG"
    return {
        "card_id": card_id or f"{p.player_id}:{SERIES_SLUG[series]}:{year or 'career'}",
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
        "rarity": rating.rarity(overall),
        "artwork_key": f"{p.grp.lower()}-{SERIES_SLUG[series]}",
        "attributes": rating.attributes(pcts, p.grp),
        "inputs": inputs,
    }


def build(conn: Connection, previous: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """`previous` is the committed catalogue: its cards are all kept, under the same IDs, and
    re-rated. New cards go to the fame quota, every Easy-tier player, and stars without a photo."""
    players, seasons, career = _frames(conn)
    cards: list[dict[str, Any]] = []
    old: dict[str, list[dict[str, Any]]] = {}
    for c in previous or []:
        old.setdefault(c["player_id"], []).append(c)
    for grp, quota in t.CATALOGUE_QUOTA.items():
        s = seasons[seasons["grp"] == grp]
        c = career[career["grp"] == grp]
        if c.empty:
            continue
        pool = s[s["games"] >= t.CARD_MIN_GAMES]
        cpool = c[c["games"] >= 2 * t.CARD_MIN_GAMES]
        sp, cp = rating.percentiles(pool, s, grp), rating.percentiles(cpool, c, grp)
        cv = rating.volume(c, cpool, grp)
        top = players[(players["grp"] == grp) & players["player_id"].isin(c["player_id"])]
        top = top.sort_values(["fame_score", "player_id"], ascending=[False, True])
        famous = set(top[top["fame_score"].notna()].head(quota)["player_id"])
        star = (top["tier"] == "easy") | ((top["tier"] == "medium") & ~top["photo"])
        wanted = top[top["player_id"].isin(famous | set(old) | set(NAMED)) | star]
        for n, p in enumerate(wanted.itertuples()):
            crow = c[c["player_id"] == p.player_id].iloc[0]
            ci = crow.name
            career_volume = cv.loc[ci]
            if p.rookie_season < FIRST_SEASON:  # years before the data must not count against him
                career_volume = career_volume.clip(lower=cp.loc[ci])
            all_years = s[s["player_id"] == p.player_id]
            mine = all_years[all_years["games"] >= t.CARD_MIN_GAMES]
            mine = all_years if mine.empty else mine
            fame = 0.0 if pd.isna(p.fame_score) else float(p.fame_score)

            def five(row: pd.Series, ref: pd.DataFrame) -> dict[str, int]:
                post = crow["post"]
                if p.rookie_season < FIRST_SEASON:  # his early playoffs are not in the data
                    famous_run = float(cpool["post"].max()) * (fame / 100) ** 6
                    post = max(post, famous_run)
                return stats.stats(grp, row, ref, post, cpool["post"], fame)

            score = {
                i: rating.with_clutch(
                    rating.overall(sp.loc[i], career_volume, p.fame_score, grp),
                    five(s.loc[i], pool)["clt"],
                )
                for i in mine.index
            }

            def season(series: str, i: Any, card_id: str | None = None) -> dict[str, Any]:
                year = int(s.loc[i, "season"])
                five_ = five(s.loc[i], pool)
                return _card(p, series, s.loc[i], sp.loc[i], career_volume, year, five_, card_id)

            def whole(card_id: str | None = None) -> dict[str, Any]:
                five_ = five(crow, cpool)
                return _card(p, "Legend", crow, cp.loc[ci], career_volume, None, five_, card_id)

            if p.player_id in old:  # re-rate what exists; add nothing that would change an ID
                for prior in old[p.player_id]:
                    year = prior["season_year"]
                    if year is None:
                        cards.append(whole(prior["card_id"]))
                        continue
                    rows = all_years[all_years["season"] == year]
                    if not rows.empty:
                        series = "Base" if ":base:" in prior["card_id"] else "Peak Season"
                        cards.append(season(series, rows.index[0], prior["card_id"]))
                continue
            best = max(score, key=score.__getitem__)
            if p.last_season >= t.BASE_FROM:
                recent = mine.sort_values("season").tail(2).index
                latest = max(recent, key=score.__getitem__)
                cards.append(season("Base", latest))
                if n < t.CATALOGUE_DOUBLE and best != latest:
                    cards.append(season("Peak Season", best))
            else:
                legend = whole()
                cards.append(
                    legend if legend["card_series"] == "Legend" else season("Peak Season", best)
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


def report(cards: list[dict[str, Any]], easy: dict[str, str] | None = None) -> str:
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
    if easy:
        out.append(f"\n## Easy-tier players ({len(easy)}) and their cards\n")
        out.append("| Player | Cards |\n|---|---|")
        have: dict[str, list[dict[str, Any]]] = {}
        for c in cards:
            have.setdefault(c["player_id"], []).append(c)
        for pid, name in sorted(easy.items(), key=lambda x: (x[1], x[0])):
            mine = sorted(have.get(pid, []), key=lambda c: -c["overall_rating"])
            text_ = ", ".join(
                f"{c['overall_rating']} {c['rarity']} {c['card_series']}" for c in mine
            )
            out.append(f"| {name} | {text_ or 'none'} |")
    return "\n".join(out) + "\n"
