import random
from typing import Annotated, Any

from fastapi import APIRouter, HTTPException, Path, Query
from sqlalchemy import select

from app.api import schemas as s
from app.api.deps import Db
from app.api.schemas import Clean
from app.config import FEATURES, settings
from app.db.models import Player, Team
from app.nfl import players
from app.nfl.categories import CATEGORIES, DIFFICULTIES, POSITION_GROUPS
from app.nfl.data import info

router = APIRouter()


@router.get("/players/random", response_model=s.PlayerDetail)
def random_player(
    db: Db,
    position: Annotated[Clean, Query(max_length=10)] | None = None,
    status: s.Status = "any",
) -> dict[str, Any]:
    p = players.random_player(db, position, status)
    if p is None:
        raise HTTPException(404, "no player matches")
    return players.detail(db, p, info(db).cutoff)


@router.get("/players/search", response_model=list[s.PlayerHit])
def search(db: Db, q: Annotated[Clean, Query(min_length=2)]) -> list[dict[str, Any]]:
    return [
        {
            "player_id": p.player_id, "name": p.display_name, "position": p.position_group,
            "first_season": p.first_season, "last_season": p.last_season,
        }
        for p in players.search(db, q)
    ]  # fmt: skip


@router.get("/players/{player_id}", response_model=s.PlayerDetail)
def player(player_id: Annotated[Clean, Path(max_length=40)], db: Db) -> dict[str, Any]:
    p = db.get(Player, player_id)
    if p is None:
        raise HTTPException(404, "unknown player")
    return players.detail(db, p, info(db).cutoff)


@router.get("/teams", response_model=list[s.TeamOut])
def teams(db: Db) -> list[Team]:
    return list(db.scalars(select(Team).order_by(Team.team_id)))


@router.get("/teams/random", response_model=s.TeamOut)
def random_team(db: Db) -> Team:
    all_teams = list(db.scalars(select(Team)))
    if not all_teams:
        raise HTTPException(404, "no teams")
    return random.choice(all_teams)


@router.get("/stats/categories", response_model=list[s.CategoryOut])
def categories() -> list[dict[str, Any]]:
    return [
        {"key": c.key, "label": c.label, "unit": c.unit, "position_groups": list(c.positions)}
        for c in CATEGORIES.values()
    ]


@router.get("/meta", response_model=s.MetaOut)
def meta(db: Db) -> dict[str, Any]:
    i = info(db)
    return {
        "seasons": i.seasons, "default_cutoff": i.cutoff, "data_release": i.release,
        "imported_at": i.imported_at, "position_groups": POSITION_GROUPS,
        "difficulties": [*DIFFICULTIES, "random"],
        "features": [f for f in FEATURES if settings.enabled(f)],
    }  # fmt: skip
