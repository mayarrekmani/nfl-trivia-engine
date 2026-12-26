# ruff: noqa: F811
"""R941-R946: level curve, rewards claimed once, one reset, published tie-break, privacy."""

import uuid
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session
from test_leaderboard import player
from test_packs import answered, claim, later, ledger_sum, me  # noqa: F401

import review_scores
from app.accounts import boards
from app.db.models import Account, GameSession, Question, SessionOwner, UserAnswer, WalletEntry
from app.engine import daily as calendar
from app.engine import progress
from app.engine import tuning as t
from app.nfl import prizes


def test_R941_the_curve_is_quick_at_first_and_loses_no_xp() -> None:
    assert t.LEVEL_BASE <= t.XP_CORRECT  # one right answer is a level
    total = 0
    for n in range(1, t.MAX_LEVEL):
        _, _, need = progress.level(total)
        assert progress.level(total + need - 1) == (n, need - 1, need)
        total += need
        assert progress.level(total)[:2] == (n + 1, 0)


def test_R942_a_level_reward_waits_and_is_claimed_once(client, db: Session, later) -> None:
    who = me()
    pid = uuid.UUID(who["x-player"])
    got = claim(client, answered(client, db, later), who)
    assert [g["level"] for g in got["progress"]["unclaimed"]] == [2]
    assert ledger_sum(db, pid) == got["coins"]  # nothing paid yet
    assert client.get("/progress", headers=who).json()["unclaimed"]  # still there on a new visit
    for _ in range(2):
        out = client.post("/progress/gifts/claim", headers=who)
        assert out.status_code == 200 and out.json()["unclaimed"] == []
    assert ledger_sum(db, pid) == got["coins"] + 35
    levels = select(func.count()).select_from(WalletEntry).where(WalletEntry.reason == "level")
    assert db.scalar(levels.where(WalletEntry.progress_id == pid)) == 1


def test_R943_the_day_turns_at_midnight_toronto() -> None:
    assert calendar.ZONE.key == "America/Toronto"
    assert calendar.puzzle_date(datetime(2026, 1, 2, 4, 59, tzinfo=UTC)) == date(2026, 1, 1)
    assert calendar.puzzle_date(datetime(2026, 1, 2, 5, 0, tzinfo=UTC)) == date(2026, 1, 2)


def _run(db: Session, name: str, day: date, asked: int, finished: int, score: int = 500):
    """A finished run: `asked` questions, the last one over `finished` seconds after noon."""
    account = Account(id=uuid.uuid4(), username=name, skeleton=name, password_hash="x")
    sess = GameSession(id=uuid.uuid4(), mode="daily", settings={})
    db.add_all([account, sess])
    db.flush()
    db.add(SessionOwner(session_id=sess.id, account_id=account.id))
    start = datetime.combine(day, datetime.min.time(), calendar.ZONE) + timedelta(hours=12)
    for n in range(asked):
        end = start + timedelta(seconds=finished - asked + n + 1)
        q = Question(
            session_id=sess.id, mode="player_identification", created_at=start, started_at=start,
            revealed_at=end, payload={"public": {}, "daily": {"day": day.isoformat(), "run": 1}},
        )  # fmt: skip
        db.add(q)
        db.flush()
        if n == 0:
            db.add(UserAnswer(question_id=q.id, submitted="x", result="correct", points=score,
                              created_at=start + timedelta(seconds=10)))  # fmt: skip
    db.flush()
    return account


def test_R943_ties_go_to_fewer_questions_then_the_earlier_finish(db: Session, clock) -> None:
    day = date(2026, 3, 8)  # the clocks change in Toronto this day
    clock.t = datetime(2026, 3, 9, 12, tzinfo=UTC)
    for name, asked, finished, score in (
        ("slow", 4, 900, 500), ("long", 6, 100, 500), ("quick", 4, 300, 500),
        ("low", 1, 10, 400), ("top", 9, 999, 600),
    ):  # fmt: skip
        _run(db, name, day, asked, finished, score)
    names = dict(db.execute(select(Account.id, Account.username)).all())
    won = boards.winners(db, day, t.PRIZE_PLACES)
    assert [names[a] for _, a, _ in sorted(won, key=lambda w: w[2])] == ["top", "quick", "slow"]
    top, _, _ = boards.board(db, "daily", "all", None)
    assert [r.username for r in top] == ["top", "quick", "slow", "long", "low"]
    assert [r.rank for r in top] == [1, 2, 3, 4, 5]


def test_R943_a_day_is_settled_once_and_at_most_three_win(db: Session, clock) -> None:
    day = date(2026, 6, 1)
    clock.t = datetime(2026, 6, 2, 12, tzinfo=UTC)
    for n in range(5):  # a dead heat in every way
        _run(db, f"same{n}", day, 3, 100)
    for _ in range(2):
        prizes.settle(db)
    from app.db.models import DailyPrize

    assert db.scalar(select(func.count()).select_from(DailyPrize)) == 3


def test_R946_a_board_shows_names_and_scores_only(client, db: Session, clock) -> None:
    clock.t = datetime(2026, 6, 1, 18, tzinfo=UTC)
    _run(db, "public_name", date(2026, 6, 1), 3, 100)
    for period in ("daily", "all"):
        got = client.get(f"/boards?mode=daily&period={period}").json()
        assert got["entries"], got
        assert set(got["entries"][0]) <= {"rank", "username", "score", "avatar"}


def test_R941_review_flags_answers_faster_than_reading(db: Session, clock) -> None:
    clock.t = datetime(2026, 6, 1, 18, tzinfo=UTC)
    account = _run(db, "quick_fingers", date(2026, 6, 1), 3, 100)
    for q in db.scalars(select(Question).where(Question.mode == "player_identification")):
        db.add(UserAnswer(question_id=q.id, submitted="y", result="correct", points=1,
                          created_at=q.started_at + timedelta(seconds=1)))  # fmt: skip
    db.flush()
    assert [r["username"] for r in review_scores.build(db)] == [account.username]


def test_R942_a_waiting_reward_moves_with_an_import_and_is_paid_once(client, db, later) -> None:
    anon = me()
    claim(client, answered(client, db, later), anon)
    web = player(client, "Mover")
    assert web.post("/progress/import", json={"player": anon["x-player"]}).status_code == 200
    again = client.post("/progress/gifts/claim", headers=anon)
    assert again.status_code in (200, 404)
    for _ in range(2):
        assert web.post("/progress/gifts/claim").json()["unclaimed"] == []
    paid = select(func.sum(WalletEntry.amount)).where(WalletEntry.reason == "level")
    assert db.scalar(paid) == 35
