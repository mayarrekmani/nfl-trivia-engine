"""A player's card inventory (H5).

`grant` is the only code that writes card ownership (R323). Its callers are pack opening (packs.py)
and `sync_earned`, which moves cards earned before packs were the only way (R324).
"""

import logging
import random
import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db.models import Card, CardInventory, Team
from app.engine import tuning as t
from app.nfl import cards as earned
from app.nfl import cardview

log = logging.getLogger(__name__)


def grant(db: Session, pid: uuid.UUID, card_ids: list[str], source: str) -> list[bool]:
    """Add one copy of each card; a card already held gains a copy and keeps its first source.
    Returns, per card, whether it was the player's first copy."""
    new = []
    for cid in card_ids:
        ins = insert(CardInventory).values(progress_id=pid, card_id=cid, source=source)
        held = db.scalar(
            ins.on_conflict_do_update(
                index_elements=["progress_id", "card_id"],
                set_={"quantity": CardInventory.quantity + 1},
            ).returning(CardInventory.quantity)
        )
        new.append(held == 1)
    return new


def starter_ids(pool: list[Card], seed: str) -> list[str]:
    """A guaranteed mix: the rarities in t.STARTER, different positions where the pool allows."""
    rng = random.Random(seed)
    order = [r for r in t.RARITIES]
    picked: list[Card] = []
    for rarity, n in t.STARTER:
        for _ in range(n):
            # the wanted rarity, else the next one down, then anything left
            want = [c for r in order[order.index(rarity) :: -1] for c in pool if c.rarity == r]
            left = [c for c in want if c not in picked] or [c for c in pool if c not in picked]
            fresh = [c for c in left if c.position not in {p.position for p in picked}]
            picked.append(rng.choice(sorted(fresh or left, key=lambda c: c.card_id)))
    return [c.card_id for c in picked]


def sync_earned(db: Session, pid: uuid.UUID) -> None:
    """Grandfathering: players named before cards came only from packs keep their catalogue card."""
    players = earned.owned(db, pid)
    have = set(db.scalars(select(CardInventory.card_id).where(CardInventory.progress_id == pid)))
    new = [
        c
        for c in db.scalars(select(Card.card_id).where(Card.player_id.in_(players)))
        if c not in have
    ]
    if new:
        log.info("grandfathered %d cards earned the old way", len(new))
        grant(db, pid, new, "earned")


def open_book(db: Session, row: Any) -> list[dict[str, Any]]:
    """Fold in grandfathered cards and list the inventory."""
    sync_earned(db, row.id)
    used = row.state.get("used", {})
    colors = {x.team_id: (x.color, x.color2) for x in db.scalars(select(Team))}
    rows = db.execute(
        select(CardInventory, Card)
        .join(Card, Card.card_id == CardInventory.card_id)
        .where(CardInventory.progress_id == row.id)
        .order_by(Card.overall_rating.desc(), Card.card_id)
    )
    return [
        {
            **cardview.summary(c),
            "colors": colors.get(c.team_at_edition or ""),
            "quantity": i.quantity, "level": i.level, "source": i.source,
            "used": used.get(c.card_id, 0),
            "shown": min(t.MAX_RATING, c.overall_rating + i.level),
            "acquired_at": i.acquired_at.isoformat(),
        }
        for i, c in rows
    ]  # fmt: skip


def move(db: Session, src: uuid.UUID, dst: uuid.UUID) -> None:
    """Sign-up import: the browser's cards join the account's; copies add up."""
    for i in db.scalars(select(CardInventory).where(CardInventory.progress_id == src)):
        ins = insert(CardInventory).values(
            progress_id=dst, card_id=i.card_id, quantity=i.quantity, source=i.source,
            acquired_at=i.acquired_at, level=i.level,
        )  # fmt: skip
        db.execute(
            ins.on_conflict_do_update(
                index_elements=["progress_id", "card_id"],
                set_={
                    "quantity": CardInventory.quantity + i.quantity,
                    "level": func.greatest(CardInventory.level, i.level),  # upgrades were paid
                },
            )
        )
        db.delete(i)
