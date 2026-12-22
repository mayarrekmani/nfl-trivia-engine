"""R225, R226: the inventory keeps every card, the starter is granted once, earned cards stay."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session
from test_leaderboard import later, player, target  # noqa: F401
from test_progress import answered, claim, me

from app.config import settings
from app.db.models import Card, CardInventory
from app.engine import tuning as t
from app.nfl import inventory
from catalogue.build import build


@pytest.fixture
def catalogue(db: Session) -> list[Card]:
    for c in build(db.connection()):
        db.add(Card(**{k: v for k, v in c.items() if k != "team"}))
    db.flush()
    return list(db.scalars(select(Card)))


def book(client: TestClient, who: dict[str, str]) -> dict:
    r = client.post("/ultimate/collection", headers=who)
    assert r.status_code == 200, r.text
    return r.json()


def test_R226_starter_is_a_guaranteed_mix_granted_once(client, catalogue) -> None:
    who = me()
    first = book(client, who)
    assert first["unique"] == first["copies"] == sum(n for _, n in t.STARTER)
    assert {c["source"] for c in first["cards"]} == {"starter"}
    assert len({c["position"] for c in first["cards"]}) >= 3
    assert book(client, who) == first  # a second call grants nothing
    assert book(client, me())["cards"] != []  # another player gets their own


def test_R226_an_earned_card_is_kept_and_not_doubled(client, db, later, catalogue) -> None:  # noqa: F811
    who = me()
    cid = answered(client, db, later)
    pid = target(db, cid)
    if not any(c.player_id == pid for c in catalogue):  # the answer needs a catalogue card
        db.add(Card(**{**_clone(catalogue[0]), "card_id": "earned-x", "player_id": pid}))
        db.flush()
    claim(client, cid, who)
    got = book(client, who)
    earned = [c for c in got["cards"] if c["player_id"] == pid]
    assert earned and book(client, who) == got
    assert all(c["quantity"] >= 1 for c in earned)


def _clone(c: Card) -> dict:
    return {k: getattr(c, k) for k in Card.__table__.columns.keys() if k != "created_at"}  # noqa: SIM118


def test_R225_duplicates_add_a_copy_and_keep_the_first_source(db, client, catalogue) -> None:
    who = me()
    book(client, who)
    from app.db.models import PlayerProgress

    row = db.scalars(select(PlayerProgress).where(PlayerProgress.id == who["x-player"])).one()
    mine = db.scalars(select(CardInventory).where(CardInventory.progress_id == row.id)).first()
    inventory.grant(db, row.id, [mine.card_id], "earned")
    db.flush()
    db.refresh(mine)
    assert mine.quantity == 2 and mine.source == "starter"
    cards = book(client, who)
    assert cards["copies"] == cards["unique"] + 1


def test_R225_cards_follow_a_sign_up(client, catalogue) -> None:
    anon = me()
    before = book(client, anon)
    web = player(client, "Keeper")
    assert web.post("/progress/import", json={"player": anon["x-player"]}).status_code == 200
    after = book(web, {})
    assert after["cards"] == before["cards"]  # no second starter, nothing lost


def test_R225_off_by_flag(client, monkeypatch) -> None:
    monkeypatch.setattr(settings, "features", "arcade")
    assert client.post("/ultimate/collection", headers=me()).status_code == 404
