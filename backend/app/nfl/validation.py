"""Answer evaluation and the reveal."""

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Player, Question, UserAnswer
from app.engine.rounds import Outcome
from app.nfl import eligibility as el
from app.nfl import grid, players
from app.nfl.data import info


def evaluate(
    db: Session, q: Question, answer: str | None, player_id: str | None, accepted: set[str]
) -> Outcome:
    if q.mode == "connections":  # the answer is one of the offered links, not a player
        return Outcome("correct" if answer == q.payload["connection"] else "incorrect")
    ids = players.resolve(db, answer, player_id)
    if not ids:
        return Outcome("unknown_player")
    if q.mode in ("player_identification", "career_detective"):
        target = q.payload["target_player_id"]
        return Outcome(
            "correct" if target in ids else "incorrect", target if target in ids else ids[0]
        )
    if q.mode == "grid_cell":
        cell = q.payload["cell"]
        member = grid.memberships(db, cell["cutoff"], ids)
        fits = [i for i in ids if set(cell["keys"]) <= member.get(i, set())]
        return Outcome("correct" if fits else "incorrect", (fits or ids)[0])
    rules = q.payload["rules"]
    hits = [pid for pid, _ in el.eligible(db, rules, ids=ids)]
    fresh = [p for p in hits if p not in accepted]
    if fresh:
        result, pid = "correct", fresh[0]
    elif hits:
        result, pid = "duplicate", hits[0]
    else:
        result, pid = "incorrect", ids[0]
    out = Outcome(result, pid)
    if result in ("correct", "incorrect"):
        value, played = el.player_info(db, rules, pid)
        out.info = {"value": value, "played_for_team": played}
    return out


def _names(db: Session, ids: list[str]) -> dict[str, Player]:
    return {p.player_id: p for p in db.scalars(select(Player).where(Player.player_id.in_(ids)))}


def reveal(db: Session, q: Question) -> dict[str, Any]:
    if q.mode == "connections":
        return {"connection": q.payload["connection"]}
    if q.mode in ("player_identification", "career_detective"):
        p = db.get(Player, q.payload["target_player_id"])
        assert p is not None
        return {"player": players.detail(db, p, info(db).cutoff)}
    if q.mode == "grid_cell":
        cell = q.payload["cell"]
        member = grid.memberships(db, cell["cutoff"])
        fits = [p for p, keys in member.items() if set(cell["keys"]) <= keys]
        known = sorted(
            _names(db, fits).values(), key=lambda p: (-(p.last_season or 0), p.display_name)
        )
        examples = [
            {"player_id": p.player_id, "name": p.display_name, "value": 0} for p in known[:10]
        ]
        return {"eligible": examples, "eligible_count": len(fits)}
    rules = q.payload["rules"]
    top = el.eligible(db, rules, limit=25)
    acc = list(
        db.execute(
            select(UserAnswer.player_id, UserAnswer.points)
            .where(UserAnswer.question_id == q.id, UserAnswer.result == "correct")
            .order_by(UserAnswer.id)
        )
    )
    accepted = [(a[0], a[1]) for a in acc if a[0]]
    people = _names(db, [t[0] for t in top] + [a[0] for a in accepted])

    def row(pid: str, value: Any) -> dict[str, Any]:
        return {"player_id": pid, "name": people[pid].display_name, "value": value}

    return {
        "accepted": [
            row(pid, el.player_info(db, rules, pid)[0]) | {"points": pts} for pid, pts in accepted
        ],
        "eligible": [row(pid, v) for pid, v in top],
        "eligible_count": el.count(db, rules),
    }
