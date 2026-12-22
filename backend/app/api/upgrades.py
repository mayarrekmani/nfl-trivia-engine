"""Duplicates, upgrades and goals (H7, flag `packs`). The client names a card and a level only."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.api.deps import Db, User, require
from app.api.progress import Anon, _row
from app.engine import clock
from app.engine import daily as calendar
from app.nfl import packs, upgrades

router = APIRouter(prefix="/ultimate/cards", dependencies=[Depends(require("packs"))])


class UpgradeIn(BaseModel):
    to_level: int


def _day() -> Any:
    return calendar.puzzle_date(clock.now())


@router.post("/{card_id}/convert")
def convert(card_id: str, db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    row = _row(db, user, x_player)
    try:
        gained = upgrades.convert(db, row, card_id)
    except packs.PackError as e:
        db.rollback()
        raise HTTPException(e.status, e.message) from None
    out = {"gained": gained, "training": row.state.get("training", 0)}
    db.commit()
    return out


@router.post("/{card_id}/upgrade")
def upgrade(
    card_id: str, body: UpgradeIn, db: Db, user: User, x_player: Anon = None
) -> dict[str, Any]:
    row = _row(db, user, x_player)
    try:
        upgrades.upgrade(db, row, card_id, body.to_level, _day())
    except packs.PackError as e:
        db.rollback()
        raise HTTPException(e.status, e.message) from None
    rewards = upgrades.settle(db, row.id, _day())
    out = {
        "level": body.to_level,
        "training": row.state.get("training", 0),
        "coins": packs.balance(db, row.id),
        "rewards": rewards,
    }
    db.commit()
    return out
