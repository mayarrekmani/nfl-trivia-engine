"""Connections rounds, free or today's. Guesses use the shared /game endpoints."""

import uuid
from functools import partial

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel
from sqlalchemy import select

from app.accounts import boards
from app.accounts import service as accounts
from app.api import schemas as s
from app.api.deps import Db, User, require
from app.api.game import _challenge, _playable, _resolve, _round
from app.config import settings
from app.db.models import GameSession
from app.engine import rounds
from app.nfl import connections, daily, generation

router = APIRouter(prefix="/connections", dependencies=[Depends(require("connections"))])

MODE = "connections"


class StartIn(BaseModel):
    session_id: uuid.UUID | None = None
    difficulty: s.Difficulty | None = None
    daily: bool = False
    ahead: bool = False  # ignored for the daily round


@router.post("/start", response_model=s.Challenge, status_code=201)
def start(body: StartIn, db: Db, user: User) -> s.Challenge | Response:
    if body.daily and not settings.enabled("daily"):
        raise HTTPException(404, "not found")
    if user and body.daily:  # one daily session per account, as for the grid
        boards.lock(db, user.id)
        mine = boards.daily_session(db, user.id, MODE)
        body.session_id = mine.id if mine else None
    if body.session_id:
        sess = _playable(db, body.session_id, user)
        if sess.mode != MODE:
            raise HTTPException(422, "not a Connections session")
        db.execute(select(GameSession.id).where(GameSession.id == sess.id).with_for_update())
    else:
        sess = rounds.create_session(db, MODE, _resolve(db, {"mode": MODE}, s.SettingsIn()))
        accounts.own(db, sess.id, user)
    difficulty = body.difficulty or "medium"
    if difficulty == "random":
        difficulty = "medium"
    if not body.daily:
        make = partial(connections.new_round, db, sess, difficulty)
        return _round(db, sess, {"difficulty": difficulty}, body.ahead, make)
    try:
        day = daily.today()
        q = daily.existing(db, sess, day, MODE)
        if q is None:
            tag = {"daily": {"day": day.isoformat(), "slot": MODE}}
            q = connections.new_round(db, sess, "medium", daily.connections_of(db, day), tag)
        elif rounds.is_over(q):
            db.rollback()
            raise HTTPException(409, "round already over")
    except generation.NoValidCombination:
        db.rollback()
        raise HTTPException(409, "no_valid_combination") from None
    db.commit()
    return _challenge(db, q)
