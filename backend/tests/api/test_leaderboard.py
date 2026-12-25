from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session
from test_grid import fits
from test_grid import guess as square

from app.accounts import service
from app.db.models import Question, SessionOwner, UserAnswer
from app.engine import clock
from app.main import app

PASSWORD = "correct horse battery"


@pytest.fixture(autouse=True)
def forget_failures() -> None:
    service._fails.clear()


def player(client: TestClient, name: str) -> TestClient:
    web = TestClient(app, base_url="https://testserver")
    body = {"username": name, "password": PASSWORD}
    r = web.post("/account/signup", json=body, headers={"x-requested-with": "nfl-trivia"})
    assert r.status_code == 201, r.text
    web.headers["x-csrf-token"] = r.json()["csrf"]
    return web


@pytest.fixture
def later(monkeypatch: pytest.MonkeyPatch):
    """Lets time pass, as it does while a person reads a question."""
    offset, real = [timedelta()], clock.now
    monkeypatch.setattr(clock, "now", lambda: real() + offset[0])

    def wait(seconds: float = 5) -> None:
        offset[0] += timedelta(seconds=seconds)

    return wait


def target(db: Session, challenge_id: str) -> str:
    return db.get_one(Question, challenge_id).payload["target_player_id"]


def win(web: TestClient, db: Session, wait=None) -> int:
    # a repeated question adds nothing to a board, and the small league can draw one twice
    seen = web.__dict__.setdefault("seen", set())
    ch = web.post("/game/generate", json={"mode": "player_identification"}).json()
    while target(db, ch["challenge_id"]) in seen:
        ch = web.post("/game/generate", json={"mode": "player_identification"}).json()
    seen.add(target(db, ch["challenge_id"]))
    if wait:
        wait()
    body = {"challenge_id": ch["challenge_id"], "player_id": target(db, ch["challenge_id"])}
    r = web.post("/game/validate", json=body).json()
    assert r["result"] == "correct"
    return r["points"]


def board(web: TestClient, mode: str = "player_identification", period: str = "all") -> dict:
    return web.get(f"/boards?mode={mode}&period={period}").json()


def test_R65_scores_are_ranked_and_your_row_is_marked(
    client: TestClient, db: Session, later
) -> None:
    ann, bob = player(client, "Ann_A"), player(client, "Bob_B")
    a = win(ann, db, later)
    b = win(bob, db, later) + win(bob, db, later)
    got = board(ann)
    assert got["entries"] == [
        {"rank": 1, "username": "Bob_B", "score": b},
        {"rank": 2, "username": "Ann_A", "score": a},
    ]
    assert got["you"] == {"rank": 2, "username": "Ann_A", "score": a}
    assert board(client)["you"] is None
    assert board(ann, period="daily")["entries"] == got["entries"]
    assert board(ann, "grid")["entries"] == []
    assert ann.get("/account/me").json()["standings"] == [
        {"mode": "player_identification", "rank": 2, "score": a}
    ]


def test_R65_the_daily_tab_drops_earlier_days(client: TestClient, db: Session, later) -> None:
    ann = player(client, "Ann_A")
    win(ann, db, later)
    later(3 * 86400)
    assert board(ann, period="daily")["entries"] == []
    assert len(board(ann)["entries"]) == 1


def test_R65_instant_answers_and_anonymous_play_do_not_count(
    client: TestClient, db: Session, later
) -> None:
    ann = player(client, "Ann_A")
    win(ann, db)  # faster than anyone can read
    win(client, db, later)
    assert board(ann)["entries"] == []


def test_R65_a_client_cannot_send_or_replay_a_score(client: TestClient, db: Session, later) -> None:
    ann = player(client, "Ann_A")
    ch = ann.post("/game/generate", json={"mode": "player_identification"}).json()
    later()
    body = {
        "challenge_id": ch["challenge_id"],
        "player_id": target(db, ch["challenge_id"]),
        "points": 999_999,
        "score": 999_999,
    }
    r = ann.post("/game/validate", json=body)
    points = r.json().get("points") if r.status_code == 200 else None
    assert points != 999_999
    for _ in range(3):
        assert ann.post("/game/validate", json=body).status_code in (409, 422)
    got = board(ann)["entries"]
    assert not got or got[0]["score"] == points


