"""R620: the next round is made while the result is read, and stays unseen until asked for."""

from datetime import timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Question
from app.engine import clock
from app.nfl import eligibility as el

ROULETTE = {"mode": "statistical_roulette", "difficulty": "medium"}
STARTS = [
    ("/game/generate", {"mode": "player_identification", "difficulty": "medium"}),
    ("/game/generate", ROULETTE),
    ("/detective/start", {"difficulty": "medium"}),
    ("/connections/start", {"difficulty": "medium"}),
]


def post(client: TestClient, path: str, body: dict[str, Any], code: int = 201) -> Any:
    r = client.post(path, json=body)
    assert r.status_code == code, r.text
    return r.json() if code == 201 else r.content


def rounds_of(db: Session, session_id: str) -> list[Question]:
    db.expire_all()
    q = select(Question).where(Question.session_id == session_id).order_by(Question.created_at)
    return list(db.scalars(q))


def reveal(client: TestClient, ch: dict[str, Any]) -> None:
    r = client.post("/game/reveal", json={"challenge_id": ch["challenge_id"]})
    assert r.status_code == 200, r.text


@pytest.mark.parametrize(("path", "body"), STARTS)
def test_R620_the_prepared_round_is_the_one_handed_out(
    client: TestClient, db: Session, path: str, body: dict[str, Any]
) -> None:
    first = post(client, path, body)
    reveal(client, first)
    again = body | {"session_id": first["session_id"]}
    for _ in range(2):  # asking twice prepares only one
        assert post(client, path, again | {"ahead": True}, 204) == b""
    made = rounds_of(db, first["session_id"])
    assert len(made) == 2
    history = client.get(f"/game/session/{first['session_id']}").json()["history"]
    assert [h["challenge_id"] for h in history] == [first["challenge_id"]]

    asked = clock.now()
    second = post(client, path, again)
    assert second["challenge_id"] == str(made[1].id)
    assert rounds_of(db, first["session_id"])[1].started_at >= asked  # the clock starts now


def test_R620_preparing_never_ends_the_round_in_play(client: TestClient, db: Session) -> None:
    ch = post(client, "/game/generate", ROULETTE)
    post(client, "/game/generate", ROULETTE | {"session_id": ch["session_id"], "ahead": True}, 204)
    [q] = rounds_of(db, ch["session_id"])
    assert q.revealed_at is None


def test_R620_an_unseen_round_dropped_costs_no_streak(client: TestClient, db: Session) -> None:
    ch = post(client, "/game/generate", ROULETTE)
    sid = {"session_id": ch["session_id"]}
    q = db.get_one(Question, ch["challenge_id"])
    body = {"challenge_id": ch["challenge_id"], "player_id": answer_of(db, q)}
    assert client.post("/game/validate", json=body).json()["stats"]["streak"] == 1

    post(client, "/game/generate", ROULETTE | sid | {"ahead": True}, 204)
    other = post(client, "/game/generate", ROULETTE | sid | {"difficulty": "easy"})
    assert other["difficulty"] == "easy"
    assert client.get(f"/game/session/{ch['session_id']}").json()["stats"]["streak"] == 1


def test_R620_a_round_prepared_days_ago_still_counts_as_new(
    client: TestClient, db: Session
) -> None:
    ch = post(client, "/game/generate", ROULETTE)
    reveal(client, ch)
    again = ROULETTE | {"session_id": ch["session_id"]}
    post(client, "/game/generate", again | {"ahead": True}, 204)
    q = rounds_of(db, ch["session_id"])[1]
    q.created_at -= timedelta(days=2)  # the result stayed open that long
    q.started_at = q.created_at
    db.commit()
    asked = clock.now()
    post(client, "/game/generate", again)
    assert rounds_of(db, ch["session_id"])[1].created_at >= asked


def answer_of(db: Session, q: Question) -> str:
    return el.eligible(db, q.payload["rules"], limit=1)[0][0]
