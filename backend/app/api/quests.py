"""The trophy case. Quests travel with the progress snapshot."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, select, text

from app.api.deps import Db, User, require
from app.api.progress import Anon
from app.config import settings
from app.db.models import PlayerProgress
from app.engine import quests
from app.engine import tuning as t

router = APIRouter(
    prefix="/quests", dependencies=[Depends(require("arcade")), Depends(require("quests"))]
)


class Trophy(BaseModel):
    group: str
    title: str
    text: str
    earned: str | None  # the date
    rarity: int | None  # percent of players who have it


def _rarity(db: Db) -> dict[str, int]:
    """Real shares only, once enough people have played."""
    players = db.scalar(select(func.count()).where(PlayerProgress.state["rounds"].as_integer() > 0))
    if not players or players < t.RARITY_PLAYERS:
        return {}
    rows = db.execute(
        text(
            "SELECT k, COUNT(*) FROM player_progress, "
            "jsonb_object_keys(state->'achievements') AS k GROUP BY k"
        )
    )
    return {k: round(100 * n / players) for k, n in rows}


@router.get("/trophies", response_model=list[Trophy])
def trophies(db: Db, user: User, x_player: Anon = None) -> list[Trophy]:
    where = (
        PlayerProgress.account_id == user.id
        if user
        else (PlayerProgress.id == x_player) & PlayerProgress.account_id.is_(None)
    )
    row = db.scalars(select(PlayerProgress).where(where)).first() if user or x_player else None
    have = row.state.get("achievements", {}) if row else {}
    rarity = _rarity(db)
    out = []
    for group, items in quests.ACHIEVEMENTS.items():
        if group == "season" and not (settings.enabled("season") or settings.enabled("battles")):
            continue
        for name, title, what, _, _ in items:
            secret = group == quests.HIDDEN and name not in have
            out.append(
                Trophy(
                    group=group,
                    title="Hidden" if secret else title,
                    text="" if secret else what,
                    earned=have.get(name),
                    rarity=None if secret else rarity.get(name),
                )
            )
    return out
