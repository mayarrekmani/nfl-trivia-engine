"""R329: NFL Roulette (mode random_generator) starts no new rounds; history and progress stay."""

import pytest
from fastapi.testclient import TestClient

from app.engine import quests
from app.nfl import categories

GONE = "random_generator"


@pytest.fixture(autouse=True)
def retired(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(categories, "NFL_ROULETTE", False)


def test_R329_the_server_starts_no_new_roulette_round(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(categories, "NFL_ROULETTE", True)  # a session from before the removal
    sid = client.post("/game/session", json={"mode": GONE}).json()["session_id"]
    monkeypatch.setattr(categories, "NFL_ROULETTE", False)
    for path, body in (
        ("/game/session", {"mode": GONE}),
        ("/game/generate", {"mode": GONE}),
        ("/game/next", {"session_id": sid}),
    ):
        r = client.post(path, json=body)
        assert r.status_code == 422 and r.json()["detail"] == "this mode has been retired"
    assert client.get(f"/game/session/{sid}").status_code == 200  # history stays readable


def test_R329_old_roulette_wins_still_count_toward_the_replacement_achievement() -> None:
    state = {"modes": {GONE: {"correct": 20}, "connections": {"correct": 5}}}
    wheel = quests.FLAT["wheel_25"]
    assert quests.value(state, wheel[3]) == 25
    assert "Roulette" not in " ".join(str(x) for x in (*quests.FLAT.values(), *quests.DAILY[4]))
