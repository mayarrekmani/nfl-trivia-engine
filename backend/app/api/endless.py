"""Endless mode: three lives. Lives are counted from the stored rounds, never sent by the client."""

import uuid
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.accounts import service as accounts
from app.api import schemas as s
from app.api.deps import Db, User, require
from app.api.game import _challenge, _playable, _resolve, _reveal, _stats
from app.config import settings
from app.db.models import GameSession, Question, UserAnswer, WalletEntry, XpAward
from app.engine import rounds, scoring
from app.engine import tuning as t
from app.nfl import endless, generation

router = APIRouter(prefix="/endless", dependencies=[Depends(require("endless"))])

MODE = "endless"


class RunIn(BaseModel):
    session_id: uuid.UUID | None = None
    difficulty: Literal["easy", "medium", "hard", "expert"] | None = None  # where the ramp stops


class Missed(BaseModel):
    number: int
    prompt: str
    answer: str


class Summary(BaseModel):
    """A finished run. XP and coins are read from the ledgers, never added up by the browser."""

    answered: int
    accuracy: int  # percent
    xp: int
    coins: int
    missed: list[Missed]


class RunOut(BaseModel):
    session_id: uuid.UUID
    challenge: s.Challenge | None = None  # the open question; null once it is over
    step: int
    lives: int
    score: int
    correct: int
    streak: int
    best_streak: int
    multiplier: float
    summary: Summary | None = None  # once the last life is gone


def _steps(db: Session, session_id: uuid.UUID) -> list[Question]:
    q = select(Question).where(Question.session_id == session_id).order_by(Question.created_at)
    return list(db.scalars(q))


def _won(db: Session, steps: list[Question]) -> set[uuid.UUID]:
    q = select(UserAnswer.question_id).where(
        UserAnswer.question_id.in_([q.id for q in steps]), UserAnswer.result == "correct"
    )
    return set(db.scalars(q))


def _lives(db: Session, steps: list[Question]) -> int:
    """A finished step without a correct answer cost a life."""
    won = _won(db, steps)
    return max(0, t.ENDLESS_LIVES - sum(rounds.is_over(q) and q.id not in won for q in steps))


def _answer(db: Session, q: Question) -> str:
    r = _reveal(db, q)
    if r.player:
        return r.player.name
    if r.connection:
        return r.connection
    return ", ".join(a.name for a in (r.eligible or [])[:3])  # any of these counted


def _summary(db: Session, steps: list[Question]) -> Summary:
    won, ids = _won(db, steps), [q.id for q in steps]
    xp = db.scalar(select(func.sum(XpAward.xp)).where(XpAward.question_id.in_(ids))) or 0
    coins = db.scalar(
        select(func.sum(WalletEntry.amount)).where(
            WalletEntry.reason == "round", WalletEntry.ref.in_([str(i) for i in ids])
        )
    )
    return Summary(
        answered=len(steps),
        accuracy=round(100 * len(won) / len(steps)) if steps else 0,
        xp=xp + sum(q.payload.get("bonus_xp", 0) for q in steps),
        coins=coins or 0,
        missed=[
            Missed(number=n, prompt=q.payload["public"]["prompt"], answer=_answer(db, q))
            for n, q in enumerate(steps, 1)
            if q.id not in won
        ],
    )


def _run(db: Session, sess: GameSession, challenge: s.Challenge | None = None) -> RunOut:
    steps, st = _steps(db, sess.id), _stats(db, sess.id)
    lives = _lives(db, steps)
    return RunOut(
        summary=None if lives else _summary(db, steps),  # every step is over by then
        session_id=sess.id,
        challenge=challenge,
        step=len(steps),
        lives=lives,
        score=st.score,
        correct=st.correct,
        streak=st.streak,
        best_streak=st.best_streak,
        multiplier=scoring.endless_multiplier(st.streak),
    )


def _mine(db: Session, session_id: uuid.UUID, user: User) -> GameSession:
    sess = _playable(db, session_id, user)
    if sess.mode != MODE:
        raise HTTPException(422, "not an Endless session")
    return sess


@router.post("/next", response_model=RunOut)
def next_step(body: RunIn, db: Db, user: User) -> RunOut:
    if body.session_id:
        sess = _mine(db, body.session_id, user)
        # two requests at once must not both see the last life
        db.execute(select(GameSession.id).where(GameSession.id == sess.id).with_for_update())
    else:
        sess = rounds.create_session(db, MODE, _resolve(db, {"mode": MODE}, s.SettingsIn()))
        if body.difficulty and settings.enabled("difficulty"):  # the ramp stops here
            sess.settings = sess.settings | {"ceiling": body.difficulty}
        accounts.own(db, sess.id, user)
    steps = _steps(db, sess.id)
    for q in steps:
        if q.revealed_at is None:  # walking away from a step loses it
            rounds.end_round(db, q)
    out = None
    if _lives(db, steps):
        try:
            q = endless.start(
                db, sess, sess.settings, len(steps), steps[-1].mode if steps else None
            )
        except generation.NoValidCombination:
            db.rollback()
            raise HTTPException(409, "no_valid_combination") from None
        out = _challenge(db, q)
    run = _run(db, sess, out)
    db.commit()
    return run


@router.post("/state", response_model=RunOut)
def state(body: RunIn, db: Db, user: User) -> RunOut:
    if not body.session_id:
        raise HTTPException(422, "session_id is required")
    sess = _mine(db, body.session_id, user)
    steps = _steps(db, sess.id)  # a reload asks for the question still on the table
    out = _challenge(db, steps[-1]) if steps and not rounds.is_over(steps[-1]) else None
    run = _run(db, sess, out)
    db.commit()  # a summary stores the reveals it built
    return run
