"""R840, R841: today's goals are counted by the server and paid once."""

import uuid
from datetime import timedelta

from sqlalchemy import func, select
from test_leaderboard import later, player  # noqa: F401
from test_progress import answered, claim, me

from app.db.models import PackOpening, PlayerProgress, RollcallAttempt, WalletEntry, XpAward
from app.engine import clock
from app.engine import daily as calendar
from app.engine import tuning as t


def paid(db) -> int:
    q = select(func.coalesce(func.sum(WalletEntry.amount), 0))
    return db.scalar(q.where(WalletEntry.reason == "objective"))


def finish_everything(db, who: dict[str, str]) -> None:
    """Rows as the server would have written them for a very busy day."""
    pid = uuid.UUID(who["x-player"])
    day = calendar.puzzle_date(clock.now())
    for i in range(10):
        db.add(XpAward(question_id=uuid.uuid4(), progress_id=pid, day=day,
                       mode=("daily", "grid", "endless")[i % 3], xp=10, correct=1,
                       created_at=clock.now()))  # fmt: skip
    db.add(PackOpening(progress_id=pid, idem_key="busy-day-key", pack="standard", card_ids=[],
                       created_at=clock.now()))  # fmt: skip
    db.add(RollcallAttempt(id=uuid.uuid4(), progress_id=pid, day=day, puzzle_id="x", ranked=True,
                           started_at=clock.now(), ends_at=clock.now(), finished_at=clock.now(),
                           found=[], wrong=[], correct=0, score=0))  # fmt: skip
    row = db.get_one(PlayerProgress, pid)
    row.state = row.state | {"fought": day.isoformat(), "seasoned": day.isoformat()}
    db.commit()


def test_R841_three_goals_a_day_the_same_for_everyone(client) -> None:
    a = client.get("/today", headers=me()).json()
    b = client.get("/today", headers=me()).json()
    assert len(a["goals"]) == t.OBJECTIVES_PER_DAY
    assert [g["key"] for g in a["goals"]] == [g["key"] for g in b["goals"]]
    assert all(g["value"] == 0 and not g["claimed"] for g in a["goals"])


def test_R841_a_goal_pays_once_and_only_when_reached(client, db, later) -> None:  # noqa: F811
    who = me()
    claim(client, answered(client, db, later), who)
    goals = client.get("/today", headers=who).json()["goals"]
    key = goals[0]["key"]
    post = lambda k: client.post("/today/claim", json={"key": k}, headers=who)  # noqa: E731
    assert post("nonsense").status_code == 404
    short = next(g for g in goals if g["value"] < g["goal"])
    assert post(short["key"]).status_code == 409 and paid(db) == 0

    finish_everything(db, who)
    before = client.get("/today", headers=who).json()["coins"]
    got = post(key)
    assert got.status_code == 200, got.text
    assert got.json()["coins"] == before + goals[0]["coins"]
    assert post(key).status_code == 409 and paid(db) == goals[0]["coins"]
    # extra fields cannot raise the price
    r = client.post("/today/claim", json={"key": key, "coins": 999}, headers=who)
    assert r.status_code == 422


def test_R841_goals_reset_with_the_player_day(client, db, later, monkeypatch) -> None:  # noqa: F811
    who = me()
    claim(client, answered(client, db, later), who)
    today = client.get("/today", headers=who).json()
    now = clock.now()
    monkeypatch.setattr(clock, "now", lambda: now + timedelta(days=2))
    after = client.get("/today", headers=who).json()
    assert after["day"] != today["day"] and all(g["value"] == 0 for g in after["goals"])


def test_R840_bests_and_completion_come_from_stored_rows(client, db, later) -> None:  # noqa: F811
    who = me()
    got = claim(client, answered(client, db, later), who)
    view = client.get("/today", headers=who).json()
    assert view["bests"] == {"run": 0, "season_wins": 0, "trophies": 0}
    assert view["collection"]["owned"] == 0 and view["played_today"] and view["streak"] == 1
    assert got["collection"] == view["collection"]
