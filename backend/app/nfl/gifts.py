"""Level-up gifts (R602) and the streak surprise (R603). The caller holds the player's row lock."""

import random
from datetime import date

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


def settle(db: Session, row: PlayerProgress, before: int, day: date) -> list[Gift]:
    """Pay every level reached and not yet paid; `before` is the level held before this XP."""
    paid = int(row.state.get("gifted", before))
    now = progress.level(row.state["xp"])[0]
    out = [gift(n) for n in range(paid + 1, now + 1)]
    waiting = list(row.state.get("waiting", []))
    for g in out:
        db.add(WalletEntry(progress_id=row.id, amount=g["coins"], reason="level",
                           ref=str(g["level"]), day=day))  # fmt: skip
        if g["pack"]:
            waiting.append(f"prize-{g['pack']}-level{g['level']}")
    row.state = row.state | {"gifted": max(paid, now), "waiting": waiting}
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
