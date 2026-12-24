"""The daily puzzles: generated once per New York date, stored, and copied into each session."""

import random
from datetime import date
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db.models import DailyPuzzle, GameSession, Question, UserAnswer, UserStats
from app.engine import clock, rounds
from app.engine import daily as calendar
from app.engine import tuning as t
from app.nfl import connections, endless, grid
from app.nfl.data import info


def today() -> date:
    return calendar.puzzle_date(clock.now())


def settings_for(cutoff: int, mode: str) -> dict[str, Any]:
    return {
        "mode": mode, "difficulty": "medium", "round_type": "single", "time_limit_seconds": 60,
        "include_postseason": False, "season_range": [1999, cutoff], "randomize_team": True,
        "player_status": "any",
    }  # fmt: skip


def _make_step(db: Session, day: date, step: int) -> dict[str, Any]:
    """Build one step of the run with the Endless generators, in a session that is thrown away."""
    cutoff = info(db).cutoff
    sess = rounds.create_session(db, "daily", settings_for(cutoff, "daily"))
    # earlier steps are this session's history, so nothing answered comes back (R23)
    earlier = [_stored(db, day, f"run{k}") for k in range(step)]
    for old in earlier:
        rounds.new_question(db, sess, old["mode"], old["payload"], old["provenance"], "single", 0)
    last = earlier[-1]["mode"] if earlier else None
    q = endless.start(db, sess, settings_for(cutoff, "daily"), step, last, level=t.RUN_LEVEL)
    made = {"mode": q.mode, "payload": q.payload, "provenance": q.provenance}
    db.execute(delete(Question).where(Question.session_id == sess.id))
    db.execute(delete(UserStats).where(UserStats.session_id == sess.id))
    db.execute(delete(GameSession).where(GameSession.id == sess.id))
    return made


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
        built = _make_step(db, day, int(kind.removeprefix("run")))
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


def run_steps(db: Session, sess: GameSession, day: date) -> list[Question]:
    """This session's run of one day, in the order dealt. Rounds from before v1.5.0 are not it."""
    q = select(Question).where(Question.session_id == sess.id)
    steps = {n: r for r in db.scalars(q) if (n := step_of(r)) is not None}
    return [r for n, r in sorted(steps.items()) if r.payload["daily"]["day"] == day.isoformat()]


def solved(db: Session, steps: list[Question]) -> list[bool]:
    won = set(
        db.scalars(
            select(UserAnswer.question_id).where(
                UserAnswer.question_id.in_([q.id for q in steps]), UserAnswer.result == "correct"
            )
        )
    )
    return [q.id in won for q in steps]


def lives(db: Session, steps: list[Question]) -> int:
    """A finished step without a correct answer cost a life."""
    lost = sum(
        rounds.is_over(q) and not won for q, won in zip(steps, solved(db, steps), strict=True)
    )
    return max(0, t.ENDLESS_LIVES - lost)


def step_of(q: Question) -> int | None:
    """Which step of a run this round is; None for anything else."""
    tag = q.payload.get("daily", {})
    return tag["slot"] if tag.get("run") else None


def streak_before(db: Session, sess: GameSession, q: Question) -> int:
    """Correct answers in a row in this run, just before this step."""
    day = date.fromisoformat(q.payload["daily"]["day"])
    n = 0
    for won in reversed(solved(db, run_steps(db, sess, day)[: step_of(q)])):
        if not won:
            break
        n += 1
    return n


def open_step(db: Session, sess: GameSession, day: date) -> Question | None:
    """The step on the table, else the next one; None when the lives are gone. Asking again
    returns the same step, so a reload costs nothing."""
    steps = run_steps(db, sess, day)
    if steps and not rounds.is_over(steps[-1]):
        return steps[-1]
    if not lives(db, steps):
        return None
    n = len(steps)
    made = _stored(db, day, f"run{n}")
    payload = made["payload"] | {"daily": {"day": day.isoformat(), "slot": n, "run": True}}
    return rounds.new_question(db, sess, made["mode"], payload, made["provenance"], "single", 0)
