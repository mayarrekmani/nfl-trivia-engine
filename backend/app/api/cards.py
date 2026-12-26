"""The collection book. Only players this person has already named are ever listed."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select

from app.api.deps import Db, User, require
from app.api.progress import Anon
from app.db.models import PlayerProgress
from app.nfl import cards

router = APIRouter(
    prefix="/cards", dependencies=[Depends(require("arcade")), Depends(require("cards"))]
)


class Card(BaseModel):
    player_id: str
    name: str
    position: str | None
    team: str | None
    years: str
    headshot_url: str | None
    credit: str | None = None
    credit_url: str | None = None
    tier: str
    stats: list[str]


class Share(BaseModel):
    key: str
    owned: int
    total: int


class Book(BaseModel):
    cards: list[Card]
    positions: list[Share]
    teams: list[Share]


@router.get("", response_model=Book)
def book(db: Db, user: User, x_player: Anon = None) -> Book:
    where = (
        PlayerProgress.account_id == user.id
        if user
        else (PlayerProgress.id == x_player) & PlayerProgress.account_id.is_(None)
    )
    row = db.scalars(select(PlayerProgress).where(where)).first() if user or x_player else None
    ids = cards.owned(db, row.id) if row else []
    return Book.model_validate({"cards": cards.build(db, ids)} | cards.completion(db, ids))
