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
from app.config import settings
from app.db.models import GameSession, PlayerProgress, ShareLink, UserAnswer
from app.engine import clock, rounds
from app.engine import daily as calendar
from app.nfl import completion, daily, generation, prizes

router = APIRouter(prefix="/daily", dependencies=[Depends(require("daily"))])
share = APIRouter(prefix="/share", dependencies=[Depends(require("daily"))])

MODE = "daily"


class RunOut(BaseModel):
    """Today's run so far. Every number is read from the stored rounds."""

    session_id: uuid.UUID
    step: int  # steps dealt
    lives: int
    score: int
    correct: int
    marks: list[bool]  # finished steps, in order
    over: bool
    counts: bool  # one step was seen through, so the day counts toward a streak
    challenge: s.Challenge | None = None


class Prize(BaseModel):
    id: str
    day: date
    rank: int


class StateOut(BaseModel):
    date: date
    seconds_to_next: int
    # shortcut: one unplayed round, so a pre-v1.5.0 page loads without a streak day;
    # drop after the release
    rounds: list[dict[str, bool]] = [{"done": False, "solved": False, "gave_up": False}]
    run: RunOut | None = None
    stats: s.StatsOut | None = None
    streak: int | None = None  # signed in only; anonymous streaks stay in the browser
    prizes: list[Prize] = []


class StateIn(BaseModel):
    session_id: uuid.UUID | None = None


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


def _run(db: Session, sess: GameSession, day: date, challenge: s.Challenge | None = None) -> RunOut:
    steps = daily.run_steps(db, sess, day)
    won = daily.solved(db, steps)
    points = select(func.coalesce(func.sum(UserAnswer.points), 0)).where(
        UserAnswer.question_id.in_([q.id for q in steps])
    )
    lives = daily.lives(db, steps)
    return RunOut(
        session_id=sess.id,
        step=len(steps),
        lives=lives,
        score=db.scalar(points) or 0,
        correct=sum(won),
        marks=[w for q, w in zip(steps, won, strict=True) if rounds.is_over(q)],
        over=not lives,
        counts=any(rounds.is_over(q) and completion.completed(db, q) for q in steps),
        challenge=challenge,
    )


@router.post("/state", response_model=StateOut)
def state(body: StateIn, db: Db, user: User) -> StateOut:
    if user:  # the account's own rounds, whatever this browser remembers
        own = boards.daily_session(db, user.id, MODE)
        body.session_id = own.id if own else None
    day = daily.today()
    prizes.settle(db)
    db.commit()
    run, stats = None, None
    # another player's session reads as no session at all
    if body.session_id and (user or accounts.may_play(db, body.session_id, user)):
        sess = _daily_session(db, body.session_id)
        run, stats = _run(db, sess, day), _stats(db, sess.id)
    mine = select(PlayerProgress.id).where(PlayerProgress.account_id == user.id) if user else None
    return StateOut(
        date=day,
        seconds_to_next=calendar.seconds_to_next(clock.now()),
        run=run if run and run.step else None,
        stats=stats,
        streak=boards.streak(db, user.id) if user else None,
        prizes=[Prize(**p) for p in prizes.waiting(db, db.scalar(mine))]
        if mine is not None and settings.enabled("packs")
        else [],
    )


@router.post(
    "/run",
    response_model=RunOut,
    dependencies=[Depends(require(f)) for f in ("endless", "detective")],
)
def next_step(body: StateIn, db: Db, user: User) -> RunOut:
    """The step on the table, or the next one. No challenge once the lives are gone."""
    if user:  # one daily session per account, so each step is played once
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
        q = daily.open_step(db, sess, day)
    except generation.NoValidCombination:
        db.rollback()
        raise HTTPException(409, "no_valid_combination") from None
    db.flush()
    out = _run(db, sess, day, _challenge(db, q) if q else None)
    db.commit()
    return out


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
    if body.kind == "grid":
        cell = daily.played(db, sess, day).get("grid")
        if cell is None or not rounds.is_over(cell):
            raise HTTPException(409, "finish today's puzzle first")
        score, total = _solved(db, cell.id), 9
    else:
        run = _run(db, sess, day)
        if not run.step or not run.over:
            raise HTTPException(409, "finish today's puzzle first")
        score, total = run.correct, run.step
    link = ShareLink(
        id=secrets.token_urlsafe(9),
        mode=body.kind,
        day=day,
        score=score,
        total=total,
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
