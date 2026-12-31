"""Roll Call (flag `rollcall`). The client sends names; the server keeps the list and the clock."""

import uuid
from datetime import date
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import Db, User, require
from app.api.progress import Anon, _row
from app.api.schemas import Clean
from app.db.models import PlayerProgress, RollcallAttempt
from app.engine import clock
from app.engine import daily as calendar
from app.engine import tuning as t
from app.nfl import rollcall

router = APIRouter(prefix="/rollcall", dependencies=[Depends(require("rollcall"))])


class StartIn(BaseModel):
    day: date | None = None  # a past day is practice


class AttemptIn(BaseModel):
    attempt: uuid.UUID


class FinishIn(AttemptIn):
    expired: bool = False  # the screen's clock reached zero, as opposed to giving up


class GuessIn(AttemptIn):
    text: Annotated[Clean, Field(max_length=60)] | None = None
    player_id: Annotated[Clean, Field(max_length=40)] | None = None


def _find(db: Session, user: User, x_player: Anon) -> PlayerProgress | None:
    where = (
        PlayerProgress.account_id == user.id
        if user
        else (PlayerProgress.id == x_player) & PlayerProgress.account_id.is_(None)
    )
    return db.scalars(select(PlayerProgress).where(where)).first() if user or x_player else None


def _own(db: Session, row: PlayerProgress, attempt: uuid.UUID) -> RollcallAttempt:
    a = db.get(RollcallAttempt, attempt, populate_existing=True)
    if a is None or a.progress_id != row.id:
        raise HTTPException(404, "not your attempt")
    return a


@router.get("")
def overview(db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    """Today's card for the hub and the page. Reading creates nothing."""
    day = rollcall.today()
    puzzle = rollcall.scheduled(day, rollcall.puzzles())
    row = _find(db, user, x_player)
    live = None
    if row:
        row = _row(db, user, x_player)  # locked: closing an attempt pays
        live = rollcall.running(db, row)
        db.commit()
    a = live or (rollcall.mine(db, row.id, day) if row else None)
    if a and a.day != day:  # still on yesterday's clock
        puzzle, day = rollcall.by_id(a.puzzle_id) or puzzle, a.day
    status = "new" if a is None else "done" if a.finished_at else "running"
    return {
        "day": day, "title": puzzle["title"], "difficulty": puzzle["difficulty"],
        "total": len(puzzle["answers"]), "seconds": t.ROLLCALL_SECONDS,
        "seconds_to_next": calendar.seconds_to_next(clock.now()), "status": status,
        "found": a.correct if a else 0, "score": a.score if a else 0,
        "attempt": rollcall.view(db, a) if a else None,
        "archive": [
            date.fromordinal(day.toordinal() - k) for k in range(1, rollcall.ARCHIVE_DAYS + 1)
        ],
    }  # fmt: skip


@router.post("/start")
def start(body: StartIn, db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    row = _row(db, user, x_player)  # locked: a double click makes one attempt
    try:
        a = rollcall.start(db, row, body.day)
    except LookupError as e:
        db.rollback()
        raise HTTPException(409, str(e)) from None
    out = rollcall.view(db, a)
    db.commit()
    return out


@router.post("/guess")
def guess(body: GuessIn, db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    if not (body.text and body.text.strip()) and not body.player_id:
        raise HTTPException(422, "a name is required")
    row = _row(db, user, x_player)
    a = _own(db, row, body.attempt)
    rollcall.expire(db, row, a)
    if a.finished_at is not None:
        db.commit()  # the timeout stands even though the name is refused
        raise HTTPException(409, "time is up")
    out = rollcall.guess(db, row, a, body.text, body.player_id)
    out["attempt"] = rollcall.view(db, a)
    db.commit()
    return out


@router.post("/hint")
def hint(body: AttemptIn, db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    row = _row(db, user, x_player)  # locked: a double click buys one hint
    a = _own(db, row, body.attempt)
    rollcall.expire(db, row, a)
    if a.finished_at is not None:
        db.commit()
        raise HTTPException(409, "time is up")
    if rollcall.hinted(a):
        db.rollback()
        raise HTTPException(409, "you already used your hint")
    rollcall.hint(db, a)
    out = rollcall.view(db, a)
    db.commit()
    return out


@router.post("/finish")
def finish(body: FinishIn, db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    """Give up, or the clock ran out on the screen."""
    row = _row(db, user, x_player)
    a = _own(db, row, body.attempt)
    rollcall.expire(db, row, a)
    # a name still on its way may have added time: then the screen's clock was early
    if not (body.expired and clock.now() < a.ends_at):
        rollcall.finish(db, row, a, clock.now())
    out = rollcall.view(db, a)
    db.commit()
    return out


@router.get("/board")
def board(db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    row = _find(db, user, x_player)
    return rollcall.board(db, row.id if row else None) | {"signed_in": user is not None}
