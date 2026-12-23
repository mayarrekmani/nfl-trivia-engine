"""Card battles (flag `battles`). The client names a stage, a matchup and whether to boost."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api import schemas as s
from app.api import trivia
from app.api.deps import Db, User, require
from app.api.progress import Anon, _row
from app.db.models import BattleProgress, PlayerProgress
from app.engine import clock, progress
from app.engine import daily as calendar
from app.engine import tuning as t
from app.nfl import battles, matchup, rewards
from app.nfl.packs import PackError

router = APIRouter(
    prefix="/battles",
    dependencies=[Depends(require(f)) for f in ("battles", "ultimate", "packs", "squad")],
)


def _day() -> Any:
    return calendar.puzzle_date(clock.now())


def _battle(db: Session, now: dict[str, Any]) -> dict[str, Any]:
    """What the browser may see of a battle: never the seed, never an unrevealed matchup."""
    spent = sum(m["boosted"] for m in now["matchups"])
    shown = ("id", "stage", "difficulty", "lineup", "opponent", "matchups", "done")
    result = ("won", "stars", "score", "first", "rewards")
    return {k: now[k] for k in shown} | {k: now.get(k) for k in result} | {
        "boss": now["stage"] in t.BOSS_NAMES,
        "power": matchup.power(now["lineup"]),
        "slots": matchup.ORDER,
        "spent": spent,
        "trivia": trivia.status(db, now["trivia"]),
    }  # fmt: skip


def _overview(db: Session, row: PlayerProgress) -> dict[str, Any]:
    mine = battles.ladder(db, row.id)
    squad = matchup.lineup(db, row)
    return {
        "stages": t.LADDER_STAGES,
        "cleared": mine.stars,
        "next": battles.next_stage(mine.stars),
        "bosses": {str(k): v for k, v in t.BOSS_NAMES.items()},
        "battle": _battle(db, mine.current) if mine.current else None,
        "caps": rewards.caps(db, row, "battle", _day()),
        "squad": {"power": matchup.power(squad), "empty": len(t.SQUAD_WEIGHTS) - len(squad)},
    }


@router.get("")
def read(db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    """Reading creates nothing."""
    where = (
        PlayerProgress.account_id == user.id
        if user
        else (PlayerProgress.id == x_player) & PlayerProgress.account_id.is_(None)
    )
    row = db.scalars(select(PlayerProgress).where(where)).first() if user or x_player else None
    return _overview(db, row or PlayerProgress(state=progress.new_state()))


class StartIn(BaseModel):
    stage: Annotated[int, Field(ge=1, le=t.LADDER_STAGES)]


@router.post("/start")
def start(body: StartIn, db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    row = _row(db, user, x_player)
    try:
        battles.start(db, row, body.stage)
    except PackError as e:
        db.rollback()
        raise HTTPException(e.status, e.message) from None
    out = _overview(db, row)
    db.commit()
    return out


def _current(db: Session, row: PlayerProgress) -> BattleProgress:
    mine = battles.ladder(db, row.id)
    if mine.current is None:
        raise HTTPException(409, "start a battle first")
    return mine


@router.post("/question", response_model=s.Challenge)
def question(db: Db, user: User, x_player: Anon = None) -> s.Challenge:
    row = _row(db, user, x_player)
    mine = _current(db, row)
    now = mine.current or {}
    if now["done"]:
        raise HTTPException(409, "this battle is over")
    held, challenge = trivia.ask(db, user, now["trivia"], now["difficulty"])
    mine.current = now | {"trivia": held}
    db.commit()
    return challenge


class RevealIn(BaseModel):
    battle: Annotated[str, Field(max_length=32)]
    matchup: Annotated[int, Field(ge=0, le=7)]
    boost: bool = False


@router.post("/reveal")
def reveal(body: RevealIn, db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    """Decide one matchup. Asking for one already decided returns it as it was."""
    row = _row(db, user, x_player)
    mine = _current(db, row)
    now = mine.current or {}
    if now["id"] != body.battle:
        raise HTTPException(409, "that battle is over")
    done = len(now["matchups"])
    if body.matchup > done:
        raise HTTPException(409, "matchups are revealed in order")
    if body.matchup == done:
        if body.boost and sum(m["boosted"] for m in now["matchups"]) >= trivia.correct(
            db, now["trivia"]
        ):
            raise HTTPException(422, "no boost to spend")
        try:
            battles.reveal(db, row, mine, body.boost, _day())
        except PackError as e:
            db.rollback()
            raise HTTPException(e.status, e.message) from None
    out = _overview(db, row)
    db.commit()
    return out
