"""Coins and packs (H6). Every amount, card and rating comes from the server and the catalogue."""

import random
import uuid
from datetime import date
from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.db.models import Card, PackOpening, WalletEntry
from app.engine import tuning as t
from app.nfl import inventory


class PackError(Exception):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status, self.message = status, message


def balance(db: Session, pid: uuid.UUID) -> int:
    return db.scalar(select(func.coalesce(func.sum(WalletEntry.amount), 0)).where(
        WalletEntry.progress_id == pid)) or 0  # fmt: skip


def left_today(db: Session, pid: uuid.UUID, day: date) -> int:
    """Coins that rounds can still pay today."""
    today = db.scalar(select(func.coalesce(func.sum(WalletEntry.amount), 0)).where(
        WalletEntry.progress_id == pid, WalletEntry.day == day, WalletEntry.reason == "round"
    )) or 0  # fmt: skip
    return max(0, t.COIN_DAILY_CAP - today)


def earn(db: Session, pid: uuid.UUID, xp: int, ref: str, day: date) -> int:
    """Coins for a paid round: a share of its XP, within the day's cap. Paid once per round."""
    coins = min(round(xp * t.COIN_RATE), left_today(db, pid, day))
    if coins > 0:
        db.add(WalletEntry(progress_id=pid, amount=coins, reason="round", ref=ref, day=day))
    return max(coins, 0)


def shop() -> list[dict[str, Any]]:
    """What the pack page shows before anyone buys: price, size, guarantee and both odds rows."""
    out = []
    for key, p in t.PACKS.items():
        floor = t.RARITIES.index(p["min"])
        first = [o if i >= floor else 0 for i, o in enumerate(p["odds"])]
        out.append({
            "pack": key, "title": p["title"], "price": p["price"], "size": p["size"],
            "guarantee": f"The first card is {p['min']} or better",
            "series": p["series"] or "All series", "rarities": list(t.RARITIES),
            "odds": [round(o, 2) for o in p["odds"]],
            "first_card_odds": [round(100 * o / sum(first), 2) for o in first],
        })  # fmt: skip
    return out


def draw(pack: str, pool: list[Card], rng: random.Random) -> list[str]:
    """The first card uses the odds from the guaranteed rarity up; the others use all the odds.
    A rarity with no card in the pool is skipped and the rest keep their relative odds."""
    p = t.PACKS[pack]
    by = {r: sorted(c.card_id for c in pool if c.rarity == r) for r in t.RARITIES}
    floor = t.RARITIES.index(p["min"])
    out = []
    for slot in range(p["size"]):
        rs = [r for i, r in enumerate(t.RARITIES) if by[r] and (slot > 0 or i >= floor)]
        w = [p["odds"][t.RARITIES.index(r)] for r in rs]
        if not rs or sum(w) == 0:
            raise PackError(503, "this pack has no cards yet")
        out.append(rng.choice(by[rng.choices(rs, w)[0]]))
    return out


def buy(
    db: Session, pid: uuid.UUID, pack: str, key: str, day: date, rng: random.Random | None = None
) -> dict[str, Any]:
    """One transaction: the caller holds the player's row lock and commits. A repeated key returns
    the first result; nothing is charged or granted twice."""
    if pack not in t.PACKS:
        raise PackError(404, "no such pack")
    seen = db.get(PackOpening, (pid, key))
    if seen is not None:
        if seen.pack != pack:
            raise PackError(409, "that key was used for another pack")
        return {"card_ids": seen.card_ids, "replay": True, "coins": balance(db, pid)}
    price = t.PACKS[pack]["price"]
    if balance(db, pid) < price:
        raise PackError(402, "not enough coins")
    series = t.PACKS[pack]["series"]
    pool = list(
        db.scalars(select(Card).where(Card.card_series == series) if series else select(Card))
    )
    ids = draw(pack, pool, rng or random.SystemRandom())
    db.add(PackOpening(progress_id=pid, idem_key=key, pack=pack, card_ids=ids))
    db.add(WalletEntry(progress_id=pid, amount=-price, reason="pack", ref=key, day=day))
    db.flush()
    inventory.grant(db, pid, ids, "pack")
    db.flush()
    return {"card_ids": ids, "replay": False, "coins": balance(db, pid)}


def move(db: Session, src: uuid.UUID, dst: uuid.UUID) -> None:
    """Sign-up import: the browser's coins and pack history join the account's."""
    for table in (WalletEntry, PackOpening):
        db.execute(update(table).where(table.progress_id == src).values(progress_id=dst))
