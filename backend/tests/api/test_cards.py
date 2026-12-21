import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from test_leaderboard import later, player, target  # noqa: F401
from test_progress import answered, claim, me

from app.config import settings
from app.nfl import cards


def test_R117_a_named_player_becomes_one_card(client: TestClient, db: Session, later) -> None:  # noqa: F811
    who = me()
    assert client.get("/cards", headers=who).json()["cards"] == []
    cid = answered(client, db, later)
    got = claim(client, cid, who)["cards"]
    assert [c["player_id"] for c in got] == [target(db, cid)]
    assert got[0]["tier"] in cards.TIERS and got[0]["team"] and got[0]["stats"]
    book = client.get("/cards", headers=who).json()
    assert [c["player_id"] for c in book["cards"]] == [target(db, cid)]
    mine = next(p for p in book["positions"] if p["key"] == got[0]["position"])
    assert mine["owned"] == 1 <= mine["total"]
    assert sum(t["owned"] for t in book["teams"]) >= 1
    assert client.get("/cards", headers=me()).json()["cards"] == []


def test_R117_a_miss_earns_no_card(client: TestClient, db: Session, later) -> None:  # noqa: F811
    who = me()
    cid = answered(client, db, later, right=False)
    client.post("/game/reveal", json={"challenge_id": cid})
    assert claim(client, cid, who)["cards"] == []


def test_R117_harder_players_are_rarer() -> None:
    assert [cards.tier(p) for p in (1.0, 0.9, 0.6, 0.3, 0.1)] == list(cards.TIERS)


def test_R117_cards_follow_a_sign_up(client: TestClient, db: Session, later) -> None:  # noqa: F811
    anon = me()
    claim(client, answered(client, db, later), anon)
    web = player(client, "Collector")
    assert web.post("/progress/import", json={"player": anon["x-player"]}).status_code == 200
    assert len(web.get("/cards").json()["cards"]) == 1


def test_R117_off_by_flag(client, db: Session, later, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    monkeypatch.setattr(settings, "features", "arcade")
    assert client.get("/cards", headers=me()).status_code == 404
    assert claim(client, answered(client, db, later), me())["cards"] == []
