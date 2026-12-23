"""Season and battle rewards: coins, XP, training points and unopened packs.
XP, training points and packs have daily caps; coins do not.

The caller holds the player's row lock and pays each thing once (the stored result says so); the
wallet's unique (reason, ref) backs that up for coins.
"""

import uuid
from datetime import date
from typing import Any

from sqlalchemy.orm import Session

from app.db.models import PlayerProgress, WalletEntry
from app.engine import progress
from app.engine import tuning as t
from app.nfl import gifts

KINDS = ("xp", "training", "packs")


def _used(row: PlayerProgress, reason: str, day: date) -> dict[str, int]:
    paid = row.state.get("paid", {})
    today = paid.get(reason, {}) if paid.get("day") == day.isoformat() else {}
    return {"xp": 0, "training": 0, "packs": 0} | today


def caps(row: PlayerProgress, reason: str, day: date) -> dict[str, dict[str, int]]:
    """What each daily cap is and how much of it is left, for the screen."""
    used = _used(row, reason, day)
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
    """Pay what the day's caps still allow and say what was paid, and whether any was lost."""
    left = {k: v["left"] for k, v in caps(row, reason, day).items()}
    coins = amounts[0]
    xp, training = min(amounts[1], left["xp"]), min(amounts[2], left["training"])
    packs = [pack] if pack and left["packs"] else []
    capped = (xp, training) != amounts[1:] or bool(pack and not packs)
    used = _used(row, reason, day)
    before = progress.level(row.state["xp"])[0]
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
    got = gifts.settle(db, row, before, day)
    return {"coins": coins, "xp": xp, "training": training, "packs": packs, "capped": capped,
            "gifts": got}  # fmt: skip
