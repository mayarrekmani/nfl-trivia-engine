"""The squad (H8, flag `squad`): eight slots filled from owned cards."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.api.deps import Db, User, require
from app.api.progress import Anon, _row
from app.db.models import PlayerProgress
from app.nfl import battles, matchup, squad
from app.nfl.packs import PackError

router = APIRouter(prefix="/squad", dependencies=[Depends(require("squad"))])


def _saved(db: Db, row: PlayerProgress) -> dict[str, Any]:
    """The squad as shown after a change; rivals meet the hand that now comes from it."""
    battles.publish(db, row, battles.hand(db, row))
    out = squad.view(db, row)
    db.commit()
    return out


class SquadIn(BaseModel):
    slots: dict[str, str | None]


@router.get("")
def read(db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    out = squad.view(db, _row(db, user, x_player))
    db.commit()
    return out


@router.post("")
def save(body: SquadIn, db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    row = _row(db, user, x_player)
    try:
        squad.save(db, row, body.slots)
    except PackError as e:
        db.rollback()
        raise HTTPException(e.status, e.message) from None
    return _saved(db, row)


@router.post("/auto")
def auto(db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    """Save the best lineup the player's cards allow; the server picks it."""
    row = _row(db, user, x_player)
    squad.save(db, row, matchup.best(db, row))
    return _saved(db, row)


@router.get("/from-dream-team")
def from_dream_team(db: Db, user: User, x_player: Anon = None) -> dict[str, str | None]:
    """A starting point for the editor; nothing is saved until the player saves."""
    out = squad.from_dream_team(db, _row(db, user, x_player))
    db.commit()
    return out
