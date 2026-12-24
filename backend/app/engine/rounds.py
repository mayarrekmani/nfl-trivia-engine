"""Sport-neutral sessions, rounds, timers and answer recording."""

import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import GameSession, Player, Question, UserAnswer, UserStats
from app.engine import clock
from app.engine.scoring import score

GRACE = timedelta(seconds=1)
SPIN = timedelta(seconds=4)


@dataclass
class Outcome:
    """What a sport's evaluator says about one submission."""

    result: str  # correct | incorrect | duplicate | unknown_player
    player_id: str | None = None
    info: dict[str, Any] = field(default_factory=dict)


def create_session(db: Session, mode: str, settings: dict[str, Any]) -> GameSession:
    s = GameSession(id=uuid.uuid4(), mode=mode, settings=settings, created_at=clock.now())
    db.add(s)
    db.add(UserStats(session_id=s.id, score=0, streak=0, best_streak=0, correct=0, attempts=0))
    db.flush()
    return s


def stats_of(db: Session, session_id: uuid.UUID, lock: bool = False) -> UserStats:
    q = select(UserStats).where(UserStats.session_id == session_id)
    return db.execute(q.with_for_update() if lock else q).scalar_one()


def new_question(
    db: Session,
    session: GameSession,
    mode: str,
    payload: dict[str, Any],
    provenance: dict[str, Any],
    round_type: str,
    time_limit: int,
) -> Question:
    """Ends the session's open rounds, then stores the new one with its time window."""
    now = clock.now()
    # lock order everywhere: session, question, user_stats
    db.execute(select(GameSession.id).where(GameSession.id == session.id).with_for_update())
    for old in db.scalars(
        select(Question)
        .where(Question.session_id == session.id, Question.revealed_at.is_(None))
        .with_for_update()
    ):
        end_round(db, old)
    start = now + SPIN if round_type == "timed" else now
    q = Question(
        id=uuid.uuid4(),
        session_id=session.id,
        mode=mode,
        payload=payload,
        provenance=provenance,
        created_at=now,
        started_at=start,
        ends_at=start + timedelta(seconds=time_limit) if round_type == "timed" else None,
    )
    db.add(q)
    db.flush()
    return q


def open_round(db: Session, session_id: uuid.UUID) -> Question | None:
    """The session's unrevealed round, with the session locked as new_question locks it."""
    db.execute(select(GameSession.id).where(GameSession.id == session_id).with_for_update())
    return db.scalars(
        select(Question)
        .where(Question.session_id == session_id, Question.revealed_at.is_(None))
        .with_for_update()
    ).first()


def show_prepared(q: Question) -> None:
    """A round made ahead is first shown now, so its clock starts now."""
    shift = clock.now() - q.created_at
    q.payload = {k: v for k, v in q.payload.items() if k != "ahead"}
    if q.started_at is not None:
        q.started_at += shift
    if q.ends_at is not None:
        q.ends_at += shift
    q.created_at += shift  # claims are refused for rounds created long ago


def lock_question(db: Session, question_id: uuid.UUID) -> Question | None:
    sid = db.scalar(select(Question.session_id).where(Question.id == question_id))
    if sid is not None:  # session first, as new_question does
        db.execute(select(GameSession.id).where(GameSession.id == sid).with_for_update())
    return db.execute(
        select(Question).where(Question.id == question_id).with_for_update()
    ).scalar_one_or_none()


def expired(q: Question) -> bool:
    return q.ends_at is not None and clock.now() > q.ends_at + GRACE


def is_over(q: Question) -> bool:
    return q.revealed_at is not None or expired(q)


def incorrect_count(db: Session, q: Question) -> int:
    return (
        db.scalar(
            select(func.count()).where(
                UserAnswer.question_id == q.id, UserAnswer.result == "incorrect"
            )
        )
        or 0
    )


def attempts_left(db: Session, q: Question) -> int | None:
    cap = q.payload["round"]["max_attempts"]
    return None if cap is None else max(0, cap - incorrect_count(db, q))


