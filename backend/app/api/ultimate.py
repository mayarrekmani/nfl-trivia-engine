"""NFL Ultimate Team cards (H4): the catalogue and one card's front and back."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select

from app.api.deps import Db, User, require
from app.api.progress import Anon, _row
from app.config import settings
from app.db.models import Card, CardInventory, PlayerProgress
from app.engine import clock
from app.engine import daily as calendar
from app.engine import tuning as t
from app.nfl import album, cardview, inventory, packs, upgrades
from app.nfl.pictures import pictures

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


@router.get("/owned")
def owned(db: Db, user: User, x_player: Anon = None) -> list[str]:
    """Players the caller holds a card of, for the badge in suggestions. Reading creates nothing."""
    where = (
        PlayerProgress.account_id == user.id
        if user
        else (PlayerProgress.id == x_player) & PlayerProgress.account_id.is_(None)
    )
    if not (user or x_player):
        return []
    held = (
        select(Card.player_id)
        .join(CardInventory, CardInventory.card_id == Card.card_id)
        .join(PlayerProgress, PlayerProgress.id == CardInventory.progress_id)
        .where(where)
    )
    return sorted(set(db.scalars(held)))


@router.post("/collection")
def collection(db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    """The player's cards. Grandfathered cards are folded in; nothing else is granted."""
    row = _row(db, user, x_player)
    rewards = None
    cards = inventory.open_book(db, row)
    faces = pictures(db, [c["player_id"] for c in cards])
    for c in cards:
        c.update({k: faces[c["player_id"]][k] for k in ("picture", "credit", "credit_url")})
    if settings.enabled("packs"):
        rewards = upgrades.settle(db, row, calendar.puzzle_date(clock.now()))
    out = {
        "cards": cards, "pages": album.pages(db), "unique": len(cards),
        "copies": sum(c["quantity"] for c in cards),
        "training": row.state.get("training", 0), "coins": packs.balance(db, row.id),
        "rewards": rewards,
        "costs": {
            "points": t.UPGRADE_POINTS, "coins": t.UPGRADE_COINS,
            "per_duplicate": dict(zip(t.RARITIES, t.TRAINING_POINTS, strict=True)),
        },
    }  # fmt: skip
    db.commit()
    return out
