# ruff: noqa: F811
"""R233, R234: duplicates become training points, upgrades are capped and never change the stored
rating, goals pay once."""

import uuid

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from test_packs import catalogue, fund, ledger_sum  # noqa: F401
from test_progress import me

from app.db.models import Card, CardInventory, PackOpening, PlayerProgress, WalletEntry
from app.engine import tuning as t
from app.nfl import upgrades


def own(db: Session, pid: uuid.UUID, card: Card, quantity: int = 1, level: int = 0) -> None:
    db.add(CardInventory(progress_id=pid, card_id=card.card_id, quantity=quantity, level=level,
                         source="pack"))  # fmt: skip
    db.commit()


def setup(db: Session, catalogue: list[Card], coins: int = 1000, training: int = 0):
    who = me()
    pid = fund(db, who, coins)
    row = db.get(PlayerProgress, pid)
    row.state = row.state | {"training": training, "starter": True}
    db.commit()
    return who, pid, catalogue[0]


def post(client: TestClient, who, card: Card, what: str, **body):
    return client.post(f"/ultimate/cards/{card.card_id}/{what}", headers=who, json=body)


def test_R233_extra_copies_become_training_points_by_rarity(client, db, catalogue) -> None:
    who, pid, card = setup(db, catalogue)
    own(db, pid, card, quantity=3)
    per = t.TRAINING_POINTS[t.RARITIES.index(card.rarity)]
    r = post(client, who, card, "convert")
    assert r.json() == {"gained": 2 * per, "training": 2 * per}
    assert post(client, who, card, "convert").json()["gained"] == 0  # nothing left to convert
    assert db.get(CardInventory, (pid, card.card_id)).quantity == 1  # the first copy stays


def test_R233_an_upgrade_costs_points_and_coins_and_keeps_the_stored_rating(
    client, db, catalogue
) -> None:
    who, pid, card = setup(db, catalogue, coins=1000, training=500)
    own(db, pid, card)
    stored = card.overall_rating
    r = post(client, who, card, "upgrade", to_level=1)
    assert r.status_code == 200, r.text
    assert r.json()["training"] == 500 - t.UPGRADE_POINTS[0]
    assert r.json()["coins"] == 1000 - t.UPGRADE_COINS[0] == ledger_sum(db, pid)
    db.expire_all()
    assert db.get(Card, card.card_id).overall_rating == stored
    assert db.get(Card, card.card_id).rating_source == "custom"
    book = client.post("/ultimate/collection", headers=who).json()["cards"]
    mine = next(c for c in book if c["card_id"] == card.card_id)
    assert mine["level"] == 1 and mine["shown"] == min(99, stored + 1) and mine["rating"] == stored


def test_R233_levels_are_capped_and_a_repeat_is_refused(client, db, catalogue) -> None:
    who, pid, card = setup(db, catalogue, coins=5000, training=5000)
    own(db, pid, card)
    assert post(client, who, card, "upgrade", to_level=1).status_code == 200
    assert post(client, who, card, "upgrade", to_level=1).status_code == 409  # a replay
    assert post(client, who, card, "upgrade", to_level=3).status_code == 409  # skipping
    for n in (2, 3):
        assert post(client, who, card, "upgrade", to_level=n).status_code == 200
    assert post(client, who, card, "upgrade", to_level=4).status_code == 409
    assert db.get(CardInventory, (pid, card.card_id)).level == 3
    assert upgrades.shown(98, 3) == 99 == upgrades.shown(99, 3)


def test_R233_not_enough_points_or_coins_or_not_owned(client, db, catalogue) -> None:
    who, pid, card = setup(db, catalogue, coins=1000, training=39)
    own(db, pid, card)
    assert post(client, who, card, "upgrade", to_level=1).status_code == 402
    other = catalogue[1]
    assert post(client, who, other, "upgrade", to_level=1).status_code == 404
    assert post(client, who, other, "convert").status_code == 404
    who2, pid2, card2 = setup(db, catalogue, coins=49, training=500)
    own(db, pid2, card2)
    assert post(client, who2, card2, "upgrade", to_level=1).status_code == 402
    assert ledger_sum(db, pid2) == 49


def test_R234_level_goals_pay_coins_once(client, db, catalogue) -> None:
    who, pid, _ = setup(db, catalogue, coins=0)
    for c in catalogue[:2]:
        own(db, pid, c, level=3)  # six levels: one goal of five
    first = client.post("/ultimate/collection", headers=who).json()
    assert first["rewards"]["coins"] == t.GOAL_LEVEL_COINS
    again = client.post("/ultimate/collection", headers=who).json()
    assert again["rewards"]["coins"] == 0 and again["coins"] == t.GOAL_LEVEL_COINS
    assert ledger_sum(db, pid) == t.GOAL_LEVEL_COINS


def test_R234_every_25_different_cards_pay_one_unopened_pack_once(client, db, catalogue) -> None:
    who, pid, _ = setup(db, catalogue, coins=0)
    for c in catalogue[: t.GOAL_UNIQUE]:
        own(db, pid, c)
    got = client.post("/ultimate/collection", headers=who).json()
    assert got["rewards"]["packs"] == ["goal-unique-1"] and got["copies"] == t.GOAL_UNIQUE
    assert client.post("/ultimate/collection", headers=who).json()["rewards"]["packs"] == []
    waiting = client.get("/packs", headers=who).json()["waiting"]
    assert [w["id"] for w in waiting] == ["goal-unique-1"]
    opened = client.post("/packs/open/goal-unique-1", headers=who).json()
    size = t.PACKS[t.GOAL_UNIQUE_PACK]["size"]
    assert len(opened["cards"]) == size and db.get(PackOpening, (pid, "goal-unique-1")) is not None
    assert client.post("/packs/open/goal-unique-1", headers=who).json()["replay"]
    assert db.scalar(select(func.sum(CardInventory.quantity))) == t.GOAL_UNIQUE + size
    assert client.post("/packs/open/goal-unique-9", headers=who).status_code == 404


def test_R233_off_by_flag(client, monkeypatch) -> None:
    from app.config import settings

    monkeypatch.setattr(settings, "features", "arcade,ultimate")
    assert post(client, me(), type("C", (), {"card_id": "x"}), "convert").status_code == 404
    got = client.post("/ultimate/collection", headers=me())
    assert got.json()["rewards"] is None and got.json()["coins"] == 0


def test_R233_the_ledger_still_adds_up_after_upgrades(client, db, catalogue) -> None:
    who, pid, card = setup(db, catalogue, coins=1000, training=500)
    own(db, pid, card)
    post(client, who, card, "upgrade", to_level=1)
    rows = db.scalars(select(WalletEntry).where(WalletEntry.progress_id == pid)).all()
    assert {r.reason for r in rows} == {"round", "upgrade"}
    assert sum(r.amount for r in rows) == ledger_sum(db, pid) == 1000 - t.UPGRADE_COINS[0]
