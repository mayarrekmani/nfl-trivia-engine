"""Leaderboards, summed from answers the server checked. Nothing here comes from a client.

Also the signed-in player's daily rounds and streak.
"""

import uuid
from datetime import date, datetime, timedelta
from typing import Any

from sqlalchemy import Date, DateTime, String, cast, func, literal_column, select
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
    if mode == "daily":
        return _best_daily(_daily_runs(today))
    if mode == "endless":
        return _best(_endless_runs(today, level))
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
    if today:
        midnight = datetime.combine(today, datetime.min.time(), calendar.ZONE)
        q = q.where(UserAnswer.created_at >= midnight)
    return q.subquery()


def _daily_runs(today: date | None, since: date | None = None) -> Any:
    """One Ultimate Run per account per puzzle date. An answer after that date has ended does not
    count, so a finished day's board never changes."""
    day = Question.payload["daily"]["day"].astext
    ends = func.timezone(calendar.ZONE.key, cast(cast(day, Date) + literal_column("1"), DateTime))
    run = (
        select(
            SessionOwner.account_id.label("account_id"),
            day.label("day"),
            func.sum(UserAnswer.points).label("score"),
        )
        .join(Question, Question.session_id == SessionOwner.session_id)
        .join(GameSession, GameSession.id == Question.session_id)
        .join(UserAnswer, UserAnswer.question_id == Question.id)
        .where(
            GameSession.mode == "daily",
            Question.payload["daily"]["run"].astext.is_not(None),  # not the old three rounds
            UserAnswer.result == "correct",
            UserAnswer.created_at - func.coalesce(Question.started_at, Question.created_at)
            >= MIN_ANSWER,
            UserAnswer.created_at < ends,
        )
        .group_by(SessionOwner.account_id, day)
    )
    if today:
        run = run.where(day == today.isoformat())
    if since:  # ISO dates sort as text
        run = run.where(day >= since.isoformat())
    scored = run.subquery()
    # the tie-break: questions dealt, then when the last one ended. One left open (or closed by the
    # next day's run) counts as ending at midnight, so a finished day's order never moves.
    finished = func.max(func.least(func.coalesce(Question.revealed_at, ends), ends))
    dealing = (
        select(
            SessionOwner.account_id.label("account_id"),
            day.label("day"),
            func.count().label("asked"),
            finished.label("finished"),
        )
        .join(Question, Question.session_id == SessionOwner.session_id)
        .join(GameSession, GameSession.id == Question.session_id)
        .where(
            GameSession.mode == "daily",
            Question.payload["daily"]["run"].astext.is_not(None),
            Question.created_at < ends,
        )
        .group_by(SessionOwner.account_id, day)
    )
    if today:
        dealing = dealing.where(day == today.isoformat())
    if since:
        dealing = dealing.where(day >= since.isoformat())
    dealt = dealing.subquery()
    return (
        select(scored, dealt.c.asked, dealt.c.finished)
        .join(dealt, (dealt.c.account_id == scored.c.account_id) & (dealt.c.day == scored.c.day))
        .subquery()
    )


def _order(c: Any) -> tuple[Any, ...]:
    """Higher score, then fewer questions asked, then earlier finish (R943)."""
    return c.score.desc(), c.asked, c.finished


def _best_daily(runs: Any) -> Any:
    """Each account's best run, ranked with the tie-break."""
    best = (
        select(runs)
        .ext(distinct_on(runs.c.account_id))
        .order_by(runs.c.account_id, *_order(runs.c))
        .subquery()
    )
    return (
        select(
            Account.id.label("id"),
            Account.username.label("username"),
            best.c.score,
            func.rank().over(order_by=_order(best.c)).label("rank"),
        )
        .join(best, best.c.account_id == Account.id)
        .where(best.c.score > 0)
        .subquery()
    )


def winners(db: Session, since: date, places: int) -> list[tuple[str, uuid.UUID, int]]:
    """(day, account, rank) for the first `places` of each day from `since`, in one query.
    Never more than `places`: a dead heat falls to the account id."""
    runs = _daily_runs(None, since)
    rank = func.row_number().over(
        partition_by=runs.c.day, order_by=(*_order(runs.c), runs.c.account_id)
    )
    t = select(runs.c.day, runs.c.account_id, rank.label("rank")).where(runs.c.score > 0).subquery()
    top = db.execute(select(t.c.day, t.c.account_id, t.c.rank).where(t.c.rank <= places))
    return [(d, a, int(r)) for d, a, r in top]


def _endless_runs(today: date | None, level: str | None = None) -> Any:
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
        midnight = datetime.combine(today, datetime.min.time(), calendar.ZONE)
        run = run.where(GameSession.created_at >= midnight)
    return run.subquery()


def _best(runs: Any) -> Any:
    """Each account's best single run, ranked."""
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
) -> tuple[list[Any], Any | None, list[Any]]:
    """The top rows, the signed-in player's own row if they are on the board, and that row with the
    one just above and just below it."""
    today = calendar.puzzle_date(clock.now()) if period == "daily" else None
    t = _ranked(mode, today, level)
    top = list(db.execute(select(t).order_by(t.c.rank, t.c.username).limit(TOP)))
    if not user_id:
        return top, None, []
    mine = db.execute(select(t).where(t.c.id == user_id)).first()
    if mine is None:
        return top, None, []
    n = func.row_number().over(order_by=(t.c.rank, t.c.username)).label("n")
    lined = select(t, n).subquery()
    at = select(lined.c.n).where(lined.c.id == user_id).scalar_subquery()
    near = select(lined).where(lined.c.n.between(at - 1, at + 1)).order_by(lined.c.n)
    return top, mine, list(db.execute(near))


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
    """Days on which a step of the run, or the daily grid, was completed, not given up."""
    days: dict[str, set[str]] = {}
    for q in _rounds(db, user_id):
        over = q.revealed_at is not None or (q.ends_at and q.ends_at < clock.now())
        if over and completion.completed(db, q):
            tag = q.payload["daily"]
            days.setdefault(tag["day"], set()).add(str(tag["slot"]))
    played = {
        date.fromisoformat(d)
        for d, slots in days.items()
        if "grid" in slots or any(slot.isdigit() for slot in slots)
    }
    return calendar.streak(played, calendar.puzzle_date(clock.now()))
