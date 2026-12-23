import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.accounts import service as accounts
from app.api import schemas as s
from app.api.deps import Db, User, require
from app.api.game import _challenge, _locked, _playable, _resolve
from app.config import settings
from app.engine import rounds, surprise
from app.nfl import detective, generation

router = APIRouter(prefix="/detective", dependencies=[Depends(require("detective"))])

MODE = "career_detective"


class StartIn(BaseModel):
    difficulty: s.Difficulty | None = None
    session_id: uuid.UUID | None = None


class ClueOut(BaseModel):
    clues: list[s.Clue]
    total: int


@router.post("/start", response_model=s.Challenge, status_code=201)
def start(body: StartIn, db: Db, user: User) -> s.Challenge:
    over = s.SettingsIn(difficulty=body.difficulty)
    if body.session_id:
        sess = _playable(db, body.session_id, user)
        if sess.mode != MODE:
            raise HTTPException(422, "not a Career Detective session")
        st = _resolve(db, sess.settings, over)
    else:
        st = _resolve(db, {"mode": MODE}, over)
        sess = rounds.create_session(db, MODE, st)
        accounts.own(db, sess.id, user)
    sess.settings = st  # the next round keeps the chosen difficulty
    try:
        q = detective.start(db, sess, st)
    except generation.NoValidCombination:
        db.rollback()
        raise HTTPException(409, "no_valid_combination") from None
    if settings.enabled("arcade"):
        surprise.maybe(db, q, ("double",))  # no timer on these screens
    db.commit()
    return _challenge(db, q)


@router.post("/clue", response_model=ClueOut)
def clue(body: s.RevealIn, db: Db, user: User) -> ClueOut:
    q = _locked(db, body.challenge_id, user)
    if q.mode != MODE or rounds.is_over(q):
        db.rollback()
        raise HTTPException(409, "round already over")
    clues = detective.next_clue(q)
    if clues is None:
        db.rollback()
        raise HTTPException(409, "no more clues")
    db.commit()
    return ClueOut.model_validate({"clues": clues, "total": len(detective.KINDS)})
