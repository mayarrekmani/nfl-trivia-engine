import random
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session
from test_leaderboard import PASSWORD, later, player, target  # noqa: F401

from app.config import settings
from app.db.models import PlayerProgress, XpAward
from app.engine import surprise, tuning


def me() -> dict[str, str]:
    return {"x-player": str(uuid.uuid4())}


def answered(web: TestClient, db: Session, wait=None, right: bool = True) -> str:
    ch = web.post("/game/generate", json={"mode": "player_identification"}).json()
    cid = ch["challenge_id"]
    if wait:
        wait()
    answer = {"player_id": target(db, cid)} if right else {"answer": "Nobody Atall"}
    web.post("/game/validate", json={"challenge_id": cid, **answer})
    return cid


def claim(web: TestClient, cid: str, who: dict[str, str] | None = None, **extra: int) -> dict:
    r = web.post("/progress/claim", json={"challenge_id": cid, **extra}, headers=who or {})
    assert r.status_code == 200, r.text
    return r.json()


def test_R100_xp_comes_from_the_stored_round_and_is_paid_once(client, db, later) -> None:  # noqa: F811
    who = me()
    cid = answered(client, db, later)
    first = claim(client, cid, who, xp=999999)
    assert 100 <= first["xp"] <= 300 and first["level_up"]
    assert claim(client, cid, who)["xp"] == 0  # replay
    assert claim(client, cid, me())["xp"] == 0  # someone else
    got = client.get("/progress", headers=who).json()
    assert got["xp"] == first["xp"] and got["modes"]["player_identification"]["rounds"] == 1


def test_R100_an_open_or_unknown_round_earns_nothing(client, db) -> None:
    cid = client.post("/game/generate", json={"mode": "player_identification"}).json()[
        "challenge_id"
    ]
    r = client.post("/progress/claim", json={"challenge_id": cid}, headers=me())
    assert r.status_code == 409
    r = client.post("/progress/claim", json={"challenge_id": str(uuid.uuid4())}, headers=me())
    assert r.status_code == 404
    assert db.scalars(select(XpAward)).all() == []


def test_R102_a_bot_speed_answer_earns_nothing(client, db) -> None:
    assert claim(client, answered(client, db), me())["xp"] == 0


def test_R102_daily_caps_stop_grinding(client, db, later, monkeypatch) -> None:  # noqa: F811
    monkeypatch.setattr(tuning, "MODE_DAILY_CAP", 120)
    who = me()
    total = sum(claim(client, answered(client, db, later), who)["xp"] for _ in range(3))
    assert total == 120


def test_R105_an_account_imports_once_and_imports_stay_off_the_boards(
    client,
    db,
    later,  # noqa: F811
) -> None:
    anon = me()
    earned = claim(client, answered(client, db, later), anon)["xp"]
    web = player(client, "Importer")
    r = web.post("/progress/import", json={"player": anon["x-player"]})
    assert r.status_code == 200 and r.json()["xp"] == earned and r.json()["imported"]
    assert web.post("/progress/import", json={"player": anon["x-player"]}).status_code == 409
    assert (
        player(client, "Second")
        .post("/progress/import", json={"player": anon["x-player"]})
        .status_code
        == 409
    )
    board = web.get("/boards?mode=player_identification&period=all").json()
    assert board["entries"] == []
    # an account's row cannot be read or written by its id alone
    row = db.scalar(select(PlayerProgress).where(PlayerProgress.account_id.is_not(None)))
    assert client.get("/progress", headers={"x-player": str(row.id)}).json()["xp"] == 0
    assert web.post("/account/delete", json={"password": PASSWORD}).status_code == 204
    assert db.get(PlayerProgress, row.id) is None


def test_R100_off_by_flag(client, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "features", "")
    assert client.get("/progress", headers=me()).status_code == 404


def test_R110_a_surprise_round_comes_once_and_doubles_xp(client, db, later, monkeypatch) -> None:  # noqa: F811
    monkeypatch.setattr(settings, "surprise_chance", 1.0)
    monkeypatch.setattr(tuning, "SURPRISES", ("double",))
    first = client.post("/game/generate", json={"mode": "player_identification"}).json()
    assert first["surprise"] == "double"
    cid = first["challenge_id"]
    later()
    client.post("/game/validate", json={"challenge_id": cid, "player_id": target(db, cid)})
    who = me()
    again = client.post(
        "/game/generate",
        json={"mode": "player_identification", "session_id": first["session_id"]},
    ).json()
    assert again["surprise"] is None
    assert claim(client, cid, who)["xp"] == 300  # medium, doubled
    third = client.post(
        "/game/generate",
        json={"mode": "player_identification", "session_id": first["session_id"]},
    ).json()
    assert third["surprise"] == "double"  # R318: a session is not limited to one


def test_R318_surprises_come_at_the_documented_rate() -> None:
    rng, p = random.Random(1), surprise.chance(0.08)
    last, seen = False, 0
    for _ in range(200_000):
        last = not last and rng.random() < p
        seen += last
    assert abs(seen / 200_000 - 0.08) < 0.003
    assert surprise.chance(0) == 0


@pytest.mark.parametrize("path", ["/detective/start", "/challenges/start"])
def test_R318_every_guessing_mode_can_be_a_surprise(client, monkeypatch, path) -> None:
    monkeypatch.setattr(settings, "surprise_chance", 1.0)
    assert client.post(path, json={}).json()["surprise"] == "double"
