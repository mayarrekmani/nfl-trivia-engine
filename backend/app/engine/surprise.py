"""Occasional bonus rounds. Sport-neutral."""

import random
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.db.models import Question
from app.engine import tuning as t
from app.engine.rounds import SPIN


def chance(rate: float) -> float:
    """The roll for a round that may be a surprise. One never follows another, so rolling a
    little higher than `rate` makes surprises `rate` of all rounds in the long run."""
    return rate / (1 - rate) if rate < 0.5 else 1.0


def maybe(db: Session, q: Question, kinds: tuple[str, ...] | None = None) -> None:
    """Turns a new round into a surprise, never two in a row."""
    if random.random() >= chance(settings.surprise_chance):
        return
    last = db.scalar(
        select(Question.payload)
        .where(Question.session_id == q.session_id, Question.id != q.id)
        .order_by(Question.created_at.desc())
        .limit(1)
    )
    if last and last["public"].get("surprise"):
        return
    kind = random.choice(kinds or t.SURPRISES)
    public = q.payload["public"] | {"surprise": kind}
    if kind == "lightning" and q.ends_at is None and q.started_at is not None:
        public["round_type"] = "timed"
        if q.mode != "player_identification":  # the wheel spins first, as in timed rounds
            q.started_at += SPIN
        q.ends_at = q.started_at + timedelta(seconds=t.LIGHTNING_SECONDS)
    q.payload = q.payload | {"public": public}
