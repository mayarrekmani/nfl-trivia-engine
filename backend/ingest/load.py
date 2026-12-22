"""Checks and the single-transaction load."""

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy import Connection, Engine, delete, inspect, text
from sqlalchemy.dialects.postgresql import insert

from app.db import models as m

from .transform import STATS, Tables, transform

FAME_CSV = Path(__file__).resolve().parents[1] / "fame" / "fame.csv"
CARDS_JSON = Path(__file__).resolve().parents[1] / "catalogue" / "cards.json"
PHOTOS_CSV = Path(__file__).resolve().parents[1] / "photos" / "photos.csv"
_FAME_COLS = ["player_id", "fame_score", "tier", "sources"]
MAX_DROPPED_SHARE = 0.01  # weekly rows without a known player or a team


class CheckFailed(Exception):
    pass


def check_inputs(raw: dict[str, pd.DataFrame]) -> None:
    dup = raw["players"].gsis_id[raw["players"].gsis_id.duplicated()]
    if len(dup):
        raise CheckFailed(f"duplicate player ids: {sorted(set(dup))[:5]}")
    if raw["players"].gsis_id.isna().any():
        raise CheckFailed("player rows without an id")
    if n := int(raw["stats"].duplicated(["player_id", "season", "season_type", "week"]).sum()):
        raise CheckFailed(f"{n} duplicate weekly rows would be counted twice")


def check_tables(t: Tables, total_weekly: int) -> None:
    teams = set(t.teams.team_id)
    used = set(t.season_stats.team_id) | set(t.games.home_team) | set(t.games.away_team)
    if unknown := used - teams - {None}:
        raise CheckFailed(f"unknown teams: {sorted(map(str, unknown))}")
    print(f"stats rows dropped: {t.orphan_rows} unknown player, {t.no_team_rows} without a team")
    if (n := t.orphan_rows + t.no_team_rows) > MAX_DROPPED_SHARE * max(total_weekly, 1):
        raise CheckFailed(f"{n} weekly rows have no known player or no team")


def check_career(conn: Connection) -> None:
    """Every career row equals the running sum of that player's season rows."""
    present = _columns(conn, m.PlayerCareerStats)
    cols = [c for c in ["games", *STATS] if c in present]
    per = ", ".join(f"sum({c}) AS {c}" for c in cols)
    run = ", ".join(f"sum({c}) OVER w AS {c}" for c in cols)
    diff = " OR ".join(f"s.{c} <> c.{c}" for c in cols)
    bad = conn.execute(
        text(
            f"""SELECT count(*) FROM
            (SELECT player_id, season_type, season AS season_through, {run} FROM
              (SELECT player_id, season_type, season, {per} FROM player_season_stats
               GROUP BY player_id, season_type, season) p
              WINDOW w AS (PARTITION BY player_id, season_type ORDER BY season)) s
            FULL JOIN player_career_stats c USING (player_id, season_type, season_through)
            WHERE s.games IS NULL OR c.games IS NULL OR {diff}"""
        )
    ).scalar_one()
    if bad:
        raise CheckFailed(f"career totals differ from season sums in {bad} rows")


def _records(df: pd.DataFrame) -> list[dict[Any, Any]]:
    return df.astype(object).where(df.notna(), None).to_dict("records")


def _columns(conn: Connection, model: Any) -> set[str]:
    return {c["name"] for c in inspect(conn).get_columns(model.__tablename__)}


def _upsert(conn: Connection, model: Any, df: pd.DataFrame) -> None:
    pk = [c.name for c in model.__table__.primary_key.columns]
    ins = insert(model)
    sets = {c: ins.excluded[c] for c in df.columns if c not in pk}
    stmt = ins.on_conflict_do_update(index_elements=pk, set_=sets)
    for i in range(0, len(df), 5000):
        conn.execute(stmt, _records(df.iloc[i : i + 5000]))


