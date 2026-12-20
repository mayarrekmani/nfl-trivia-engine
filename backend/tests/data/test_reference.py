"""Reference records and consistency checks on the really ingested database.

Skipped when the database holds no data; failing when REQUIRE_REFERENCE_DATA=1.
"""

import os
from collections.abc import Iterator

import pytest
from sqlalchemy import Connection, create_engine, text

from app.config import settings
from ingest.transform import STATS

COLS = ["games", *STATS]

# gsis ids of players whose whole career is 1999 or later
BRADY, BREES, FITZ, WITTEN, GATES = (
    "00-0019596",
    "00-0020531",
    "00-0022921",
    "00-0022127",
    "00-0021547",
)
LT, PETERSON, GORE, REED = "00-0020536", "00-0025394", "00-0023500", "00-0021377"

KUECHLY = "00-0029248"

# nflverse yardage differs from published totals by up to 11 yards over a career (see
# docs/data-rules.md), so yards may be off by 0.02%. Every other statistic must match exactly.
YARDS_TOLERANCE = 0.0002

# (player, season type, column, published total)
RECORDS = [
    (BRADY, "REG", "passing_tds", 649),
    (BRADY, "REG", "passing_yards", 89214),
    (BREES, "REG", "passing_tds", 571),
    (BREES, "REG", "passing_yards", 80358),
    (FITZ, "REG", "receiving_tds", 121),
    (FITZ, "REG", "receiving_yards", 17492),
    (WITTEN, "REG", "receptions", 1228),
    (GATES, "REG", "receiving_tds", 116),
    (LT, "REG", "rushing_tds", 145),
    (LT, "REG", "rushing_yards", 13684),
    (PETERSON, "REG", "rushing_tds", 120),
    (GORE, "REG", "rushing_yards", 16000),
    (REED, "REG", "def_interceptions", 64),
    (BRADY, "POST", "passing_tds", 88),
    (KUECHLY, "REG", "def_tackles", 1092),
    (KUECHLY, "REG", "def_fumbles_forced", 7),
]


@pytest.fixture(scope="module")
def db() -> Iterator[Connection]:
    eng = create_engine(settings.database_url)
    try:
        with eng.connect() as c:
            n = c.execute(text("select count(*) from player_career_stats")).scalar_one()
    except Exception:
        n = 0
    if not n:
        msg = "no ingested data in the database; run `python -m ingest`"
        if os.environ.get("REQUIRE_REFERENCE_DATA") == "1":
            pytest.fail(msg)
        pytest.skip(msg)
    with eng.connect() as c:
        yield c
    eng.dispose()


def one(db: Connection, sql: str, **p: object) -> int:
    return int(db.execute(text(sql), p).scalar_one())


@pytest.mark.parametrize(("pid", "stype", "col", "expected"), RECORDS)
def test_R25_reference_record(db, pid, stype, col, expected):
    if col not in loaded(db):
        pytest.skip(f"{col} is not in this database yet")
    got = one(
        db,
        f"select {col} from player_career_stats where player_id=:p and season_type=:t "
        "order by season_through desc limit 1",
        p=pid,
        t=stype,
    )
    allowed = expected * YARDS_TOLERANCE if col.endswith("_yards") else 0
    assert abs(got - expected) <= allowed


def loaded(db: Connection) -> list[str]:
    """The stat columns this database has: the newest need the migration."""
    sql = "select column_name from information_schema.columns where table_name = :t"
    have = set(db.execute(text(sql), {"t": "player_career_stats"}).scalars())
    return [c for c in COLS if c in have]


def test_R25_every_career_row_equals_season_sums(db):
    cols = loaded(db)
    per = ", ".join(f"sum({c}) as {c}" for c in cols)
    sums = ", ".join(f"sum({c}) over w as {c}" for c in cols)
    diff = " or ".join(f"s.{c} <> c.{c}" for c in cols)
    bad = one(
        db,
        f"""select count(*) from (select player_id, season_type, season as season_through, {sums}
              from (select player_id, season_type, season, {per}
                    from player_season_stats group by 1, 2, 3) p
              window w as (partition by player_id, season_type order by season)) s
            full join player_career_stats c using (player_id, season_type, season_through)
            where s.games is null or c.games is null or {diff}""",
    )
    assert bad == 0


def test_R24_no_duplicate_player_ids_and_aliases_resolve(db):
    assert one(db, "select count(*) - count(distinct player_id) from players") == 0
    assert (
        one(
            db,
            "select count(*) from player_aliases a left join players p using (player_id) "
            "where p.player_id is null",
        )
        == 0
    )


def test_R26_stats_and_team_history_match_both_ways(db):
    k = "player_id, team_id, season, season_type"
    assert (
        one(
            db,
            f"select count(*) from ((select {k} from player_season_stats except "
            f"select {k} from player_team_history) union all (select {k} from "
            f"player_team_history except select {k} from player_season_stats)) d",
        )
        == 0
    )


def test_R27_no_statistic_after_the_latest_season(db):
    latest = one(db, "select max(season) from games")
    for t in ("player_season_stats",):
        assert one(db, f"select max(season) from {t}") <= latest
    assert one(db, "select max(season_through) from player_career_stats") <= latest
    # career rows never read ahead of their own season
    assert (
        one(
            db,
            "select count(*) from player_career_stats c where season_through > "
            "(select max(season) from player_season_stats s where s.player_id = c.player_id "
            "and s.season_type = c.season_type)",
        )
        == 0
    )


def test_R29_every_season_has_one_scored_super_bowl(db):
    bad = db.execute(
        text(
            "select y.s from generate_series(1999, 2025) y(s) left join games g on g.season = y.s "
            "and g.game_type = 'SB' and g.home_score is not null and g.away_score is not null "
            "group by 1 having count(g.game_id) <> 1"
        )
    ).all()
    assert bad == []
