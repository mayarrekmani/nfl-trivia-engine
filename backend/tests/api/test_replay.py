"""R924: in every mode a finished answer cannot be sent again, and sent scores count for nothing."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from test_dreamspin import pick as spin_pick
from test_forgery import FORGED
from test_grid import fits, guess

from app.db.models import Question


@pytest.mark.parametrize(
    "path, body",
    [
        ("/game/generate", {"mode": "player_identification"}),
        ("/game/generate", {"mode": "statistical_roulette"}),
        ("/detective/start", {}),
        ("/connections/start", {}),
        ("/endless/next", {}),
    ],
)
def test_R924_a_finished_round_takes_no_second_answer(
    client: TestClient, path: str, body: dict
) -> None:
    got = client.post(path, json=body).json()
    ch = got.get("challenge") or got
    ids = {"challenge_id": ch["challenge_id"]}
    assert client.post("/game/reveal", json=ids).status_code == 200
    late = client.post("/game/validate", json=ids | {"answer": "Anyone"} | FORGED)
    assert late.status_code == 409


def test_R924_a_grid_square_and_a_finished_grid_are_final(client: TestClient, db: Session) -> None:
    ch = client.post("/grid/start", json={}).json()
    (row, col), players = next(iter(fits(db, ch).items()))
    first = guess(client, ch, row, col, players[0])
    body = {"challenge_id": ch["challenge_id"], "row": row, "col": col, "player_id": players[1]}
    again = client.post("/grid/guess", json=body | FORGED).json()
    assert again["result"] == "rejected" and again["stats"] == first["stats"]
    ids = {"challenge_id": ch["challenge_id"]}
    done = client.post("/grid/finish", json=ids | FORGED).json()
    assert done["over"] and done["stats"]["score"] == first["stats"]["score"]
    other = body | {"row": (row + 1) % 3}
    assert client.post("/grid/guess", json=other).status_code == 409


def test_R924_a_finished_draft_keeps_its_score(client: TestClient, db: Session) -> None:
    ch = client.post("/dreamteam/spin/start", json={"pack": "team"}).json()
    while ch["constraint"]:
        ch = spin_pick(client, db, ch)
    ids = {"challenge_id": ch["challenge_id"]}
    first = client.post("/dreamteam/finish", json=ids).json()
    assert client.post("/dreamteam/finish", json=ids | FORGED).json() == first
    again = ids | {"slot": "QB", "answer": "Anyone"}
    assert client.post("/dreamteam/spin/pick", json=again).status_code == 409
    assert db.get_one(Question, ch["challenge_id"]).revealed_at is not None