def _replace(conn: Connection, model: Any, df: pd.DataFrame) -> None:
    conn.execute(delete(model))
    # A database that is not migrated yet lacks the newest columns: load what it has.
    present = _columns(conn, model)
    df = df[[c for c in df.columns if c in present]]
    cols = ", ".join(df.columns)
    rows = df.astype(object).where(df.notna(), None).itertuples(index=False, name=None)
    with conn.connection.cursor().copy(f"COPY {model.__tablename__} ({cols}) FROM STDIN") as cp:
        for row in rows:
            cp.write_row(row)


def load(conn: Connection, t: Tables) -> None:
    # Upsert what sessions and answers point at; replace what nothing points at.
    _upsert(conn, m.Team, t.teams)
    _upsert(conn, m.Player, t.players)
    _upsert(conn, m.Game, t.games)
    _replace(conn, m.PlayerAlias, t.aliases)
    _replace(conn, m.PlayerSeasonStats, t.season_stats)
    _replace(conn, m.PlayerTeamHistory, t.team_history)
    _replace(conn, m.PlayerCareerStats, t.career_stats)
    if inspect(conn).has_table(m.PlayerBio.__tablename__):  # absent before migration 0004
        _replace(conn, m.PlayerBio, t.bio)
    if inspect(conn).has_table(m.PlayerFame.__tablename__):  # absent before migration 0008
        _replace(conn, m.PlayerFame, _fame(t.players))
    if inspect(conn).has_table(m.Card.__tablename__):  # absent before migration 0009
        _upsert(conn, m.Card, _cards(t.players, t.teams))  # cards are permanent: never replaced
        _replace(conn, m.CardPhoto, _photos(t.players))
    check_career(conn)


def _fame(players: pd.DataFrame) -> pd.DataFrame:
    """The committed table, minus players this load does not have."""
    df = pd.read_csv(FAME_CSV) if FAME_CSV.exists() else pd.DataFrame(columns=_FAME_COLS)
    return df[df["player_id"].isin(players["player_id"])]


def _cards(players: pd.DataFrame, teams: pd.DataFrame) -> pd.DataFrame:
    """The committed catalogue, minus players or teams this load does not have."""
    df = (
        pd.DataFrame(json.loads(CARDS_JSON.read_text(encoding="utf-8")))
        if CARDS_JSON.exists()
        else pd.DataFrame(columns=["card_id", "player_id"])
    )
    df = df[df["player_id"].isin(players["player_id"])]
    if "team_at_edition" in df:
        df["team_at_edition"] = df["team_at_edition"].where(
            df["team_at_edition"].isin(teams["team_id"]), None
        )
    return df


def _photos(players: pd.DataFrame) -> pd.DataFrame:
    cols = ["player_id", "url", "author", "license", "page_url", "action"]
    df = pd.read_csv(PHOTOS_CSV) if PHOTOS_CSV.exists() else pd.DataFrame(columns=cols)
    return df[df["player_id"].isin(players["player_id"])]


def record_imports(conn: Connection, meta: dict[str, dict[str, Any]]) -> None:
    for name, info in meta.items():
        ts = info.get("source_updated_at")
        conn.execute(
            insert(m.DataImport).values(
                source="nflverse",
                dataset=name,
                source_release=info["release"],
                source_updated_at=_parse(ts),
                row_count=info["rows"],
            )
        )


def _parse(ts: str | None) -> datetime | None:
    # timestamp.txt looks like "2026-12-19 03:05:10 EST"; EST/EDT are the only zones seen.
    if not ts:
        return None
    zones = {"EST": "-05:00", "EDT": "-04:00", "UTC": "+00:00"}
    day, clock, zone = ts.split()
    return datetime.fromisoformat(f"{day}T{clock}{zones.get(zone, '+00:00')}")


def run(raw: dict[str, pd.DataFrame], meta: dict[str, dict[str, Any]], engine: Engine) -> Tables:
    """Check, transform and load; any failure rolls back and leaves old data intact."""
    check_inputs(raw)
    tables = transform(raw)
    check_tables(tables, len(raw["stats"]))
    with engine.begin() as conn:
        load(conn, tables)
        record_imports(conn, meta)
    return tables
