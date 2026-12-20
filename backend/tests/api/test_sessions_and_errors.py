"""R33, R19, R36 and the error codes."""

import uuid

import pytest
from factories import CUTOFF
from fastapi.testclient import TestClient
from helpers import generate, post, reveal, validate
from oracle import League

UNKNOWN = str(uuid.UUID(int=12345))


def test_R33_create_session_defaults(client: TestClient) -> None:
    r = client.post("/game/session", json={"mode": "statistical_roulette"})
    assert r.status_code == 201
    body = r.json()
    s = body["settings"]
    assert s["difficulty"] == "medium"
    assert s["round_type"] == "single"
    assert s["include_postseason"] is False
    assert s["randomize_team"] is True
    assert s["season_range"] == [1999, CUTOFF]
    assert body["stats"]["score"] == 0
    uuid.UUID(body["session_id"])


def test_R33_timed_default_limit_is_60(client: TestClient) -> None:
    body = post(client, "/game/session", mode="statistical_roulette", round_type="timed")
    assert body["settings"]["time_limit_seconds"] == 60


def test_R33_get_session_returns_settings_stats_history(client: TestClient) -> None:
    sid = post(client, "/game/session", mode="random_generator", difficulty="easy")["session_id"]
    body = client.get(f"/game/session/{sid}").json()
    assert body["settings"]["mode"] == "random_generator"
    assert body["settings"]["difficulty"] == "easy"
    assert body["stats"]["attempts"] == 0
    assert body["history"] == []


def test_R19_history_lists_finished_round_only(client: TestClient) -> None:
    sid = post(client, "/game/session", mode="statistical_roulette")["session_id"]
    ch = post(client, "/game/next", session_id=sid)
    open_hist = client.get(f"/game/session/{sid}").json()["history"]
    assert [h["status"] for h in open_hist] == ["open"]
    assert ch["challenge_id"] in str(open_hist)
    assert "eligible" not in str(open_hist) and "accepted" not in str(open_hist)  # R37
    reveal(client, ch["challenge_id"])
    hist = client.get(f"/game/session/{sid}").json()["history"]
    assert len(hist) == 1 and ch["challenge_id"] in str(hist)


def test_R19_next_ends_the_open_round(client: TestClient) -> None:
    sid = post(client, "/game/session", mode="statistical_roulette", round_type="unlimited")[
        "session_id"
    ]
    first = post(client, "/game/next", session_id=sid)
    second = post(client, "/game/next", session_id=sid)
    assert first["challenge_id"] != second["challenge_id"]
    assert first["session_id"] == second["session_id"] == sid
    hist = client.get(f"/game/session/{sid}").json()["history"]
    assert first["challenge_id"] in str(hist)
    # the ended round is closed to answers but can still be revealed, identically
    r = client.post("/game/validate", json={"challenge_id": first["challenge_id"], "answer": "x"})
    assert r.status_code == 409
    assert reveal(client, first["challenge_id"])["eligible_count"] == first["eligible_count"]


def test_R33_identification_unlimited_becomes_single(client: TestClient) -> None:
    body = post(client, "/game/session", mode="player_identification", round_type="unlimited")
    assert body["settings"]["round_type"] == "single"
    ch = generate(client, mode="player_identification", round_type="unlimited")
    assert ch["round_type"] == "single"


def test_R33_generate_without_session_creates_one(client: TestClient) -> None:
    ch = generate(client, mode="statistical_roulette", difficulty="easy")
    assert (
        client.get(f"/game/session/{ch['session_id']}").json()["settings"]["difficulty"] == "easy"
    )


def test_R34_generate_overrides_are_applied_to_given_session(client: TestClient) -> None:
    sid = post(client, "/game/session", mode="statistical_roulette", difficulty="easy")[
        "session_id"
    ]
    ch = generate(client, session_id=sid, difficulty="expert", mode="statistical_roulette")
    assert ch["session_id"] == sid and ch["difficulty"] == "expert"


def test_R36_leaderboard_leaves_out_sessions_without_points(client: TestClient) -> None:
    ch = generate(client, mode="statistical_roulette", difficulty="easy")
    res = validate(client, ch["challenge_id"], answer="Nobody Real")
    assert res["stats"]["score"] == 0
    assert all(r["score"] > 0 for r in client.get("/leaderboard", params={"limit": 100}).json())


def test_R36_leaderboard_orders_by_score_and_limits(client: TestClient, league: League) -> None:
    scores = []
    for _ in range(3):
        ch = generate(
            client, mode="statistical_roulette", difficulty="easy", round_type="unlimited"
        )
        for pid in list(league.eligible(ch))[: len(scores) + 1]:
            r = post(
                client, "/game/validate", expect=200, challenge_id=ch["challenge_id"], player_id=pid
            )
        scores.append(r["stats"]["score"])
    rows = client.get("/leaderboard", params={"limit": 2}).json()
    assert len(rows) == 2
    got = [r["score"] for r in rows]
    assert got == sorted(got, reverse=True) == sorted(scores, reverse=True)[:2]
    assert all("player" not in r and "name" not in r for r in rows)  # anonymous
    assert client.get("/leaderboard", params={"limit": 0}).status_code == 422


@pytest.mark.parametrize(
    "path",
    [
        f"/game/session/{UNKNOWN}",
    ],
)
def test_R33_unknown_session_is_404(client: TestClient, path: str) -> None:
    r = client.get(path)
    assert r.status_code == 404 and "detail" in r.json()


def test_R34_unknown_ids_are_404(client: TestClient) -> None:
    for path, body in [
        ("/game/next", {"session_id": UNKNOWN}),
        ("/game/generate", {"session_id": UNKNOWN, "mode": "statistical_roulette"}),
        ("/game/validate", {"challenge_id": UNKNOWN, "answer": "x"}),
        ("/game/reveal", {"challenge_id": UNKNOWN}),
    ]:
        r = client.post(path, json=body)
        assert r.status_code == 404, path
        assert "detail" in r.json()


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"mode": "nope"},
        {"mode": "statistical_roulette", "difficulty": "insane"},
        {"mode": "statistical_roulette", "round_type": "forever"},
        {"mode": "statistical_roulette", "round_type": "timed", "time_limit_seconds": 14},
        {"mode": "statistical_roulette", "round_type": "timed", "time_limit_seconds": 301},
        {"mode": "statistical_roulette", "season_range": [1998, 2010]},
        {"mode": "statistical_roulette", "season_range": [2020, 2010]},
        {"mode": "statistical_roulette", "season_range": [2000, 2099]},
        {"mode": "statistical_roulette", "season_range": [2000]},
        {"mode": "player_identification", "player_status": "ghost"},
        {"mode": "statistical_roulette", "include_postseason": "maybe"},
    ],
)
def test_R33_invalid_settings_are_422(client: TestClient, body: dict[str, object]) -> None:
    r = client.post("/game/session", json=body)
    assert r.status_code == 422
    assert "detail" in r.json()
    assert client.post("/game/generate", json=body).status_code == 422


def test_R35_validate_needs_exactly_an_answer_or_a_player(client: TestClient) -> None:
    ch = generate(client, mode="statistical_roulette", round_type="unlimited")
    assert (
        client.post("/game/validate", json={"challenge_id": ch["challenge_id"]}).status_code == 422
    )
    assert client.post("/game/validate", json={"answer": "x"}).status_code == 422
    assert client.post("/game/reveal", json={}).status_code == 422
