"""R600: a round belongs to whoever started it, signed in or anonymous."""

import uuid

import pytest
from fastapi.testclient import TestClient
from test_leaderboard import player

from app.accounts import service

PHOTO = {"mode": "player_identification"}


def browser() -> dict[str, str]:
    return {"x-player": str(uuid.uuid4())}


def start(web: TestClient, **kw) -> dict:
    r = web.post("/game/generate", json=PHOTO, **kw)
    assert r.status_code == 201, r.text
    return r.json()


def calls(web: TestClient, round_: dict, **kw) -> list[int]:
    ids = {"challenge_id": round_["challenge_id"]}
    return [
        web.post("/game/validate", json=ids | {"answer": "Nobody"}, **kw).status_code,
        web.post("/game/reveal", json=ids, **kw).status_code,
        web.post("/game/next", json={"session_id": round_["session_id"]}, **kw).status_code,
        web.get(f"/game/session/{round_['session_id']}", **kw).status_code,
        web.post("/progress/claim", json=ids, **({"headers": browser()} | kw)).status_code,
    ]


def test_R600_another_anonymous_browser_is_refused(client: TestClient) -> None:
    mine = browser()
    round_ = start(client, headers=mine)
    assert calls(client, round_, headers=browser()) == [404] * 5
    assert calls(client, round_, headers={})[:4] == [404] * 4
    ok = client.post("/game/reveal", json={"challenge_id": round_["challenge_id"]}, headers=mine)
    assert ok.status_code == 200


def test_R600_an_accounts_round_is_refused_to_strangers(client: TestClient) -> None:
    mine, other = player(client, "owner_one"), player(client, "owner_two")
    round_ = start(mine)
    assert calls(other, round_) == [404] * 5
    assert calls(client, round_, headers=browser()) == [404] * 5
    ids = {"challenge_id": round_["challenge_id"]}
    assert mine.post("/game/reveal", json=ids).status_code == 200


def test_R600_dream_team_and_grid_rounds_are_owned(client: TestClient) -> None:
    mine = browser()
    team = client.post("/dreamteam/start", json={"constraint": "team"}, headers=mine).json()
    ids = {"challenge_id": team["challenge_id"]}
    assert client.post("/dreamteam/finish", json=ids, headers=browser()).status_code == 404
    q = {"challenge_id": team["challenge_id"], "slot": "QB", "q": "abc"}
    assert client.get("/dreamteam/search", params=q, headers=browser()).status_code == 404
    assert client.get("/dreamteam/search", params=q, headers=mine).status_code == 200


def test_R600_before_the_migration_anonymous_play_still_works(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(service, "_players", lambda db: False)
    round_ = start(client, headers=browser())
    ids = {"challenge_id": round_["challenge_id"]}
    assert client.post("/game/reveal", json=ids, headers=browser()).status_code == 200
