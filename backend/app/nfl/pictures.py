"""The picture shown for a player: the NFL headshot, else a freely licensed Commons portrait with
its credit, else nothing (the browser draws a silhouette). Only for players already revealed."""

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Card, CardPhoto, Player


def pictures(db: Session, ids: list[str]) -> dict[str, dict[str, Any]]:
    """player_id -> picture, credit, credit_url and the player's best card, if any."""
    heads = {
        r.player_id: r.headshot_url
        for r in db.execute(
            select(Player.player_id, Player.headshot_url).where(Player.player_id.in_(ids))
        )
    }
    photos = {
        p.player_id: p for p in db.scalars(select(CardPhoto).where(CardPhoto.player_id.in_(ids)))
    }
    cards = {
        r.player_id: r.card_id
        for r in db.execute(
            select(Card.player_id, Card.card_id)
            .where(Card.player_id.in_(ids))
            .order_by(Card.overall_rating, Card.card_id)  # the best one is written last
        )
    }
    out = {}
    for i in ids:
        head = heads.get(i)
        p = None if head else photos.get(i)
        out[i] = {
            "picture": head or (p.url if p else None),
            "credit": f"{p.author}, {p.license}" if p else None,
            "credit_url": p.page_url if p else None,
            "card_id": cards.get(i),
        }
    return out
