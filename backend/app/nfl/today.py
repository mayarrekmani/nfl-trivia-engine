"""Today's three goals, personal bests and collection completion (R840, R841).

Everything is read from rows the server already wrote; the client sends only a goal's key.
The goals are the same for everyone on a day, so importing a guest record cannot claim a
second set: the wallet's (reason, ref) is the same for both and is kept once.
"""

import random
import uuid
from collections.abc import Callable
from datetime import date, datetime, timedelta
from typing import Any

from sqlalchemy import Integer, func, select
from sqlalchemy.orm import Session

from app.db.models import (
    BattleResult,
    Card,
    CardInventory,
    PackOpening,
    PlayerProgress,
    Question,
    Season,
    SeasonGame,
    UserAnswer,
    WalletEntry,
    XpAward,
)
from app.engine import daily as calendar
from app.engine import tuning as t
from app.nfl import rollcall

REASON = "objective"


def picks(day: date, enabled: Callable[[str], bool]) -> list[str]:
    pool = [k for k, (_, _, _, f) in t.OBJECTIVES.items() if f is None or enabled(f)]
    return random.Random(f"objectives:{day.isoformat()}").sample(pool, t.OBJECTIVES_PER_DAY)


def values(
    db: Session, row: PlayerProgress, day: date, enabled: Callable[[str], bool]
) -> dict[str, int]:
    rounds, answers, modes, runs = db.execute(
        select(
            func.count(),
            func.coalesce(func.sum(XpAward.correct), 0),
            func.count(XpAward.mode.distinct()),
            func.count().filter(XpAward.mode == "daily"),
        ).where(XpAward.progress_id == row.id, XpAward.day == day, XpAward.xp > 0)
    ).one()
    start = datetime.combine(day, datetime.min.time(), calendar.ZONE)
    opened = db.scalar(
        select(func.count())
        .select_from(PackOpening)
        .where(
            PackOpening.progress_id == row.id,
            PackOpening.created_at >= start,
            PackOpening.created_at < start + timedelta(days=1),
        )
    )
    return {
        "answers": int(answers),
        "rounds": int(rounds),
        "modes": int(modes),
        "pack": int(opened or 0),
        "daily": int(runs),
        "battle": int(row.state.get("fought") == day.isoformat()),
        "season": int(row.state.get("seasoned") == day.isoformat()),
        "rollcall": int(
            enabled("rollcall")  # its table exists once the flag is on
            and (a := rollcall.mine(db, row.id, day)) is not None
            and a.finished_at is not None
        ),
    }


def claimed(db: Session, pid: uuid.UUID, day: date) -> set[str]:
    q = select(WalletEntry.ref).where(
        WalletEntry.progress_id == pid,
        WalletEntry.reason == REASON,
        WalletEntry.ref.startswith(f"{day.isoformat()}:"),
    )
    return {ref.split(":", 1)[1] for ref in db.scalars(q)}


def goals(
    db: Session, row: PlayerProgress | None, day: date, enabled: Callable[[str], bool]
) -> list[dict[str, Any]]:
    got = values(db, row, day, enabled) if row else {}
    done = claimed(db, row.id, day) if row else set()
    out = []
    for key in picks(day, enabled):
        title, goal, coins, _ = t.OBJECTIVES[key]
        value = min(goal, got.get(key, 0))
        out.append(
            {
                "key": key,
                "title": title,
                "value": value,
                "goal": goal,
                "coins": coins,
                "claimed": key in done,
            }  # fmt: skip
        )
    return out


def claim(db: Session, row: PlayerProgress, key: str, day: date, goal: dict[str, Any]) -> None:
    """The caller holds the row lock, has checked the goal is met and not yet claimed."""
    db.add(
        WalletEntry(
            progress_id=row.id,
            amount=goal["coins"],
            reason=REASON,
            ref=f"{day.isoformat()}:{key}",
            day=day,
        )  # fmt: skip
    )


def bests(db: Session, pid: uuid.UUID) -> dict[str, int]:
    """The best Ultimate Run, the most wins in a season, titles won and battle trophies."""
    runs = (
        select(func.sum(UserAnswer.points).label("score"))
        .select_from(XpAward)
        .join(Question, Question.id == XpAward.question_id)
        .join(UserAnswer, UserAnswer.question_id == Question.id)
        .where(XpAward.progress_id == pid, XpAward.mode == "daily")
        .group_by(Question.session_id)
        .subquery()
    )
    wins = (
        select(func.count().label("wins"))
        .select_from(SeasonGame)
        .join(Season, Season.id == SeasonGame.season_id)
        .where(Season.progress_id == pid, SeasonGame.result["won"].astext == "true")
        .group_by(Season.id)
        .subquery()
    )
    trophies = select(func.sum(BattleResult.trophies)).where(BattleResult.progress_id == pid)
    return {
        "run": int(db.scalar(select(func.max(runs.c.score).cast(Integer))) or 0),
        "season_wins": int(db.scalar(select(func.max(wins.c.wins))) or 0),
        "trophies": int(db.scalar(trophies) or 0),
    }


def collection(db: Session, pid: uuid.UUID | None) -> dict[str, int]:
    held = select(func.count()).select_from(CardInventory).where(CardInventory.progress_id == pid)
    return {
        "owned": (db.scalar(held) or 0) if pid else 0,
        "total": db.scalar(select(func.count()).select_from(Card)) or 0,
    }
