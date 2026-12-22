"""Duplicates, upgrades and goals (H7). Training points live in the player's progress state; coins
only ever move through the wallet ledger. An upgrade never touches the card's stored rating."""

from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Card, CardInventory, PackOpening, PlayerProgress, WalletEntry
from app.engine import tuning as t
from app.nfl import album, packs


def shown(rating: int, level: int) -> int:
    """What the card displays; the stored rating and its source stay as they were."""
    return min(t.MAX_RATING, rating + level)


def convert(db: Session, row: PlayerProgress, card_id: str) -> int:
    """Turn every copy beyond the first into training points. Returns the points gained."""
    inv = db.get(CardInventory, (row.id, card_id), with_for_update=True)
    card = db.get(Card, card_id)
    if inv is None or card is None:
        raise packs.PackError(404, "you do not own that card")
    extra = inv.quantity - 1
    gained = extra * t.TRAINING_POINTS[t.RARITIES.index(card.rarity)]
    if extra:
        inv.quantity = 1
        row.state = row.state | {"training": row.state.get("training", 0) + gained}
    return gained


def upgrade(db: Session, row: PlayerProgress, card_id: str, to_level: int, day: date) -> None:
    """Pay points and coins for the next level. `to_level` must be the current level plus one, so a
    repeated request is refused instead of charged twice."""
    inv = db.get(CardInventory, (row.id, card_id), with_for_update=True)
    if inv is None:
        raise packs.PackError(404, "you do not own that card")
    if inv.level >= len(t.UPGRADE_POINTS):
        raise packs.PackError(409, "this card is at its top level")
    if to_level != inv.level + 1:
        raise packs.PackError(409, "this card changed; reload and try again")
    points, coins = t.UPGRADE_POINTS[inv.level], t.UPGRADE_COINS[inv.level]
    have = row.state.get("training", 0)
    if have < points:
        raise packs.PackError(402, "not enough training points")
    if packs.balance(db, row.id) < coins:
        raise packs.PackError(402, "not enough coins")
    row.state = row.state | {"training": have - points}
    db.add(
        WalletEntry(
            progress_id=row.id,
            amount=-coins,
            reason="upgrade",
            ref=f"{card_id}:{to_level}",
            day=day,
        )  # fmt: skip
    )
    inv.level = to_level
    db.flush()


def settle(db: Session, row: PlayerProgress, day: date) -> dict[str, Any]:
    """Pay the goals reached and not yet paid: coins for levels and finished album pages, an
    unopened pack for different cards. No card is granted here (R323)."""
    pid = row.id
    out: dict[str, Any] = {"coins": 0, "packs": [], "pages": []}
    paid = set(db.scalars(select(WalletEntry.ref).where(
        WalletEntry.progress_id == pid, WalletEntry.reason == "goal")))  # fmt: skip
    levels = sum(db.scalars(select(CardInventory.level).where(CardInventory.progress_id == pid)))
    for k in range(1, levels // t.GOAL_LEVELS + 1):
        if f"levels-{k}" not in paid:
            db.add(WalletEntry(progress_id=pid, amount=t.GOAL_LEVEL_COINS, reason="goal",
                               ref=f"levels-{k}", day=day))  # fmt: skip
            out["coins"] += t.GOAL_LEVEL_COINS
    owned = set(db.scalars(select(CardInventory.card_id).where(CardInventory.progress_id == pid)))
    done = set(db.scalars(select(WalletEntry.ref).where(
        WalletEntry.progress_id == pid, WalletEntry.reason == "page")))  # fmt: skip
    for page in album.pages(db):
        if page["key"] not in done and all(s["card_id"] in owned for s in page["slots"]):
            coins = t.ALBUM_SLOT_COINS * len(page["slots"])
            db.add(WalletEntry(progress_id=pid, amount=coins, reason="page",
                               ref=page["key"], day=day))  # fmt: skip
            out["coins"] += coins
            out["pages"].append(page["title"])
    unique = len(owned)
    have = row.state.get("waiting", [])
    for k in range(1, unique // t.GOAL_UNIQUE + 1):
        key = f"goal-unique-{k}"
        if key not in have and db.get(PackOpening, (pid, key)) is None:
            out["packs"].append(key)
    if out["packs"]:
        row.state = row.state | {"waiting": [*have, *out["packs"]]}
    db.flush()
    return out