def test_R65_one_daily_result_per_account_on_every_device(
    client: TestClient, db: Session, later
) -> None:
    ann = player(client, "Ann_A")
    first = ann.post("/daily/run", json={}).json()["challenge"]
    other = TestClient(app, base_url="https://testserver")
    head = {"x-requested-with": "nfl-trivia"}
    body = {"username": "Ann_A", "password": PASSWORD}
    other.headers["x-csrf-token"] = other.post("/account/login", json=body, headers=head).json()[
        "csrf"
    ]
    again = other.post("/daily/run", json={}).json()["challenge"]
    assert again["challenge_id"] == first["challenge_id"]
    later()
    answer = {
        "challenge_id": first["challenge_id"],
        "player_id": target(db, first["challenge_id"]),
    }
    points = ann.post("/game/validate", json=answer).json()["points"]
    assert other.post("/daily/run", json={}).json()["step"] == 2  # not dealt again
    state = other.post("/daily/state", json={}).json()
    assert state["run"]["correct"] == 1 and state["run"]["score"] == points
    assert state["streak"] == 1
    assert board(ann, "daily", "daily")["entries"] == [
        {"rank": 1, "username": "Ann_A", "score": points}
    ]


def test_R65_one_daily_grid_per_account_and_it_keeps_a_streak(
    client: TestClient, db: Session
) -> None:
    ann = player(client, "Ann_A")
    first = ann.post("/grid/start", json={"daily": True}).json()
    again = ann.post("/grid/start", json={"daily": True}).json()
    assert again["challenge_id"] == first["challenge_id"]
    ann.post("/grid/finish", json={"challenge_id": first["challenge_id"]})
    assert ann.post("/daily/state", json={}).json()["streak"] == 0  # given up (R303)
    assert db.scalars(select(SessionOwner)).one()
    assert db.scalar(select(UserAnswer.id)) is None

    bob = player(client, "Bob_B")
    ch = bob.post("/grid/start", json={"daily": True}).json()
    used: set[str] = set()
    for (row, col), ids in sorted(fits(db, ch).items(), key=lambda x: len(x[1])):
        pid = next(i for i in ids if i not in used)
        used.add(pid)
        square(bob, ch, row, col, pid)
    assert bob.post("/daily/state", json={}).json()["streak"] == 1


def test_R65_an_account_session_takes_no_rounds_without_its_token(
    client: TestClient, db: Session
) -> None:
    ann = player(client, "Ann_A")
    free = ann.post("/grid/start", json={}).json()
    round_ = ann.post("/game/generate", json={"mode": "player_identification"}).json()
    del ann.headers["x-csrf-token"]  # as a forger or cheat would send it: now anonymous
    for path, body in (
        ("/grid/start", {"daily": True, "session_id": free["session_id"]}),
        ("/daily/run", {"session_id": round_["session_id"]}),
        ("/game/generate", {"session_id": round_["session_id"]}),
        ("/game/next", {"session_id": round_["session_id"]}),
    ):
        assert ann.post(path, json=body).status_code == 404, path


def test_R65_the_same_question_again_adds_nothing(client: TestClient, db: Session, later) -> None:
    ann = player(client, "Ann_A")

    def play(body: dict) -> tuple[dict, str]:
        ch = ann.post("/game/generate", json=body).json()
        later()
        q = db.get_one(Question, ch["challenge_id"])
        return ch, q.payload["target_player_id"]

    ch, pid = play({"mode": "player_identification"})
    ann.post("/game/validate", json={"challenge_id": ch["challenge_id"], "player_id": pid})
    before = board(ann)["you"]["score"]
    again, _ = play({"session_id": ch["session_id"]})
    q = db.get_one(Question, again["challenge_id"])
    q.payload = q.payload | {"target_player_id": pid}  # the draw happens to repeat
    db.flush()
    r = ann.post("/game/validate", json={"challenge_id": again["challenge_id"], "player_id": pid})
    assert r.json()["result"] == "correct" and board(ann)["you"]["score"] == before


def test_R852_your_rank_comes_with_the_neighbours(client, db, later) -> None:
    webs = [player(client, f"near_{i}") for i in range(4)]
    for i, web in enumerate(webs):
        for _ in range(i + 1):  # each one answers one more than the last
            win(web, db, later)
    params = {"mode": "player_identification", "period": "all"}
    got = webs[1].get("/boards", params=params).json()
    names = [r["username"] for r in got["around"]]
    assert names == ["near_2", "near_1", "near_0"] and got["you"]["username"] == "near_1"
    assert "around" not in client.get("/boards", params=params).json()
