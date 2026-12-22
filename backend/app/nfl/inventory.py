"""A player's card inventory (H5). Cards are only ever granted from the catalogue, by the server."""

import random
import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db.models import Card, CardInventory
from app.engine import tuning as t
from app.nfl import cards as earned


def grant(db: Session, pid: uuid.UUID, card_ids: list[str], source: str) -> None:
    """Add one copy of each card; a card already held gains a copy and keeps its first source."""
    for cid in card_ids:
        ins = insert(CardInventory).values(progress_id=pid, card_id=cid, source=source)
        db.execute(
            ins.on_conflict_do_update(
                index_elements=["progress_id", "card_id"],
                set_={"quantity": CardInventory.quantity + 1},
            )
        )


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
    """Phase 3 cards (a player named in a paid round) become catalogue cards the player owns."""
    players = earned.owned(db, pid)
    have = set(db.scalars(select(CardInventory.card_id).where(CardInventory.progress_id == pid)))
    new = [
        c
        for c in db.scalars(select(Card.card_id).where(Card.player_id.in_(players)))
        if c not in have
    ]
    grant(db, pid, new, "earned")


def open_book(db: Session, row: Any) -> list[dict[str, Any]]:
    """Grant the starter once, fold in earned cards, and list the inventory."""
    if not row.state.get("starter"):
        pool = list(db.scalars(select(Card)))
        if pool:  # an empty catalogue grants nothing and tries again later
            grant(db, row.id, starter_ids(pool, str(row.id)), "starter")
            row.state = row.state | {"starter": True}
    sync_earned(db, row.id)
    rows = db.execute(
        select(CardInventory, Card)
        .join(Card, Card.card_id == CardInventory.card_id)
        .where(CardInventory.progress_id == row.id)
        .order_by(Card.overall_rating.desc(), Card.card_id)
    )
    return [
        {
            "card_id": c.card_id, "player_id": c.player_id, "display_name": c.display_name,
            "position": c.position, "team": c.team_at_edition, "series": c.card_series,
            "season_year": c.season_year, "rating": c.overall_rating, "rarity": c.rarity,
            "quantity": i.quantity, "level": i.level, "source": i.source,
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
            acquired_at=i.acquired_at,
        )  # fmt: skip
        db.execute(
            ins.on_conflict_do_update(
                index_elements=["progress_id", "card_id"],
                set_={"quantity": CardInventory.quantity + i.quantity},
            )
        )
        db.delete(i)
