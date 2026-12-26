"""The squad (H8): eight slots, the same shape as the Dream Team draft. The server decides what a
slot accepts, what is owned and what the team overall is."""

import uuid
from collections.abc import Iterable
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Card, CardInventory, PlayerProgress, Question, UserAnswer, XpAward
from app.engine import counts
from app.engine import tuning as t
from app.nfl import cardview, positions
from app.nfl.dreamteam import SLOTS
from app.nfl.packs import PackError
from app.nfl.upgrades import shown

ORDER = list(t.SQUAD_WEIGHTS)


def _cards(db: Session, pid: uuid.UUID, ids: list[str]) -> dict[str, tuple[Card, int]]:
    rows = db.execute(
        select(Card, CardInventory.level)
        .join(CardInventory, CardInventory.card_id == Card.card_id)
        .where(CardInventory.progress_id == pid, Card.card_id.in_(ids))
    )
    return {c.card_id: (c, level) for c, level in rows}


def save(db: Session, row: PlayerProgress, slots: dict[str, str | None]) -> None:
    """Replace the lineup. Every filled slot needs an owned card of an accepted position, and no
    card may fill two slots."""
    if set(slots) - set(SLOTS):
        raise PackError(422, "unknown slot")
    filled = {s: c for s, c in slots.items() if c}
    if len(set(filled.values())) != len(filled):
        raise PackError(422, "a card can fill only one slot")
    owned = _cards(db, row.id, list(filled.values()))
    for slot, cid in filled.items():
        if cid not in owned:
            raise PackError(422, "you do not own that card")
        at = positions.group(owned[cid][0].position)
        if at is None:
            raise PackError(422, "that position cannot play in a squad")
        if at not in SLOTS[slot]:
            raise PackError(422, f"{slot} takes {', '.join(SLOTS[slot])}")
    new = {s: filled.get(s) for s in ORDER}
    # one lineup for Season and battles: a changed squad picks the battle hand afresh (R1023)
    stale = {"hand"} if new != row.state.get("squad") else set()
    row.state = {k: v for k, v in row.state.items() if k not in stale} | {"squad": new}
    counts.count(db, "squad_saved")


def view(db: Session, row: PlayerProgress) -> dict[str, Any]:
    saved = row.state.get("squad") or {}
    owned = _cards(db, row.id, [c for c in saved.values() if c])
    out, total = [], 0.0
    for slot in ORDER:
        got = owned.get(saved.get(slot) or "")
        rating = shown(got[0].overall_rating, got[1]) if got else 0
        total += t.SQUAD_WEIGHTS[slot] * rating
        card = got and cardview.summary(got[0]) | {"shown": rating, "level": got[1]}
        out.append(
            {
                "slot": slot,
                "accepts": list(SLOTS[slot]),
                "card": card or None,
                "power": round(t.SQUAD_WEIGHTS[slot] * rating, 1),
            }
        )
    return {"slots": out, "overall": round(total, 1), "weights": t.SQUAD_WEIGHTS}


def from_dream_team(db: Session, row: PlayerProgress) -> dict[str, str | None]:
    """Fill the slots of your best paid Dream Team with owned cards of the same players, the
    highest shown rating first. A slot whose player has no owned card stays empty."""
    best = db.scalar(
        select(XpAward.question_id)
        .join(Question, Question.id == XpAward.question_id)
        .where(XpAward.progress_id == row.id, XpAward.mode == "dream_team", XpAward.correct > 0)
        .order_by(Question.payload["result"]["percent"].as_float().desc(), XpAward.created_at)
        .limit(1)
    )
    picks: Iterable[Any] = (
        db.execute(
            select(UserAnswer.submitted, UserAnswer.player_id).where(UserAnswer.question_id == best)
        )
        if best
        else []
    )
    mine = _cards(db, row.id, [c for (c,) in db.execute(
        select(CardInventory.card_id).where(CardInventory.progress_id == row.id))])  # fmt: skip
    out: dict[str, str | None] = dict.fromkeys(ORDER)
    used: set[str] = set()
    for submitted, player_id in picks:
        slot = submitted.split(":", 1)[0]
        if slot not in out:
            continue
        fit = sorted(
            (-shown(c.overall_rating, lv), c.card_id)
            for c, lv in mine.values()
            if c.player_id == player_id
            and positions.group(c.position) in SLOTS[slot]
            and c.card_id not in used
        )
        if fit:
            out[slot] = fit[0][1]
            used.add(fit[0][1])
    return out
