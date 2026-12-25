"""R225, R226, R323, R324: the inventory keeps every card; cards come only from packs."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session
from test_leaderboard import later, player, target  # noqa: F401
from test_progress import answered, claim, me

from app.config import settings
from app.db.models import Card, CardInventory, Question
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


def starter(client: TestClient, who: dict[str, str]) -> dict:
    assert client.post("/packs/open/starter", headers=who).status_code == 200
    return book(client, who)


def test_R226_starter_is_a_free_pack_holding_a_guaranteed_mix_once(client, catalogue) -> None:
    who = me()
    assert book(client, who)["cards"] == []  # nothing is granted silently
    assert [w["id"] for w in client.get("/packs", headers=who).json()["waiting"]] == ["starter"]
    first = starter(client, who)
    assert client.get("/packs", headers=who).json()["waiting"] == []
    assert first["unique"] == first["copies"] == sum(n for _, n in t.STARTER)
    assert {c["source"] for c in first["cards"]} == {"starter"}
    assert len({c["position"] for c in first["cards"]}) >= 3
    again = client.post("/packs/open/starter", headers=who)
    assert again.status_code == 200 and again.json()["replay"]
    same = {"rewards": None}  # the starter may finish a small album page, reported only once
    assert book(client, who) | same == first | same  # a second opening grants nothing
    assert starter(client, me())["cards"] != []  # another player gets their own


def test_R226_an_earned_card_is_kept_and_not_doubled(client, db, later, catalogue) -> None:  # noqa: F811
    who = me()
    cid = answered(client, db, later)
    pid = target(db, cid)
    if not any(c.player_id == pid for c in catalogue):  # the answer needs a catalogue card
        db.add(Card(**{**_clone(catalogue[0]), "card_id": "earned-x", "player_id": pid}))
        db.flush()
    claim(client, cid, who)
    q = db.get_one(Question, cid)
    q.payload = {k: v for k, v in q.payload.items() if k != "no_card"}  # claimed before packs-only
    db.flush()
    got = book(client, who)
    earned = [c for c in got["cards"] if c["player_id"] == pid]
    assert earned and book(client, who) == got
    assert all(c["quantity"] >= 1 for c in earned)


def test_R323_no_reward_path_adds_a_card(client, db, later, catalogue) -> None:  # noqa: F811
    who = me()
    cid = answered(client, db, later)
    pid = target(db, cid)
    if not any(c.player_id == pid for c in catalogue):
        db.add(Card(**{**_clone(catalogue[0]), "card_id": "earned-y", "player_id": pid}))
        db.flush()
    got = claim(client, cid, who)
    assert (
        "cards" not in got
        and got["coins_total"] == got["coins"]  # the level gift waits to be claimed
        and got["pack_price"] == 100
    )
    assert book(client, who)["cards"] == []


def _clone(c: Card) -> dict:
    return {k: getattr(c, k) for k in Card.__table__.columns.keys() if k != "created_at"}  # noqa: SIM118


def test_R225_duplicates_add_a_copy_and_keep_the_first_source(db, client, catalogue) -> None:
    who = me()
    starter(client, who)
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
    before = starter(client, anon)
    web = player(client, "Keeper")
    assert web.post("/progress/import", json={"player": anon["x-player"]}).status_code == 200
    after = book(web, {})
    assert after["cards"] == before["cards"]  # no second starter, nothing lost


def test_R225_off_by_flag(client, monkeypatch) -> None:
    monkeypatch.setattr(settings, "features", "arcade")
    assert client.post("/ultimate/collection", headers=me()).status_code == 404
