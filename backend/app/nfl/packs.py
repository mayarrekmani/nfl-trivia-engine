"""Coins and packs (H6). Every amount, card and rating comes from the server and the catalogue."""

import random
import uuid
from datetime import date
from typing import Any

from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from app.db.models import Card, PackOpening, PlayerProgress, WalletEntry
from app.engine import tuning as t
from app.nfl import inventory, prizes


class PackError(Exception):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status, self.message = status, message


def balance(db: Session, pid: uuid.UUID) -> int:
    return db.scalar(select(func.coalesce(func.sum(WalletEntry.amount), 0)).where(
        WalletEntry.progress_id == pid)) or 0  # fmt: skip


def earn(
    db: Session, pid: uuid.UUID, xp: int, ref: str, day: date, rate: float = t.COIN_RATE
) -> int:
    """Coins for a paid round: a share of its XP. Paid once per round."""
    coins = round(xp * rate)
    if coins > 0:
        db.add(WalletEntry(progress_id=pid, amount=coins, reason="round", ref=ref, day=day))
    return max(coins, 0)


def unearn(db: Session, pid: uuid.UUID, ref: str) -> None:
    """Takes back a round's coins before they join an account that already had them."""
    db.execute(delete(WalletEntry).where(
        WalletEntry.progress_id == pid, WalletEntry.reason == "round",
        WalletEntry.ref == ref))  # fmt: skip


# keys the server uses for free packs; a purchase may not take them
RESERVED = ("starter", "goal-", "prize-")


def _kind(key: str) -> str:
    """A free pack's type: a prize names it in its key, a goal reward is the goal pack."""
    return key.split("-")[1] if key.startswith("prize-") else t.GOAL_UNIQUE_PACK


def waiting(db: Session, row: PlayerProgress) -> list[dict[str, Any]]:
    """Free packs not yet opened: the one-time Starter and reached goals."""
    out = []
    if not row.state.get("starter"):
        out.append({"id": "starter", "title": "Starter", "size": sum(n for _, n in t.STARTER)})
    for key in row.state.get("waiting", []):
        if db.get(PackOpening, (row.id, key)) is None:
            p = t.PACKS[_kind(key)]
            out.append({"id": key, "title": p["title"], "size": p["size"]})
    won = t.PACKS[t.PRIZE_PACK]
    for prize in prizes.waiting(db, row.id):
        out.append({"id": prize["id"], "title": won["title"], "size": won["size"]})
    return out


def open_waiting(
    db: Session, row: PlayerProgress, key: str, rng: random.Random | None = None
) -> dict[str, Any]:
    """Open a free pack, once; the caller holds the row lock and commits."""
    seen = db.get(PackOpening, (row.id, key))
    if seen is not None and key.startswith(RESERVED):
        return {"card_ids": seen.card_ids, "replay": True, "coins": balance(db, row.id)}
    if not any(w["id"] == key for w in waiting(db, row)):
        raise PackError(404, "no such pack")
    pool = list(db.scalars(select(Card)))
    if not pool:
        raise PackError(503, "this pack has no cards yet")
    if key == "starter":
        pack, ids = "starter", inventory.starter_ids(pool, str(row.id))
        row.state = row.state | {"starter": True}
    else:
        pack = _kind(key)
        series = t.PACKS[pack]["series"]
        if series:
            pool = [c for c in pool if c.card_series == series]
        ids = draw(pack, pool, rng or random.SystemRandom())
        row.state = row.state | {"waiting": [k for k in row.state.get("waiting", []) if k != key]}
    db.add(PackOpening(progress_id=row.id, idem_key=key, pack=pack, card_ids=ids))
    db.flush()
    new = inventory.grant(db, row.id, ids, "starter" if key == "starter" else "goal")
    db.flush()
    return {"card_ids": ids, "new": new, "replay": False, "coins": balance(db, row.id)}


def shop() -> list[dict[str, Any]]:
    """What the pack page shows before anyone buys: price, size, guarantee and both odds rows."""
    out = []
    for key, p in t.PACKS.items():
        if p["price"] is None:
            continue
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
    if pack not in t.PACKS or t.PACKS[pack]["price"] is None:
        raise PackError(404, "no such pack")
    if key.startswith(RESERVED):
        raise PackError(422, "that key was used for another pack")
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
    new = inventory.grant(db, pid, ids, "pack")
    db.flush()
    return {"card_ids": ids, "new": new, "replay": False, "coins": balance(db, pid)}


def move(db: Session, src: uuid.UUID, dst: uuid.UUID) -> None:
    """Sign-up import: the browser's coins and pack history join the account's. A goal or pack key
    both already have was paid twice over, so the browser's copy of it is dropped."""
    mine = set(db.execute(select(WalletEntry.reason, WalletEntry.ref).where(
        WalletEntry.progress_id == dst)).tuples())  # fmt: skip
    for w in db.scalars(select(WalletEntry).where(WalletEntry.progress_id == src)):
        if (w.reason, w.ref) in mine:
            db.delete(w)
    keys = select(PackOpening.idem_key).where(PackOpening.progress_id == dst)
    db.execute(delete(PackOpening).where(
        PackOpening.progress_id == src, PackOpening.idem_key.in_(keys)))  # fmt: skip
    db.flush()
    for table in (WalletEntry, PackOpening):
        db.execute(update(table).where(table.progress_id == src).values(progress_id=dst))
