"""The player's mascot. Stored with their progress; the server decides what is unlocked."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, BeforeValidator, Field
from sqlalchemy import select

from app.accounts import service as accounts
from app.api.deps import Db, User, require
from app.api.progress import Anon, _row
from app.db.models import PlayerProgress, Team
from app.engine import avatar, progress

router = APIRouter(
    prefix="/avatar", dependencies=[Depends(require("arcade")), Depends(require("avatar"))]
)


class LookIn(BaseModel):
    shape: Annotated[int, Field(ge=0, lt=avatar.PARTS["shape"])]
    helmet: Annotated[int, Field(ge=0, lt=avatar.PARTS["helmet"])]
    mask: Annotated[int, Field(ge=0, lt=avatar.PARTS["mask"])]
    jersey: Annotated[int, Field(ge=-1, lt=avatar.PARTS["jersey"])]
    eyeblack: Annotated[int, Field(ge=0, lt=avatar.PARTS["eyeblack"])]
    accessory: Annotated[int, Field(ge=0, lt=avatar.PARTS["accessory"])]
    number: Annotated[str, BeforeValidator(str), Field(pattern=r"^(00|[1-9]?[0-9])$")]
    nickname: Annotated[str, Field(max_length=20)]
    team: Annotated[str, Field(max_length=4)] = ""  # team ID


class AvatarOut(BaseModel):
    avatar: dict[str, int | str]
    level: int
    locks: dict[str, list[int | None]]
    favorite_team: str | None = None


def _out(db: Db, row: PlayerProgress | None) -> AvatarOut:
    state = row.state if row else progress.new_state()
    look = avatar.DEFAULT | state.get("avatar", {})
    look["number"] = str(look["number"])  # saved as a number before v1.3.0
    return AvatarOut(
        avatar=look,
        level=progress.level(state["xp"])[0],
        locks=avatar.locks_for(set(state.get("achievements", {}))),
        favorite_team=str(look.get("team_name", "")) or None,
    )


@router.get("", response_model=AvatarOut)
def read(db: Db, user: User, x_player: Anon = None) -> AvatarOut:
    """Reading creates nothing."""
    where = (
        PlayerProgress.account_id == user.id
        if user
        else (PlayerProgress.id == x_player) & PlayerProgress.account_id.is_(None)
    )
    row = db.scalars(select(PlayerProgress).where(where)).first() if user or x_player else None
    return _out(db, row)


@router.post("", response_model=AvatarOut)
def save(body: LookIn, db: Db, user: User, x_player: Anon = None) -> AvatarOut:
    look = body.model_dump()
    if look["nickname"] and (why := accounts.refused(look["nickname"])):
        raise HTTPException(422, why.replace("username", "nickname"))
    row = _row(db, user, x_player)
    level, earned = progress.level(row.state["xp"])[0], set(row.state.get("achievements", {}))
    if part := avatar.locked(look, level, earned):
        raise HTTPException(422, f"that {part} is still locked")
    if look["team"]:
        # name and colour come from our table, never from the client; boards and HUD draw them
        if not (team := db.get(Team, look["team"])):
            raise HTTPException(422, "that team does not exist")
        look |= {"team_name": team.name, "team_color": team.color or ""}
    row.state = row.state | {"avatar": look}
    out = _out(db, row)
    db.commit()
    return out
