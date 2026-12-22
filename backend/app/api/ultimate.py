"""NFL Ultimate Team cards (H4): the catalogue and one card's front and back."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import Db, require
from app.db.models import Card
from app.nfl import cardview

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
