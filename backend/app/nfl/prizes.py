"""The daily prize (R702): the top of a finished day's Ultimate Run gets one Ultimate pack each.

Settled by whoever visits first afterwards, because the free server sleeps. A day's board can no
longer change once the day is over, so settling twice writes the same rows and the second time
writes nothing.
"""

import uuid
from datetime import date, timedelta
from typing import Any

from sqlalchemy import inspect, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.accounts import boards
from app.db.models import DailyPrize, PackOpening, PlayerProgress
from app.engine import clock, progress
from app.engine import daily as calendar
from app.engine import tuning as t


def _ready(db: Session) -> bool:
    return inspect(db.connection()).has_table(DailyPrize.__tablename__)  # migrated yet?


def _row(db: Session, account_id: uuid.UUID) -> uuid.UUID:
    """A player who never claimed a reward has no progress row yet."""
    new = {"id": uuid.uuid4(), "account_id": account_id, "state": progress.new_state()}
    db.execute(insert(PlayerProgress).values(**new).on_conflict_do_nothing())
    mine = select(PlayerProgress.id).where(PlayerProgress.account_id == account_id)
    return db.scalars(mine).one()


def settle(db: Session) -> None:
    """Every finished day of the last week that has no winners yet. The caller commits."""
    if not _ready(db):
        return
    # a few minutes' grace, so an answer given just before midnight is stored before its day closes
    today = calendar.puzzle_date(clock.now() - timedelta(minutes=t.PRIZE_GRACE_MINUTES))
    since = today - timedelta(days=t.PRIZE_LOOKBACK_DAYS)
    done = set(db.scalars(select(DailyPrize.day).where(DailyPrize.day >= since)))
    # shortcut: "done" is "has a winner"; if every winner of a day deletes their account within the
    # week, the next in line wins it. Record settled days if that is ever abused.
    for text, account_id, rank in boards.winners(db, since, t.PRIZE_PLACES):
        day = date.fromisoformat(text)
        if day < today and day not in done:
            db.execute(
                insert(DailyPrize)
                .values(day=day, progress_id=_row(db, account_id), rank=rank)
                .on_conflict_do_nothing()
            )
    db.flush()


def key(day: date) -> str:
    return f"prize-{t.PRIZE_PACK}-{day.isoformat()}"


def waiting(db: Session, pid: uuid.UUID | None) -> list[dict[str, Any]]:
    """Prizes not yet opened. The pack opening is what marks one as claimed."""
    if pid is None or not _ready(db):
        return []
    rows = db.scalars(select(DailyPrize).where(DailyPrize.progress_id == pid))
    return [
        {"id": key(p.day), "day": p.day.isoformat(), "rank": p.rank}
        for p in rows
        if db.get(PackOpening, (pid, key(p.day))) is None
    ]
