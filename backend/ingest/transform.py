"""Pure pandas transforms: raw nflverse frames in, load-ready tables out."""

import re
from dataclasses import dataclass
from typing import Any

import pandas as pd

from app.db.models import StatColumns
from app.nfl.names import normalize

STATS = [c for c in StatColumns.__annotations__ if c != "games"]
FRACTIONS = {"def_sacks": 1, "fantasy_points_ppr": 2}  # decimal places; the rest are whole
TACKLE_PARTS = ["def_tackles_solo", "def_tackles_with_assist", "def_tackle_assists"]
# Historical codes to the canonical code; nflverse stats already use LA, LAC and LV.
TEAM_MAP = {"OAK": "LV", "SD": "LAC", "STL": "LA", "LAR": "LA"}
# Everyday short forms, so "Matt Stafford" finds Matthew Stafford.
SHORT = {
    "Alexander": "Alex", "Andrew": "Drew", "Anthony": "Tony", "Benjamin": "Ben",
    "Cameron": "Cam", "Christopher": "Chris", "Daniel": "Dan", "David": "Dave",
    "Gabriel": "Gabe", "Gregory": "Greg", "Jacob": "Jake", "James": "Jim",
    "Jeffrey": "Jeff", "Jonathan": "Jon", "Joseph": "Joe", "Joshua": "Josh",
    "Kenneth": "Ken", "Matthew": "Matt", "Michael": "Mike", "Mitchell": "Mitch",
    "Nathaniel": "Nate", "Nicholas": "Nick", "Patrick": "Pat", "Robert": "Rob",
    "Samuel": "Sam", "Stephen": "Steve", "Steven": "Steve", "Thomas": "Tom",
    "Timothy": "Tim", "William": "Will", "Zachary": "Zach",
}  # fmt: skip
SUFFIX = re.compile(r"\s+(jr\.?|sr\.?|ii|iii|iv|v)$", re.I)


@dataclass
class Tables:
    players: pd.DataFrame
    teams: pd.DataFrame
    games: pd.DataFrame
    aliases: pd.DataFrame
    season_stats: pd.DataFrame
    team_history: pd.DataFrame
    career_stats: pd.DataFrame
    bio: pd.DataFrame
    orphan_rows: int  # weekly rows dropped because the player is unknown
    no_team_rows: int  # weekly rows dropped because the source names no team


def canon(s: pd.Series) -> pd.Series:
    return s.replace(TEAM_MAP)


def make_teams(raw: pd.DataFrame) -> pd.DataFrame:
    t = raw[~raw.team_abbr.isin(TEAM_MAP)]
    return pd.DataFrame(
        {
            "team_id": t.team_abbr,
            "name": t.team_name,
            "nickname": t.team_nick,
            "logo_url": t.team_logo_espn,
            "color": t.team_color,
            "color2": t.team_color2,
        }
    ).reset_index(drop=True)


def make_games(raw: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "game_id": raw.game_id,
            "season": raw.season,
            "season_type": raw.game_type.map(lambda g: "REG" if g == "REG" else "POST"),
            "game_type": raw.game_type,
            "week": raw.week,
            "game_date": pd.to_datetime(raw.gameday).dt.date,
            "home_team": canon(raw.home_team),
            "away_team": canon(raw.away_team),
            "home_score": raw.home_score,
            "away_score": raw.away_score,
        }
    )


def make_season_stats(weekly: pd.DataFrame) -> pd.DataFrame:
    """One row per player, season, season type and team; games = distinct weeks."""
    w = weekly.assign(
        team_id=canon(weekly.team),
        def_tackles=weekly.reindex(columns=TACKLE_PARTS).sum(axis=1),
    )
    keys = ["player_id", "season", "season_type", "team_id"]
    g = w.groupby(keys)
    out = g[STATS].sum(min_count=1).fillna(0)
    out["games"] = g["week"].nunique()
    for c in STATS:
        places = FRACTIONS.get(c, 0)
        out[c] = out[c].round(places)
        if not places:
            out[c] = out[c].astype("int64")
    return out.reset_index()[[*keys, "games", *STATS]]


