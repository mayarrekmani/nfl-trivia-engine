"""Aggregate daily counters (R861): an event name and a day, nothing about the player."""

from sqlalchemy import inspect
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db.models import DailyCount
from app.engine import clock
from app.engine import daily as calendar

_ready = False


def count(db: Session, name: str) -> None:
    """One more of `name` today, in the caller's transaction."""
    global _ready  # main deploys before the owner migrates: until 0018, nothing is counted
    _ready = _ready or inspect(db.connection()).has_table(DailyCount.__tablename__)
    if _ready:
        db.execute(
            insert(DailyCount)
            .values(day=calendar.puzzle_date(clock.now()), name=name, n=1)
            .on_conflict_do_update(index_elements=["day", "name"], set_={"n": DailyCount.n + 1})
        )
