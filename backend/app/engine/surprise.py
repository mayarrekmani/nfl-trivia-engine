"""Occasional bonus rounds. Sport-neutral."""

import random
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.db.models import Question
from app.engine import tuning as t
from app.engine.rounds import SPIN


def maybe(db: Session, q: Question) -> None:
    """Turns a new round into a surprise, at most once per game session."""
    if random.random() >= settings.surprise_chance:
        return
    before = db.scalars(select(Question.payload).where(Question.session_id == q.session_id))
    if any(p["public"].get("surprise") for p in before):
        return
    kind = random.choice(t.SURPRISES)
    public = q.payload["public"] | {"surprise": kind}
    if kind == "lightning" and q.ends_at is None and q.started_at is not None:
        public["round_type"] = "timed"
        if q.mode != "player_identification":  # the wheel spins first, as in timed rounds
            q.started_at += SPIN
        q.ends_at = q.started_at + timedelta(seconds=t.LIGHTNING_SECONDS)
    q.payload = q.payload | {"public": public}