def make_team_history(season: pd.DataFrame) -> pd.DataFrame:
    """Participation rule: at least one weekly row for the team, season and type."""
    return season[["player_id", "team_id", "season", "season_type", "games"]].copy()


def make_career(season: pd.DataFrame) -> pd.DataFrame:
    """Cumulative totals per player and season type, one row per season played."""
    cols = ["games", *STATS]
    per = season.groupby(["player_id", "season_type", "season"])[cols].sum().reset_index()
    per = per.sort_values(["player_id", "season_type", "season"])
    per[cols] = per.groupby(["player_id", "season_type"])[cols].cumsum()
    per = per.round(FRACTIONS)  # float sums drift
    return per.rename(columns={"season": "season_through"})


def alias_names(p: dict[Any, Any]) -> set[str]:
    display = str(p["display_name"] or "")
    suffix = p["suffix"] if isinstance(p["suffix"], str) else ""
    m = SUFFIX.search(display)
    suffix = suffix or (m.group(1) if m else "")
    names = {display, SUFFIX.sub("", display)}
    for first in (p["first_name"], p["common_first_name"], p["football_name"]):
        if isinstance(first, str) and isinstance(p["last_name"], str):
            names |= {f"{f} {p['last_name']}" for f in (first, SHORT.get(first, first))}
    if suffix:
        names |= {f"{n} {suffix}" for n in list(names) if not SUFFIX.search(n)}
    return {n for n in names if n.strip()}


def make_aliases(players: pd.DataFrame) -> pd.DataFrame:
    rows = {
        (p["gsis_id"], normalize(n)): n for p in players.to_dict("records") for n in alias_names(p)
    }
    df = pd.DataFrame(
        [(pid, a, norm) for (pid, norm), a in rows.items()],
        columns=["player_id", "alias", "normalized"],
    )
    return df[df.normalized != ""].reset_index(drop=True)


def make_players(raw: pd.DataFrame, weekly: pd.DataFrame) -> pd.DataFrame:
    seen = weekly.groupby("player_id").season.agg(["min", "max"])
    p = raw.set_index("gsis_id")
    top = int(weekly.season.max())
    out = pd.DataFrame(
        {
            "display_name": p.display_name,
            "first_name": p.first_name,
            "last_name": p.last_name,
            "position": p.position,
            "position_group": p.position_group,
            "birth_date": pd.to_datetime(p.birth_date, errors="coerce").dt.date,
            "headshot_url": p.headshot,
            "first_season": seen["min"],
            "last_season": seen["max"],
        }
    )
    # Injured, suspended and unsigned players are not retired, and nobody has played in week 1 yet.
    out["active"] = (p.status != "RET") & (out.last_season >= top - 1)
    return out.rename_axis("player_id").reset_index()


BIO_NUMBERS = ["draft_year", "draft_round", "draft_pick", "height", "weight", "jersey_number"]


def make_bio(raw: pd.DataFrame) -> pd.DataFrame:
    r = raw.reindex(columns=["gsis_id", "college_name", "rookie_season", *BIO_NUMBERS])
    out = pd.DataFrame({"player_id": r.gsis_id, "college": r.college_name})
    for c in [*BIO_NUMBERS, "rookie_season"]:
        out[c] = pd.to_numeric(r[c], errors="coerce").round().astype("Int64")
    return out.reset_index(drop=True)


def transform(raw: dict[str, pd.DataFrame]) -> Tables:
    weekly = raw["stats"]
    known = weekly.player_id.isin(raw["players"].gsis_id)
    has_team = weekly.team.notna()
    no_team = int((known & ~has_team).sum())
    weekly = weekly[known & has_team]
    season = make_season_stats(weekly)
    return Tables(
        players=make_players(raw["players"], weekly),
        teams=make_teams(raw["teams"]),
        games=make_games(raw["schedules"]),
        aliases=make_aliases(raw["players"]),
        season_stats=season,
        team_history=make_team_history(season),
        career_stats=make_career(season),
        bio=make_bio(raw["players"]),
        orphan_rows=int((~known).sum()),
        no_team_rows=no_team,
    )
