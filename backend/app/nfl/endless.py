"""Endless mode steps: one-attempt rounds of the other modes, plus a single grid square."""

import random
from typing import Any

from sqlalchemy.orm import Session

from app.config import settings
from app.db.models import GameSession, Question
from app.engine import rounds
from app.engine import tuning as t
from app.nfl import connections, detective, generation, milestones
from app.nfl import grid as g
from app.nfl.data import info

# kind -> the feature flag it also needs
KINDS = {
    "player_identification": None,
    "statistical_roulette": None,
    "career_detective": "detective",
    "grid_cell": "grid",
    "connections": "connections",
    "milestone": "challenges2",
}


def tier(step: int, ceiling: str = "expert") -> str:
    """`step` counts from 0; the ramp starts easy and stops at the difficulty the player chose."""
    ramp = next(name for start, name in reversed(t.ENDLESS_RAMP) if step >= start)
    names = list(t.DIFFICULTY)
    return names[min(names.index(ramp), names.index(ceiling))]


def _square(counts: list[list[int]], difficulty: str) -> tuple[int, int]:
    """Harder steps take squares that fewer players fit."""
    order = sorted(((r, c) for r in range(3) for c in range(3)), key=lambda x: -counts[x[0]][x[1]])
    at = 2 * list(t.DIFFICULTY).index(difficulty)
    return random.choice(order[at : at + 3])


def _cell(db: Session, session: GameSession, difficulty: str) -> Question:
    try:
        grid = g.build(db, info(db).cutoff, random.Random())
    except g.NoValidGrid:
        raise generation.NoValidCombination from None
    row, col = _square(grid["counts"], difficulty)
    labels = (grid["rows"][row]["label"], grid["cols"][col]["label"])
    payload = {
        "public": {
            "mode": "grid_cell",
            "difficulty": difficulty,
            "round_type": "single",
            "prompt": f"Name a player: {labels[0]} and {labels[1][0].lower()}{labels[1][1:]}.",
            "rules_text": f"Regular season statistics through {grid['cutoff']}.",
        },
        "cell": {"cutoff": grid["cutoff"], "keys": sorted(g.keys_of(grid, row, col))},
        "round": {},  # start() sets the limits for every kind
    }
    return rounds.new_question(
        db, session, "grid_cell", payload, {"cutoff": grid["cutoff"]}, "single", 0
    )


def _make(
    db: Session, session: GameSession, st: dict[str, Any], kind: str, difficulty: str
) -> Question:
    st = st | {"mode": kind, "difficulty": difficulty}
    if kind == "grid_cell":
        return _cell(db, session, difficulty)
    if kind == "milestone":
        return milestones.new_round(db, session, difficulty)
    if kind == "connections":
        return connections.new_round(db, session, difficulty)
    if kind == "career_detective":
        return detective.start(db, session, st)
    return generation.generate(db, session, st, {}, {})


def start(
    db: Session,
    session: GameSession,
    st: dict[str, Any],
    step: int,
    last: str | None,
    level: str | None = None,
) -> Question:
    """A random kind, never the same one twice running; the first is a photo, the quickest win."""
    ceiling = st.get("ceiling", "expert") if settings.enabled("difficulty") else "expert"
    kinds = [k for k, flag in KINDS.items() if k != last and (not flag or settings.enabled(flag))]
    random.shuffle(kinds)
    if step == 0:
        kinds = ["player_identification"]
    for kind in kinds:
        try:
            q = _make(db, session, st, kind, level or tier(step, ceiling))
            break
        except generation.NoValidCombination:
            if kind == kinds[-1]:
                raise
    public = q.payload["public"]
    if q.mode == "player_identification":
        public = public | {"rules_text": "Name the player. One guess."}
    q.payload = q.payload | {
        "public": public,
        "round": q.payload["round"] | {"max_attempts": 1, "ends_on_correct": True},
    }
    return q
