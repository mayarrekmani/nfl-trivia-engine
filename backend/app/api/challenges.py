"""Milestone rounds. Answers use the shared /game endpoints."""

import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.accounts import service as accounts
from app.api import schemas as s
from app.api.deps import Db, User, require
from app.api.game import _challenge, _playable, _resolve
from app.config import settings
from app.engine import rounds, surprise
from app.nfl import generation, milestones

router = APIRouter(prefix="/challenges", dependencies=[Depends(require("challenges2"))])

MODE = "milestone"


class StartIn(BaseModel):
    session_id: uuid.UUID | None = None
    difficulty: s.Difficulty | None = None


@router.post("/start", response_model=s.Challenge, status_code=201)
def start(body: StartIn, db: Db, user: User) -> s.Challenge:
    if body.session_id:
        sess = _playable(db, body.session_id, user)
        if sess.mode != MODE:
            raise HTTPException(422, "not a Milestones session")
    else:
        sess = rounds.create_session(db, MODE, _resolve(db, {"mode": MODE}, s.SettingsIn()))
        accounts.own(db, sess.id, user)
    difficulty = body.difficulty or sess.settings["difficulty"]
    if difficulty == "random":
        difficulty = "medium"
    sess.settings = sess.settings | {"difficulty": difficulty}
    try:
        q = milestones.new_round(db, sess, difficulty)
    except generation.NoValidCombination:
        db.rollback()
        raise HTTPException(409, "no_valid_combination") from None
    if settings.enabled("arcade"):
        surprise.maybe(db, q, ("double",))  # no timer on these screens
    db.commit()
    return _challenge(db, q)
