"""Card battles (flag `battles`; other accounts need `pvp`). The client names cards, no more."""

from datetime import datetime, time, timedelta
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import Db, User, require
from app.api.progress import Anon, _row
from app.config import settings
from app.db.models import BattleProgress, PlayerProgress
from app.engine import clock, progress
from app.engine import daily as calendar
from app.engine import tuning as t
from app.nfl import battles, rewards
from app.nfl.packs import PackError
from app.nfl.pictures import pictures

router = APIRouter(
    prefix="/battles",
    dependencies=[Depends(require(f)) for f in ("battles", "ultimate", "packs", "squad")],
)


def _day() -> Any:
    return calendar.puzzle_date(clock.now())


def _week() -> datetime:
    """Monday 00:00 of the game's day."""
    day = _day()
    start = day - timedelta(days=day.weekday())
    return datetime.combine(start, time(), tzinfo=calendar.ZONE)


def _cards(db: Session, cards: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Cards as the screen shows them: the picture, and each stat's number with its bonus."""
    faces = pictures(db, [c["player_id"] for c in cards])
    return [
        c | {k: faces[c["player_id"]][k] for k in ("picture", "credit", "credit_url")}
        | {"values": {s: battles.value(c, s) for s in t.BATTLE_STATS}}
        for c in cards
    ]  # fmt: skip


def _battle(db: Session, now: dict[str, Any]) -> dict[str, Any]:
    """What the browser may see: never the seed, never an opponent card before its round."""
    up, down = battles.score(now)
    stats = [] if now["done"] else battles.offered(now["seed"], now["rounds"])
    seen = _cards(db, [r["theirs"] for r in now["rounds"]])
    keys = ("id", "kind", "stage", "name", "done", "result", "stars", "first", "rewards",
            "trophies", "forfeit")  # fmt: skip
    return {k: now.get(k) for k in keys} | {
        "boss": now.get("stage") in t.BOSS_NAMES,
        "hand": _cards(db, now["hand"]),
        "rounds": [r | {"theirs": c} for r, c in zip(now["rounds"], seen, strict=True)],
        "stat": stats[0] if stats else None,
        "stats": stats,
        "score": [up, down],
        "of": t.HAND,
    }


def _overview(db: Session, row: PlayerProgress) -> dict[str, Any]:
    mine = battles.ladder(db, row.id)
    now = battles.current(mine)
    pvp = settings.enabled("pvp")
    return {
        "stages": t.LADDER_STAGES,
        "cleared": mine.stars,
        "next": battles.next_stage(mine.stars),
        "bosses": {str(k): v for k, v in t.BOSS_NAMES.items()},
        "battle": _battle(db, now) if now else None,
        "caps": rewards.caps(row, "battle", _day()),
        "hand": _cards(db, battles.hand(db, row)) if row.id else [],
        "history": battles.history(db, row),
        "size": t.HAND,
        "online": {"signed_in": row.account_id is not None}
        | battles.boards(db, row.id, _week())
        | {"recent": battles.recent(db, row.id) if row.id else []}
        if pvp
        else None,
    }


def _find(db: Session, user: User, x_player: Anon) -> PlayerProgress | None:
    where = (
        PlayerProgress.account_id == user.id
        if user
        else (PlayerProgress.id == x_player) & PlayerProgress.account_id.is_(None)
    )
    return db.scalars(select(PlayerProgress).where(where)).first() if user or x_player else None


@router.get("")
def read(db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    """Reading creates nothing; it only closes a battle left past its time."""
    row = _find(db, user, x_player)
    if row is None:
        return _overview(db, PlayerProgress(state=progress.new_state()))
    mine = battles.ladder(db, row.id)
    now = battles.current(mine)
    if now and not now["done"]:
        row = _row(db, user, x_player)  # locked, then looked at again
        mine = db.get_one(BattleProgress, row.id, populate_existing=True)
        battles.expire(db, row, mine, _day())
    out = _overview(db, row)
    db.commit()
    return out


def _act(db: Db, user: User, x_player: Anon, do: Any) -> dict[str, Any]:
    row = _row(db, user, x_player)
    try:
        if battles.expire(db, row, battles.ladder(db, row.id), _day()):
            db.commit()  # the timeout stands even if the request is then refused
            row = _row(db, user, x_player)
        do(row)
    except PackError as e:
        db.rollback()
        raise HTTPException(e.status, e.message) from None
    out = _overview(db, row)
    db.commit()
    return out


class HandIn(BaseModel):
    cards: Annotated[list[Annotated[str, Field(max_length=64)]], Field(max_length=t.HAND)]


@router.post("/hand")
def save_hand(body: HandIn, db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    return _act(db, user, x_player, lambda row: battles.save_hand(db, row, body.cards))


class StartIn(BaseModel):
    stage: Annotated[int, Field(ge=1, le=t.LADDER_STAGES)]


@router.post("/start")
def start(body: StartIn, db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    return _act(db, user, x_player, lambda row: battles.start(db, row, body.stage))


@router.post("/match")
def match(db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    pvp = settings.enabled("pvp")
    return _act(db, user, x_player, lambda row: battles.match(db, row, pvp))


def _current(db: Session, row: PlayerProgress, battle: str) -> BattleProgress:
    mine = battles.ladder(db, row.id)
    now = battles.current(mine)
    if now is None or now["id"] != battle:
        raise PackError(409, "that battle is over")
    return mine


class LockIn(BaseModel):
    battle: Annotated[str, Field(max_length=32)]
    round: Annotated[int, Field(ge=0, lt=t.HAND)]
    card: Annotated[str, Field(max_length=64)]
    stat: Annotated[str, Field(max_length=8)] | None = None


@router.post("/lock")
def lock(body: LockIn, db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    """Lock a card for one round. Asking again for a round already played changes nothing."""

    def do(row: PlayerProgress) -> None:
        mine = _current(db, row, body.battle)
        now = mine.current or {}
        done = len(now["rounds"])
        if body.round > done:
            raise PackError(409, "rounds are played in order")
        if body.round == done:
            if now["done"]:
                raise PackError(409, "that battle is over")
            battles.lock(db, row, mine, body.card, _day(), body.stat)

    return _act(db, user, x_player, do)


class ForfeitIn(BaseModel):
    battle: Annotated[str, Field(max_length=32)]


@router.post("/forfeit")
def forfeit(body: ForfeitIn, db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    def do(row: PlayerProgress) -> None:
        mine = _current(db, row, body.battle)
        if not (mine.current or {})["done"]:
            battles.give_up(db, row, mine, _day())

    return _act(db, user, x_player, do)
