"""Coins and packs (H6, flag `packs`). The client sends a pack name and an idempotency key only."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy import select

from app.api.deps import Db, User, require
from app.api.progress import Anon, _row
from app.db.models import Card, PlayerProgress
from app.engine import clock
from app.engine import daily as calendar
from app.engine import tuning as t
from app.nfl import cardview, packs

router = APIRouter(prefix="/packs", dependencies=[Depends(require("packs"))])


@router.get("")
def read(db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    """The shop and the balance. Reading creates nothing."""
    where = (
        PlayerProgress.account_id == user.id
        if user
        else (PlayerProgress.id == x_player) & PlayerProgress.account_id.is_(None)
    )
    row = db.scalars(select(PlayerProgress).where(where)).first() if user or x_player else None
    today = calendar.puzzle_date(clock.now())
    free = row or PlayerProgress(id=x_player, state={})  # a new visitor's Starter waits too
    return {
        "waiting": packs.waiting(db, free),
        "coins": packs.balance(db, row.id) if row else 0,
        "cap": t.COIN_DAILY_CAP,
        "left": packs.left_today(db, row.id, today) if row else t.COIN_DAILY_CAP,
        "packs": packs.shop(),
    }


def _opened(db: Db, got: dict[str, Any]) -> dict[str, Any]:
    cards = {
        c.card_id: c for c in db.scalars(select(Card).where(Card.card_id.in_(got["card_ids"])))
    }
    return {
        "coins": got["coins"],
        "replay": got["replay"],
        "cards": [cardview.summary(cards[i]) for i in got["card_ids"]],
    }


@router.post("/open/{key}")
def open_free(key: str, db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    """Open a waiting pack (the Starter or a goal reward). Opening it again shows the same cards."""
    row = _row(db, user, x_player)
    try:
        got = packs.open_waiting(db, row, key)
    except packs.PackError as e:
        db.rollback()
        raise HTTPException(e.status, e.message) from None
    out = _opened(db, got)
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
    out = _opened(db, got)
    db.commit()
    return out
