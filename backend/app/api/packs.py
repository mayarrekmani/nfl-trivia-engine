"""Coins and packs (H6, flag `packs`). The client sends a pack name and an idempotency key only."""

import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import Db, User, require
from app.api.progress import Anon, _row
from app.db.models import Card, CardInventory, PackOpening, PlayerProgress
from app.engine import clock
from app.engine import daily as calendar
from app.engine import tuning as t
from app.nfl import cardview, packs, prizes

router = APIRouter(prefix="/packs", dependencies=[Depends(require("packs"))])


def _mine(db: Session, user: User, x_player: uuid.UUID | None) -> PlayerProgress | None:
    """The player's row, read only."""
    if user:
        where = PlayerProgress.account_id == user.id
    elif x_player:
        where = (PlayerProgress.id == x_player) & PlayerProgress.account_id.is_(None)
    else:
        return None
    return db.scalars(select(PlayerProgress).where(where)).first()


@router.get("")
def read(db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    """The shop and the balance. Reading creates nothing."""
    row = _mine(db, user, x_player)
    prizes.settle(db)
    db.commit()
    free = row or PlayerProgress(id=x_player, state={})  # a new visitor's Starter waits too
    return {
        "waiting": packs.waiting(db, free),
        "coins": packs.balance(db, row.id) if row else 0,
        "packs": packs.shop(),
    }


def _opened(db: Db, pid: uuid.UUID, got: dict[str, Any]) -> dict[str, Any]:
    cards = {
        c.card_id: c for c in db.scalars(select(Card).where(Card.card_id.in_(got["card_ids"])))
    }
    out = [cardview.summary(cards[i]) for i in got["card_ids"]]
    # a replayed request cannot say what was new then, so it says nothing
    for card, new in zip(out, got.get("new", []), strict=False):
        card["new"] = new
        card["points"] = 0 if new else t.TRAINING_POINTS[t.RARITIES.index(card["rarity"])]
    held = select(func.count()).select_from(CardInventory).where(CardInventory.progress_id == pid)
    return {
        "coins": got["coins"],
        "replay": got["replay"],
        "cards": out,
        "owned": db.scalar(held),
        "total": db.scalar(select(func.count()).select_from(Card)),
    }


@router.get("/opening/{key}")
def paid(key: str, db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    """The cards of a pack already bought, for a page that never showed them (R933). Charges and
    grants nothing; an unknown key is 404."""
    row = _mine(db, user, x_player)
    seen = db.get(PackOpening, (row.id, key)) if row else None
    if row is None or seen is None:
        raise HTTPException(404, "no such purchase")
    got = {"card_ids": seen.card_ids, "replay": True, "coins": packs.balance(db, row.id)}
    return _opened(db, row.id, got)


@router.post("/open/{key}")
def open_free(key: str, db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    """Open a waiting pack (the Starter or a goal reward). Opening it again shows the same cards."""
    row = _row(db, user, x_player)
    try:
        got = packs.open_waiting(db, row, key)
    except packs.PackError as e:
        db.rollback()
        raise HTTPException(e.status, e.message) from None
    out = _opened(db, row.id, got)
    db.commit()
    return out


@router.post("/{pack}/buy")
def buy(
    pack: str,
    db: Db,
    user: User,
    x_player: Anon = None,
    idempotency_key: Annotated[str | None, Header(max_length=64, min_length=8)] = None,
) -> dict[str, Any]:
    if not idempotency_key:
        raise HTTPException(422, "send an Idempotency-Key header")
    row = _row(db, user, x_player)  # locks the player's row, so two buys cannot interleave
    try:
        got = packs.buy(db, row.id, pack, idempotency_key, calendar.puzzle_date(clock.now()))
    except packs.PackError as e:
        db.rollback()
        raise HTTPException(e.status, e.message) from None
    out = _opened(db, row.id, got)
    db.commit()
    return out
