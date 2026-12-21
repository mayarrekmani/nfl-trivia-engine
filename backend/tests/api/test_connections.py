import random

import pytest
from fastapi.testclient import TestClient
from helpers import dump
from sqlalchemy.orm import Session

from app.config import settings
from app.db.models import Question
from app.nfl import connections


def start(client: TestClient, **body: object) -> dict:
    r = client.post("/connections/start", json=body)
    assert r.status_code == 201, r.text
    return r.json()


def pick(client: TestClient, ch: dict, label: str) -> dict:
    body = {"challenge_id": ch["challenge_id"], "answer": label}
    return client.post("/game/validate", json=body).json()


@pytest.mark.parametrize("difficulty", ["easy", "medium", "hard", "expert"])
def test_R118_exactly_one_option_is_true_of_all_four(db: Session, difficulty: str) -> None:
    ctx_cutoff = 2023
    for seed in range(8):
        got = connections.build(db, ctx_cutoff, difficulty, random.Random(seed))
        assert len(got["players"]) == 4 and len(set(got["options"])) == 4
        keys = connections.memberships(db, ctx_cutoff, got["ids"])
        true_for_all = set.intersection(*(keys[i] for i in got["ids"]))
        labels = connections.labels(db, {k for held in keys.values() for k in held})
        right = [o for o in got["options"] if o in {labels[k] for k in true_for_all}]
        assert right == [got["connection"]]


def test_R118_one_guess_then_the_answer(client: TestClient, db: Session) -> None:
    ch = start(client)
    assert len(ch["players"]) == 4 and len(ch["options"]) == 4 and ch["attempts_left"] == 1
    assert '"connection"' not in dump(ch) and '"player_id"' not in dump(ch)
    answer = db.get_one(Question, ch["challenge_id"]).payload["connection"]
    wrong = next(o for o in ch["options"] if o != answer)
    out = pick(client, ch, wrong)
    assert out["result"] == "incorrect" and out["round_over"]
    assert out["reveal"]["connection"] == answer
    again = start(client, session_id=ch["session_id"])
    answer = db.get_one(Question, again["challenge_id"]).payload["connection"]
    assert pick(client, again, answer)["result"] == "correct"


def test_R118_the_daily_one_is_the_same_for_everyone_and_played_once(client: TestClient) -> None:
    a, b = start(client, daily=True), start(client, daily=True)
    assert a["options"] == b["options"] and a["players"] == b["players"]
    pick(client, a, a["options"][0])
    r = client.post("/connections/start", json={"session_id": a["session_id"], "daily": True})
    assert r.status_code == 409


def test_R118_off_by_flag(client, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "features", "")
    assert client.post("/connections/start", json={}).status_code == 404
