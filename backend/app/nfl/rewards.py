"""Season and battle rewards: coins, XP, training points and unopened packs, within daily caps.

The caller holds the player's row lock and pays each thing once (the stored result says so); the
wallet's unique (reason, ref) backs that up for coins.
"""

import uuid
from datetime import date
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import PlayerProgress, WalletEntry
from app.engine import tuning as t

KINDS = ("coins", "xp", "training", "packs")


def _used(db: Session, row: PlayerProgress, reason: str, day: date) -> dict[str, int]:
    coins = db.scalar(select(func.coalesce(func.sum(WalletEntry.amount), 0)).where(
        WalletEntry.progress_id == row.id, WalletEntry.day == day,
        WalletEntry.reason == reason)) or 0  # fmt: skip
    paid = row.state.get("paid", {})
    today = paid.get(reason, {}) if paid.get("day") == day.isoformat() else {}
    return {"xp": 0, "training": 0, "packs": 0} | today | {"coins": coins}


def caps(db: Session, row: PlayerProgress, reason: str, day: date) -> dict[str, dict[str, int]]:
    """What each daily cap is and how much of it is left, for the screen."""
    used = _used(db, row, reason, day)
    return {
        k: {"cap": cap, "left": max(0, cap - used[k])}
        for k, cap in zip(KINDS, t.REWARD_CAPS[reason], strict=True)
    }


def merge_paid(mine: dict[str, Any], other: dict[str, Any]) -> dict[str, Any]:
    """Sign-up import: today's caps stay used up by what both records were paid."""
    if mine.get("day") != other.get("day"):
        return max(mine, other, key=lambda p: p.get("day", ""))
    out = dict(mine)
    for reason, got in other.items():
        if reason != "day":
            have = out.get(reason, {})
            out[reason] = {k: have.get(k, 0) + v for k, v in got.items()}
    return out


def pay(
    db: Session,
    row: PlayerProgress,
    reason: str,
    ref: str,
    day: date,
    amounts: tuple[int, int, int],
    pack: str | None = None,
) -> dict[str, Any]:
    """Pay what the day's caps still allow and say what was paid."""
    left = {k: v["left"] for k, v in caps(db, row, reason, day).items()}
    coins, xp, training = (min(a, left[k]) for a, k in zip(amounts, KINDS, strict=False))
    packs = [pack] if pack and left["packs"] else []
    used = _used(db, row, reason, day)
    if coins:
        db.add(WalletEntry(progress_id=row.id, amount=coins, reason=reason, ref=ref, day=day))
    paid = row.state.get("paid", {})
    if paid.get("day") != day.isoformat():
        paid = {"day": day.isoformat()}
    state = row.state | {
        "xp": row.state["xp"] + xp,
        "training": row.state.get("training", 0) + training,
        "paid": paid | {reason: {
            "xp": used["xp"] + xp,
            "training": used["training"] + training,
            "packs": used["packs"] + len(packs),
        }},
    }  # fmt: skip
    if packs:
        key = f"prize-{pack}-{uuid.uuid4().hex}"
        state["waiting"] = [*state.get("waiting", []), key]
    row.state = state
    db.flush()
    return {"coins": coins, "xp": xp, "training": training, "packs": packs}
