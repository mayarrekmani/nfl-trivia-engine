# ruff: noqa: F811
"""R861: only totals are stored, and the owner's report prints no one."""

import uuid

from sqlalchemy import inspect, select
from test_leaderboard import player  # noqa: F401
from test_packs import catalogue  # noqa: F401
from test_squad import squad_of

import report
from app.db.models import DailyCount


def counted(db) -> dict[str, int]:
    return {r.name: r.n for r in db.scalars(select(DailyCount))}


def test_R861_events_add_up_in_one_row_a_day_with_nothing_about_who(client, db, catalogue) -> None:
    who, _, _ = squad_of(db, catalogue)
    for _ in range(2):
        assert client.post("/squad/auto", headers=who).status_code == 200
    assert client.post("/season/start", headers=who).status_code == 200
    assert counted(db) == {"squad_saved": 2, "season_started": 1}
    columns = {c["name"] for c in inspect(db.connection()).get_columns("daily_counts")}
    assert columns == {"day", "name", "n"}


def test_R861_the_report_reads_the_funnel_and_names_no_one(client, db, catalogue) -> None:
    anon = {"x-player": str(uuid.uuid4())}
    sess = client.post("/game/session", headers=anon, json={"mode": "player_identification"})
    assert sess.status_code == 201, sess.text
    got = report.build(db)
    assert got["first_round"] == {"started": 1, "completed": 0}
    assert got["return"]["D1"] == (0, 0)  # the next day is not over yet
    assert anon["x-player"] not in report.text(got) + str(got)
