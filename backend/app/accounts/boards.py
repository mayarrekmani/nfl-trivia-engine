"""Leaderboards, summed from answers the server checked. Nothing here comes from a client.

Also the signed-in player's daily rounds and streak.
"""

import uuid
from datetime import date, datetime, timedelta
from typing import Any

from sqlalchemy import String, cast, func, select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.orm import Session

from app.db.models import Account, GameSession, Question, SessionOwner, UserAnswer
from app.engine import clock
from app.engine import daily as calendar
from app.nfl import completion

MODES = (
    "daily",
    "grid",
    "player_identification",
    "statistical_roulette",
    "random_generator",
    "career_detective",
    "endless",
)
TOP = 100
# an answer faster than a person can read the question does not count
MIN_ANSWER = timedelta(seconds=2)


def _ranked(mode: str, today: date | None, level: str | None = None) -> Any:
    if mode == "endless":
        return _best_runs(today, level)
    score = func.sum(UserAnswer.points)
    # the same question again adds nothing: only the first time an account was asked it counts
    asked = func.concat(
        Question.payload["daily"]["day"].astext,
        ":",
        func.coalesce(
            Question.payload["signature"].astext,
            Question.payload["target_player_id"].astext,
            cast(Question.id, String),
        ),
    )
    first = (
        select(Question.id.label("id"), SessionOwner.account_id.label("account_id"))
        .join(SessionOwner, SessionOwner.session_id == Question.session_id)
        .join(GameSession, GameSession.id == Question.session_id)
        .where(GameSession.mode == mode)
        .ext(distinct_on(SessionOwner.account_id, asked))
        .order_by(SessionOwner.account_id, asked, Question.created_at)
        .subquery()
    )
    q: Any = (
        select(
            Account.id.label("id"),
            Account.username.label("username"),
            score.label("score"),
            func.rank().over(order_by=score.desc()).label("rank"),
        )
        .join(first, first.c.account_id == Account.id)
        .join(Question, Question.id == first.c.id)
        .join(UserAnswer, UserAnswer.question_id == Question.id)
        .where(
            UserAnswer.result == "correct",
            UserAnswer.created_at - func.coalesce(Question.started_at, Question.created_at)
            >= MIN_ANSWER,
        )
        .group_by(Account.id)
        .having(score > 0)
    )
    if level:  # a board per difficulty keeps easy play from outranking hard play
        q = q.where(Question.payload["public"]["difficulty"].astext == level)
    if today and mode == "daily":  # by puzzle date, so a late answer stays on its own day
        q = q.where(Question.payload["daily"]["day"].astext == today.isoformat())
    elif today:
        midnight = datetime.combine(today, datetime.min.time(), calendar.NEW_YORK)
        q = q.where(UserAnswer.created_at >= midnight)
    return q.subquery()


def _best_runs(today: date | None, level: str | None = None) -> Any:
    """Endless ranks each account's best single run."""
    run = (
        select(
            SessionOwner.account_id.label("account_id"),
            func.sum(UserAnswer.points).label("score"),
        )
        .join(Question, Question.session_id == SessionOwner.session_id)
        .join(GameSession, GameSession.id == Question.session_id)
        .join(UserAnswer, UserAnswer.question_id == Question.id)
        .where(
            GameSession.mode == "endless",
            UserAnswer.result == "correct",
            UserAnswer.created_at - Question.started_at >= MIN_ANSWER,
        )
        .group_by(SessionOwner.account_id, GameSession.id)
    )
    if level:  # the level the run was set to climb to; older runs climbed all the way
        ceiling = func.coalesce(GameSession.settings["ceiling"].astext, "expert")
        run = run.where(ceiling == level)
    if today:
        midnight = datetime.combine(today, datetime.min.time(), calendar.NEW_YORK)
        run = run.where(GameSession.created_at >= midnight)
    runs = run.subquery()
    score = func.max(runs.c.score)
    return (
        select(
            Account.id.label("id"),
            Account.username.label("username"),
            score.label("score"),
            func.rank().over(order_by=score.desc()).label("rank"),
        )
        .join(runs, runs.c.account_id == Account.id)
        .group_by(Account.id)
        .having(score > 0)
        .subquery()
    )


def board(
    db: Session, mode: str, period: str, user_id: uuid.UUID | None, level: str | None = None
) -> tuple[list[Any], Any | None]:
    """The top rows, and the signed-in player's own row if they are on the board."""
    today = calendar.puzzle_date(clock.now()) if period == "daily" else None
    t = _ranked(mode, today, level)
    top = list(db.execute(select(t).order_by(t.c.rank, t.c.username).limit(TOP)))
    mine = db.execute(select(t).where(t.c.id == user_id)).first() if user_id else None
    return top, mine


def _rounds(db: Session, user_id: uuid.UUID) -> list[Question]:
    q = (
        select(Question)
        .join(SessionOwner, SessionOwner.session_id == Question.session_id)
        .where(SessionOwner.account_id == user_id, Question.payload.has_key("daily"))
    )
    return list(db.scalars(q))


def daily_session(db: Session, user_id: uuid.UUID, mode: str) -> GameSession | None:
    """The one session that holds this account's daily play of a mode, on every device."""
    q = (
        select(GameSession)
        .join(SessionOwner, SessionOwner.session_id == GameSession.id)
        .where(SessionOwner.account_id == user_id, GameSession.mode == mode)
        .order_by(GameSession.created_at)
    )
    if mode in ("grid", "connections"):  # free rounds have their own sessions
        q = q.join(Question, Question.session_id == GameSession.id).where(
            Question.payload.has_key("daily")
        )
    return db.scalars(q.limit(1)).first()


def lock(db: Session, user_id: uuid.UUID) -> None:
    """One daily start at a time per account, so two devices cannot make two sessions."""
    db.execute(select(Account.id).where(Account.id == user_id).with_for_update())


def streak(db: Session, user_id: uuid.UUID) -> int:
    """Days on which the three rounds or the daily grid were completed, not given up."""
    days: dict[str, set[str]] = {}
    for q in _rounds(db, user_id):
        over = q.revealed_at is not None or (q.ends_at and q.ends_at < clock.now())
        if over and completion.completed(db, q):
            tag = q.payload["daily"]
            days.setdefault(tag["day"], set()).add(str(tag["slot"]))
    played = {
        date.fromisoformat(d)
        for d, slots in days.items()
        if "grid" in slots or {"0", "1", "2"} <= slots
    }
    return calendar.streak(played, calendar.puzzle_date(clock.now()))
