"""The card-use bonus (R325), read from the stored inventory. The client says nothing of cards."""

from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Card, CardInventory, PlayerProgress, Question, UserAnswer
from app.engine import tuning as t


def award(db: Session, row: PlayerProgress, q: Question, day: date) -> list[dict[str, Any]]:
    """For a completed round: one bonus per owned player named correctly, within both caps.
    Adds the XP and the card's times-used to the player's state. Coins and scores are untouched."""
    named = select(UserAnswer.player_id).where(
        UserAnswer.question_id == q.id, UserAnswer.result == "correct"
    )
    owned = db.scalars(
        select(Card)
        .join(CardInventory, CardInventory.card_id == Card.card_id)
        .where(CardInventory.progress_id == row.id, Card.player_id.in_(named))
    )
    best: dict[str, Card] = {}
    for c in sorted(owned, key=lambda c: (t.RARITIES.index(c.rarity), c.overall_rating, c.card_id)):
        best[c.player_id] = c
    if not best:
        return []
    today = row.state.get("card_bonus", {})
    spent = today.get("xp", 0) if today.get("day") == day.isoformat() else 0
    left = min(t.CARD_BONUS_ROUND_CAP, max(0, t.CARD_BONUS_DAILY_CAP - spent))
    used = dict(row.state.get("used", {}))
    out, total = [], 0
    for c in sorted(best.values(), key=lambda c: -t.CARD_BONUS[c.rarity]):
        used[c.card_id] = used.get(c.card_id, 0) + 1
        if xp := min(t.CARD_BONUS[c.rarity], left - total):
            total += xp
            out.append({"player": c.display_name, "rarity": c.rarity, "xp": xp})
    row.state = row.state | {
        "xp": row.state["xp"] + total,
        "used": used,
        "card_bonus": {"day": day.isoformat(), "xp": spent + total},
    }
    return out
