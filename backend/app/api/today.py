"""The hub's "today": three goals, bests, collection completion (R840, R841)."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from app.api.deps import Db, User, require
from app.api.progress import Anon, _row
from app.config import settings
from app.db.models import PlayerProgress
from app.engine import clock
from app.engine import daily as calendar
from app.nfl import packs, today

router = APIRouter(prefix="/today", dependencies=[Depends(require(f)) for f in ("arcade", "packs")])


class ClaimIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    key: str = Field(max_length=16)


def _view(db: Db, row: PlayerProgress | None) -> dict[str, Any]:
    day = calendar.puzzle_date(clock.now())
    return {
        "day": day.isoformat(),
        "goals": today.goals(db, row, day, settings.enabled),
        "bests": today.bests(db, row.id) if row else {"run": 0, "season_wins": 0, "trophies": 0},
        "collection": today.collection(db, row.id if row else None),
        "coins": packs.balance(db, row.id) if row else 0,
        "streak": row.state["days"]["streak"] if row else 0,
        "played_today": row is not None and row.state["days"]["last"] == day.isoformat(),
    }


@router.get("")
def read(db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    """Reading creates nothing."""
    where = (
        PlayerProgress.account_id == user.id
        if user
        else (PlayerProgress.id == x_player) & PlayerProgress.account_id.is_(None)
    )
    row = db.scalars(select(PlayerProgress).where(where)).first() if user or x_player else None
    return _view(db, row)


@router.post("/claim")
def claim(body: ClaimIn, db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    row = _row(db, user, x_player)  # locks the player's row, so two claims cannot interleave
    day = calendar.puzzle_date(clock.now())
    goal = next(
        (g for g in today.goals(db, row, day, settings.enabled) if g["key"] == body.key), None
    )
    if goal is None:
        db.rollback()
        raise HTTPException(404, "not one of today's goals")
    if goal["claimed"] or goal["value"] < goal["goal"]:
        db.rollback()
        raise HTTPException(409, "already claimed" if goal["claimed"] else "goal not reached yet")
    today.claim(db, row, body.key, day, goal)
    db.flush()
    out = _view(db, row)
    db.commit()
    return out
