"""Fame tiers as a player pool (H3). The server picks the pool; clients only name a level."""

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.db.models import PlayerFame
from app.engine import tuning as t

log = logging.getLogger(__name__)


def pool(db: Session, difficulty: str) -> list[str] | None:
    """Player IDs a round of this difficulty may show or pick, or None for no limit.

    None also when the feature is off or `player_fame` is empty (ingest has not loaded it yet),
    so an unmigrated site plays exactly as before.
    """
    tiers = t.POOL_TIERS.get(difficulty)
    if tiers is None or not settings.enabled("difficulty"):
        return None
    ids = list(db.scalars(select(PlayerFame.player_id).where(PlayerFame.tier.in_(tiers))))
    if not ids:
        log.warning("player_fame has no %s rows; difficulty %s is unrestricted", tiers, difficulty)
        return None
    return ids


def chain(difficulty: str) -> list[str]:
    """Difficulties to try in order: a thin easy pool may widen to medium, never to hard."""
    return ["easy", "medium"] if difficulty == "easy" else [difficulty]
