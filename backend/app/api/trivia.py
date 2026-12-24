"""The trivia boost: ordinary photo rounds tied to one game. They are answered through /game and
claimed like any round; this only creates them and counts the correct ones."""

import random
import uuid
from typing import Any, cast

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.accounts import service as accounts
from app.api import schemas as s_
from app.api.game import _challenge, _resolve
from app.config import settings
from app.db.models import Account, Question, UserAnswer
from app.engine import rounds
from app.engine import tuning as t
from app.nfl import daily, detective, generation
from app.nfl.data import info

CLUTCH_KINDS = ("player_identification", "statistical_roulette", "career_detective")


def _open(db: Session, held: dict[str, Any]) -> Question | None:
    ids = held.get("questions", [])
    q = db.get(Question, uuid.UUID(ids[-1])) if ids else None
    return q if q is not None and not rounds.is_over(q) else None


def ask(
    db: Session, user: Account | None, held: dict[str, Any], difficulty: str
) -> tuple[dict[str, Any], s_.Challenge]:
    """The open question, or the next one while the game has any left."""
    if q := _open(db, held):
        return held, _challenge(db, q)
    ids = held.get("questions", [])
    if len(ids) >= t.BOOSTS_PER_GAME:
        raise HTTPException(409, "no trivia questions left for this game")
    level = cast(s_.Difficulty, difficulty)
    st = _resolve(db, {}, s_.SettingsIn(mode="player_identification", difficulty=level))
    sess = rounds.create_session(db, st["mode"], st)
    accounts.own(db, sess.id, user)
    try:
        q = generation.generate(db, sess, st, {}, {})
    except generation.NoValidCombination:
        raise HTTPException(409, "no_valid_combination") from None
    return held | {"questions": [*ids, str(q.id)]}, _challenge(db, q)


def clutch(
    db: Session, user: Account | None, held: dict[str, Any], difficulty: str, seed: str
) -> tuple[dict[str, Any], s_.Challenge]:
    """The one mixed question of a season game: which kind is drawn from the game's seed."""
    if q := _open(db, held):
        return held, _challenge(db, q)
    if held.get("questions"):
        raise HTTPException(409, "the clutch question for this game is used")
    kinds = [k for k in CLUTCH_KINDS if k != "career_detective" or settings.enabled("detective")]
    mode = random.Random(f"{seed}:kind").choice(kinds)
    st = daily.settings_for(info(db).cutoff, mode) | {"difficulty": difficulty}
    sess = rounds.create_session(db, mode, st)
    accounts.own(db, sess.id, user)
    try:
        q = (
            detective.start(db, sess, st)
            if mode == "career_detective"
            else generation.generate(db, sess, st, {}, {})
        )
    except generation.NoValidCombination:
        raise HTTPException(409, "no_valid_combination") from None
    return held | {"questions": [str(q.id)]}, _challenge(db, q)


def correct(db: Session, held: dict[str, Any]) -> int:
    """How many of this game's questions were answered correctly: the boosts earned."""
    ids = [uuid.UUID(i) for i in held.get("questions", [])]
    return db.scalar(
        select(func.count(func.distinct(UserAnswer.question_id))).where(
            UserAnswer.question_id.in_(ids), UserAnswer.result == "correct"
        )
    ) or 0  # fmt: skip


def status(db: Session, held: dict[str, Any]) -> dict[str, Any]:
    q = _open(db, held)
    return {
        "asked": len(held.get("questions", [])),
        "most": t.BOOSTS_PER_GAME,
        "earned": correct(db, held),
        "open": _challenge(db, q).model_dump(mode="json") if q else None,
    }
