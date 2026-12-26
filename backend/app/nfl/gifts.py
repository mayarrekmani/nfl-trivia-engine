"""Level-up gifts (R602, claimed once: R942) and the streak surprise (R603). Hold the row lock."""

import random
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import PlayerProgress, WalletEntry
from app.engine import progress
from app.engine import tuning as t

Gift = dict[str, int | str | None]


def gift(level: int) -> Gift:
    base, per = t.GIFT_COINS
    return {"level": level, "coins": base + per * level, "pack": t.GIFT_PACKS.get(level)}


def next_gift(level: int) -> Gift | None:
    return gift(level + 1) if level < t.MAX_LEVEL else None


def gifted(state: progress.State) -> int:
    """The highest level already paid. Levels held before gifts existed count as paid."""
    return int(state.get("gifted", progress.level(state["xp"])[0]))


def unclaimed(state: progress.State) -> list[Gift]:
    return [gift(n) for n in state.get("unclaimed", [])]


def settle(row: PlayerProgress, before: int) -> list[Gift]:
    """Note every level reached for the first time; `before` is the level held before this XP.
    The reward waits until the player claims it."""
    paid = int(row.state.get("gifted", before))
    now = progress.level(row.state["xp"])[0]
    new = list(range(paid + 1, now + 1))
    row.state = row.state | {
        "gifted": max(paid, now),
        "unclaimed": [*row.state.get("unclaimed", []), *new],
    }
    return [gift(n) for n in new]


def claim(db: Session, row: PlayerProgress, day: date) -> list[Gift]:
    """Pay every waiting level once; the ledger's (reason, ref) refuses a second payment."""
    paid = set(
        db.scalars(
            select(WalletEntry.ref).where(
                WalletEntry.progress_id == row.id, WalletEntry.reason == "level"
            )
        )
    )
    out = [g for g in unclaimed(row.state) if str(g["level"]) not in paid]
    waiting = list(row.state.get("waiting", []))
    for g in out:
        db.add(WalletEntry(progress_id=row.id, amount=g["coins"], reason="level",
                           ref=str(g["level"]), day=day))  # fmt: skip
        if g["pack"]:
            waiting.append(f"prize-{g['pack']}-level{g['level']}")
    row.state = row.state | {"unclaimed": [], "waiting": waiting}
    db.flush()
    return out


def streak_pack(row: PlayerProgress, ref: str) -> str | None:
    """After a correct round: maybe a free pack. Returns its title."""
    streak = row.state["streak"]
    if not streak or streak % t.STREAK_PACK_EVERY or random.random() >= t.STREAK_PACK_CHANCE:
        return None
    key = f"prize-{t.STREAK_PACK}-streak{ref}"
    row.state = row.state | {"waiting": [*row.state.get("waiting", []), key]}
    return str(t.PACKS[t.STREAK_PACK]["title"])
