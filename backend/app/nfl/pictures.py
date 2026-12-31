"""The picture shown for a player: the nflverse headshot, else nothing (the browser draws a
silhouette). There is no other source. Only for players already revealed."""

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Card, Player


def pictures(db: Session, ids: list[str]) -> dict[str, dict[str, Any]]:
    """player_id -> picture and the player's best card, if any."""
    heads = {
        r.player_id: r.headshot_url
        for r in db.execute(
            select(Player.player_id, Player.headshot_url).where(Player.player_id.in_(ids))
        )
    }
    cards = {
        r.player_id: r.card_id
        for r in db.execute(
            select(Card.player_id, Card.card_id)
            .where(Card.player_id.in_(ids))
            .order_by(Card.overall_rating, Card.card_id)  # the best one is written last
        )
    }
    return {i: {"picture": heads.get(i), "card_id": cards.get(i)} for i in ids}
