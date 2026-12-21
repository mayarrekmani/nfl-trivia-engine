"""The daily puzzles: generated once per New York date, stored, and copied into each session."""

import random
from datetime import date
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db.models import DailyPuzzle, GameSession, Question, UserStats
from app.engine import clock, rounds
from app.engine import daily as calendar
from app.nfl import connections, detective, generation, grid
from app.nfl.data import info

ROUNDS = 3  # Who's That Player, Statistical Roulette (one answer), Career Detective


def today() -> date:
    return calendar.puzzle_date(clock.now())


def settings_for(cutoff: int, mode: str) -> dict[str, Any]:
    return {
        "mode": mode, "difficulty": "medium", "round_type": "single", "time_limit_seconds": 60,
        "include_postseason": False, "season_range": [1999, cutoff], "randomize_team": True,
        "player_status": "any",
    }  # fmt: skip


def _make_rounds(db: Session, day: date) -> dict[str, Any]:
    """Build the three rounds with the ordinary generators, in a session that is thrown away."""
    cutoff = info(db).cutoff
    sess = rounds.create_session(db, "daily", settings_for(cutoff, "daily"))
    made = []
    for mode in ("player_identification", "statistical_roulette", "career_detective"):
        st = settings_for(cutoff, mode)
        q = (
            detective.start(db, sess, st)
            if mode == "career_detective"
            else generation.generate(db, sess, st, {}, {})
        )
        made.append({"mode": q.mode, "payload": q.payload, "provenance": q.provenance})
    db.execute(delete(Question).where(Question.session_id == sess.id))
    db.execute(delete(UserStats).where(UserStats.session_id == sess.id))
    db.execute(delete(GameSession).where(GameSession.id == sess.id))
    return {"rounds": made}


def _stored(db: Session, day: date, kind: str) -> dict[str, Any]:
    q = select(DailyPuzzle.payload).where(DailyPuzzle.day == day, DailyPuzzle.kind == kind)
    found: dict[str, Any] | None = db.scalar(q)
    if found is not None:
        return found
    if kind == "grid":
        built = grid.build(db, info(db).cutoff, random.Random(calendar.seed(day, "grid")), "medium")
    elif kind == "connections":
        rng = random.Random(calendar.seed(day, kind))
        built = connections.build(db, info(db).cutoff, "medium", rng)
    else:
        built = _make_rounds(db, day)
    # two first visitors may both build one; the first to insert wins and both serve that
    db.execute(
        insert(DailyPuzzle).values(day=day, kind=kind, payload=built).on_conflict_do_nothing()
    )
    stored: dict[str, Any] | None = db.scalar(q)
    assert stored is not None
    return stored


def connections_of(db: Session, day: date) -> dict[str, Any]:
    return _stored(db, day, "connections")


def grid_of(db: Session, day: date) -> dict[str, Any]:
    return _stored(db, day, "grid")


def played(db: Session, sess: GameSession, day: date) -> dict[str, Question]:
    """This session's rounds of one day, by slot ("0", "1", "2", "grid")."""
    out = {}
    for q in db.scalars(select(Question).where(Question.session_id == sess.id)):
        tag = q.payload.get("daily")
        if tag and tag["day"] == day.isoformat():
            out[str(tag["slot"])] = q
    return out


def last_day(db: Session, sess: GameSession) -> date | None:
    q = select(Question.payload["daily"]["day"].astext).where(Question.session_id == sess.id)
    days = [d for d in db.scalars(q) if d]
    return date.fromisoformat(max(days)) if days else None


def existing(db: Session, sess: GameSession, day: date, slot: str) -> Question | None:
    return played(db, sess, day).get(slot)


def open_round(db: Session, sess: GameSession, day: date, index: int) -> Question:
    """The session's copy of one daily round; asking again returns the same one."""
    if old := existing(db, sess, day, str(index)):
        return old
    made = _stored(db, day, "rounds")["rounds"][index]
    payload = made["payload"] | {"daily": {"day": day.isoformat(), "slot": index}}
    return rounds.new_question(db, sess, made["mode"], payload, made["provenance"], "single", 0)
