"""NFL Ultimate Team cards (H4): the catalogue and one card's front and back."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import Db, User, require
from app.api.progress import Anon, _row
from app.db.models import Card
from app.nfl import cardview, inventory

router = APIRouter(prefix="/ultimate", dependencies=[Depends(require("ultimate"))])


@router.get("/cards")
def catalogue(db: Db) -> list[dict[str, Any]]:
    return cardview.catalogue(db)


@router.get("/cards/{card_id}")
def card(card_id: str, db: Db) -> dict[str, Any]:
    c = db.get(Card, card_id)
    if c is None:
        raise HTTPException(404, "no such card")
    return cardview.detail(db, c)


@router.post("/collection")
def collection(db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    """The player's cards. The first call grants the starter; earned cards are folded in."""
    row = _row(db, user, x_player)
    cards = inventory.open_book(db, row)
    db.commit()
    return {"cards": cards, "unique": len(cards), "copies": sum(c["quantity"] for c in cards)}
