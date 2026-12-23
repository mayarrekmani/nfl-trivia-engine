# ruff: noqa: F811
"""R500, R501: the squad's power and the auto-fill button."""

import pytest
from test_packs import catalogue  # noqa: F401
from test_squad import squad_of

from app.db.models import CardInventory
from app.engine import tuning as t
from app.nfl.dreamteam import SLOTS


def test_R501_auto_fill_saves_the_best_owned_card_per_slot(client, db, catalogue) -> None:
    who, pid, seen = squad_of(db, catalogue)
    got = client.post("/squad/auto", headers=who)
    assert got.status_code == 200, got.text
    slots = {s["slot"]: s["card"] for s in got.json()["slots"]}
    assert slots["QB"]["card_id"] == seen["QB"].card_id
    used = [c["card_id"] for c in slots.values() if c]
    assert len(used) == len(set(used))
    owned = {c.card_id for c in seen.values()}
    assert set(used) <= owned
    for slot, card in slots.items():
        if card is None:  # nothing left that fits
            left = [c for c in seen.values() if c.card_id not in used]
            assert not [c for c in left if c.position in SLOTS[slot]]
    assert client.get("/squad", headers=who).json()["overall"] == got.json()["overall"]


def test_R500_the_squad_shows_each_slots_power_and_leaves_the_rating_alone(
    client, db, catalogue
) -> None:
    who, pid, seen = squad_of(db, catalogue)
    qb = seen["QB"]
    before = qb.overall_rating
    db.get(CardInventory, (pid, qb.card_id)).level = 3
    db.commit()
    got = client.post("/squad/auto", headers=who).json()
    slot = next(s for s in got["slots"] if s["slot"] == "QB")
    assert slot["power"] == round(t.SQUAD_WEIGHTS["QB"] * min(99, before + 3), 1)
    assert got["overall"] == pytest.approx(sum(s["power"] for s in got["slots"]), abs=0.5)
    db.refresh(qb)
    assert qb.overall_rating == before


def test_R501_auto_fill_is_off_with_the_squad_flag(client, monkeypatch) -> None:
    from test_progress import me

    from app.config import settings

    monkeypatch.setattr(settings, "features", "arcade,ultimate")
    assert client.post("/squad/auto", headers=me()).status_code == 404
