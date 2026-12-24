import secrets
import uuid
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.accounts import boards
from app.accounts import service as accounts
from app.api import schemas as s
from app.api.deps import Db, User, require
from app.api.game import _challenge, _playable, _session, _stats
from app.db.models import GameSession, ShareLink, UserAnswer
from app.engine import clock, rounds
from app.engine import daily as calendar
from app.nfl import completion, daily, generation

router = APIRouter(prefix="/daily", dependencies=[Depends(require("daily"))])
share = APIRouter(prefix="/share", dependencies=[Depends(require("daily"))])

MODE = "daily"


class RoundState(BaseModel):
    done: bool
    solved: bool
    gave_up: bool = False  # a given-up day does not count toward a streak


class StateOut(BaseModel):
    date: date
    seconds_to_next: int
    rounds: list[RoundState]
    stats: s.StatsOut | None = None
    streak: int | None = None  # signed in only; anonymous streaks stay in the browser


class StateIn(BaseModel):
    session_id: uuid.UUID | None = None


class StartIn(StateIn):
    index: Annotated[int, Field(ge=0, lt=daily.ROUNDS)]


class ShareIn(BaseModel):
    session_id: uuid.UUID
    kind: Annotated[str, Field(pattern="^(daily|grid)$")] = "daily"


class ShareOut(BaseModel):
    id: str
    mode: str
    day: date
    score: int
    total: int


def _daily_session(db: Session, session_id: uuid.UUID) -> GameSession:
    sess = _session(db, session_id)
    if sess.mode not in (MODE, "grid"):
        raise HTTPException(422, "not a daily session")
    return sess


def _solved(db: Session, question_id: uuid.UUID) -> int:
    q = select(func.count()).where(
        UserAnswer.question_id == question_id, UserAnswer.result == "correct"
    )
    return db.scalar(q) or 0


@router.post("/state", response_model=StateOut)
def state(body: StateIn, db: Db, user: User) -> StateOut:
    if user:  # the account's own rounds, whatever this browser remembers
        own = boards.daily_session(db, user.id, MODE)
        body.session_id = own.id if own else None
    day = daily.today()
    mine, stats = {}, None
    # another player's session reads as no session at all
    if body.session_id and (user or accounts.may_play(db, body.session_id, user)):
        sess = _daily_session(db, body.session_id)
        mine, stats = daily.played(db, sess, day), _stats(db, sess.id)
    out = []
    for i in range(daily.ROUNDS):
        q = mine.get(str(i))
        done = q is not None and rounds.is_over(q)
        solved = done and q is not None and _solved(db, q.id) > 0
        gave_up = done and q is not None and not completion.completed(db, q)
        out.append(RoundState(done=done, solved=solved, gave_up=gave_up))
    return StateOut(
        date=day,
        seconds_to_next=calendar.seconds_to_next(clock.now()),
        rounds=out,
        stats=stats,
        streak=boards.streak(db, user.id) if user else None,
    )


@router.post(
    "/start",
    response_model=s.Challenge,
    status_code=201,
    dependencies=[Depends(require("detective"))],  # round 3 is a Career Detective round
)
def start(body: StartIn, db: Db, user: User) -> s.Challenge:
    if user:  # one daily session per account, so each round is played once
        boards.lock(db, user.id)
        own = boards.daily_session(db, user.id, MODE)
        body.session_id = own.id if own else None
    if body.session_id:
        sess = _daily_session(db, _playable(db, body.session_id, user).id)
    else:
        sess = rounds.create_session(db, MODE, daily.settings_for(1999, MODE))
        accounts.own(db, sess.id, user)
    day = daily.today()
    # one at a time per session, so a double click cannot make two copies
    db.execute(select(GameSession.id).where(GameSession.id == sess.id).with_for_update())
    try:
        q = daily.open_round(db, sess, day, body.index)
    except generation.NoValidCombination:
        db.rollback()
        raise HTTPException(409, "no_valid_combination") from None
    if rounds.is_over(q):
        db.rollback()
        raise HTTPException(409, "round already over")
    db.commit()
    return _challenge(db, q)


@router.post("/share", response_model=ShareOut, status_code=201)
def create_share(body: ShareIn, db: Db, user: User) -> ShareLink:
    """A link to a finished result. The numbers come from the stored rounds, never the client."""
    mode = MODE if body.kind == "daily" else "grid"
    if user and (own := boards.daily_session(db, user.id, mode)):
        body.session_id = own.id
    sess = _daily_session(db, _playable(db, body.session_id, user).id)
    # the newest day this session played: a result finished before midnight can still be copied
    day = daily.last_day(db, sess)
    if day is None:
        raise HTTPException(409, "finish today's puzzle first")
    mine = daily.played(db, sess, day)
    slots = ["grid"] if body.kind == "grid" else [str(i) for i in range(daily.ROUNDS)]
    if not all(k in mine and rounds.is_over(mine[k]) for k in slots):
        raise HTTPException(409, "finish today's puzzle first")
    link = ShareLink(
        id=secrets.token_urlsafe(9),
        mode=body.kind,
        day=day,
        score=sum(_solved(db, mine[k].id) for k in slots),
        total=9 if body.kind == "grid" else daily.ROUNDS,
    )
    db.add(link)
    db.commit()
    return link


@share.get("/{share_id}", response_model=ShareOut)
def read_share(
    share_id: Annotated[str, Path(pattern="^[A-Za-z0-9_-]{1,16}$")], db: Db
) -> ShareLink:
    link = db.get(ShareLink, share_id)
    if link is None:
        raise HTTPException(404, "unknown link")
    return link