def end_round(db: Session, q: Question) -> None:
    """Idempotent. A shown round that ends without a correct answer resets the streak."""
    if q.revealed_at is not None:
        return
    q.revealed_at = clock.now()
    got = db.scalar(
        select(func.count()).where(UserAnswer.question_id == q.id, UserAnswer.result == "correct")
    )
    if not got and q.session_id and "ahead" not in q.payload:  # nobody saw it
        stats_of(db, q.session_id, lock=True).streak = 0


def submit(
    db: Session,
    q: Question,
    submitted: str,
    evaluate: Callable[[set[str]], Outcome],
    worth: int | None = None,
    share: float = 1.0,
) -> tuple[str, int, Outcome, int | None]:
    """Record one answer on a locked question. Returns (result, points, outcome, attempts_left).

    Caller has locked `q` and checked it is not over. `evaluate` gets the accepted player IDs.
    """
    assert q.session_id is not None
    accepted = set(
        db.scalars(
            select(UserAnswer.player_id).where(
                UserAnswer.question_id == q.id, UserAnswer.result == "correct"
            )
        )
    )
    out = evaluate({a for a in accepted if a})
    if (
        out.result == "incorrect"
        and out.player_id
        and db.scalar(
            select(func.count()).where(
                UserAnswer.question_id == q.id,
                UserAnswer.player_id == out.player_id,
                UserAnswer.result == "incorrect",
            )
        )
    ):  # a retry of a lost response: same verdict, no new attempt, score or streak change
        return out.result, 0, out, attempts_left(db, q)
    st = stats_of(db, q.session_id, lock=True)
    points = 0
    if out.result == "correct":
        left = 0.0
        if q.ends_at is not None and q.started_at is not None:
            span = (q.ends_at - q.started_at).total_seconds()
            left = (q.ends_at - clock.now()).total_seconds() / span
        # a mode with its own scoring passes what a correct answer is worth
        if worth is None:
            worth = round(score(q.payload["public"]["difficulty"], st.streak, left) * share)
        points = worth
        st.score += points
        st.streak += 1
        st.best_streak = max(st.best_streak, st.streak)
        st.correct += 1
        st.attempts += 1
    elif out.result == "incorrect":
        st.streak = 0
        st.attempts += 1
    db.add(
        UserAnswer(
            question_id=q.id,
            submitted=submitted,
            player_id=out.player_id,
            result=out.result,
            points=points,
            created_at=clock.now(),
        )
    )
    db.flush()
    rd = q.payload["round"]
    left_n = attempts_left(db, q)
    if (out.result == "correct" and rd["ends_on_correct"]) or left_n == 0:
        end_round(db, q)
    return out.result, points, out, left_n


def history(db: Session, session_id: uuid.UUID) -> list[dict[str, Any]]:
    """Every round of a session; answers appear only once the round is over."""
    rows = []
    for q in db.scalars(
        select(Question).where(Question.session_id == session_id).order_by(Question.created_at)
    ):
        if "ahead" in q.payload:
            continue
        done = is_over(q)
        ans = db.execute(  # a picked answer is stored as an id: history shows the name (R316)
            select(UserAnswer, Player.display_name)
            .outerjoin(Player, Player.player_id == UserAnswer.player_id)
            .where(UserAnswer.question_id == q.id)
            .order_by(UserAnswer.id)
        ).all()
        rows.append(
            {
                "challenge_id": q.id,
                "mode": q.mode,
                "prompt": q.payload["public"]["prompt"],
                "difficulty": q.payload["public"]["difficulty"],
                "created_at": q.created_at,
                "status": "finished" if done else "open",
                "points": sum(a.points for a, _ in ans),
                "answers": [(name or a.submitted, a.result, a.points) for a, name in ans]
                if done
                else [],
            }
        )
    return rows


def leaderboard(db: Session, limit: int) -> list[tuple[GameSession, UserStats]]:
    return [
        (r[0], r[1])
        for r in db.execute(
            select(GameSession, UserStats)
            .join(UserStats, UserStats.session_id == GameSession.id)
            .where(UserStats.score > 0)
            .order_by(UserStats.score.desc(), UserStats.best_streak.desc(), GameSession.created_at)
            .limit(limit)
        )
    ]
