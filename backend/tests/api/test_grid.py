import random

import pytest
from fastapi.testclient import TestClient
from helpers import dump
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Player, Question
from app.nfl import grid as g


def start(client: TestClient, **body: object) -> dict:
    r = client.post("/grid/start", json=body)
    assert r.status_code == 201, r.text
    return r.json()


def fits(db: Session, ch: dict) -> dict[tuple[int, int], list[str]]:
    grid = (
        db.scalars(select(Question).where(Question.id == ch["challenge_id"])).one().payload["grid"]
    )
    member = g.memberships(db, grid["cutoff"])
    return {
        (r, c): sorted(p for p, k in member.items() if g.keys_of(grid, r, c) <= k)
        for r in range(3)
        for c in range(3)
    }


def guess(client: TestClient, ch: dict, row: int, col: int, pid: str) -> dict:
    r = client.post(
        "/grid/guess",
        json={"challenge_id": ch["challenge_id"], "row": row, "col": col, "player_id": pid},
    )
    assert r.status_code == 200, r.text
    return r.json()


def test_R54_every_cell_has_the_minimum(db: Session) -> None:
    for seed in range(25):
        grid = g.build(db, 2023, random.Random(seed))
        member = g.memberships(db, 2023)
        labels = [c["label"] for c in grid["rows"] + grid["cols"]]
        assert len(set(labels)) == 6
        for r in range(3):
            for c in range(3):
                n = sum(g.keys_of(grid, r, c) <= k for k in member.values())
                assert n == grid["counts"][r][c] >= g.MIN_CELL
    assert g.build(db, 2023, random.Random(7)) == g.build(db, 2023, random.Random(7))


def test_R55_guesses_rarity_and_one_use(client: TestClient, db: Session) -> None:
    ch = start(client)
    assert "examples" not in dump([c for c in ch["cells"] if c["examples"]])
    assert all(c["eligible"] is None and c["player_id"] is None for c in ch["cells"])
    cells = fits(db, ch)
    pid = cells[0, 0][0]
    out = guess(client, ch, 0, 0, pid)
    n = len(cells[0, 0])
    assert out["result"] == "correct" and out["guesses_left"] == 8
    assert out["stats"]["score"] == g.points(n)
    other = next(k for k in cells if k != (0, 0) and pid in cells[k]) if any(
        pid in v for k, v in cells.items() if k != (0, 0)
    ) else (1, 1)  # fmt: skip
    again = guess(client, ch, *other, pid)
    assert again["result"] == "rejected" and again["guesses_left"] == 8
    everyone = set(g.memberships(db, ch["cutoff"]))
    wrong = sorted(everyone - set(cells[2, 2]))
    misses = [w for w in wrong if w != pid][:8]
    first = guess(client, ch, 2, 2, misses[0])
    assert guess(client, ch, 2, 2, misses[0])["guesses_left"] == first["guesses_left"]  # resent
    for p in misses[1:]:
        out = guess(client, ch, 2, 2, p)
    assert out["over"] and out["guesses_left"] == 0
    empty = [c for c in out["cells"] if not c["player_id"]]
    assert empty and all(c["examples"] and c["eligible"] for c in empty)
    r = client.post(
        "/grid/guess", json={"challenge_id": ch["challenge_id"], "row": 1, "col": 1, "answer": "x"}
    )
    assert r.status_code == 409


def test_R55_rarer_is_worth_more() -> None:
    assert g.points(3) == 100 and g.points(12) == 50 and g.points(5000) == 10


@pytest.mark.parametrize("path", ["/game/validate", "/game/reveal"])
def test_R55_shared_endpoints_refuse_a_grid(client: TestClient, path: str) -> None:
    ch = start(client)
    r = client.post(path, json={"challenge_id": ch["challenge_id"], "answer": "x"})
    assert r.status_code == 422


def test_R662_headers_say_their_crest_and_R661_a_filled_cell_has_a_picture(
    client: TestClient, db: Session
) -> None:
    body = client.post("/grid/start", json={}).json()
    for h in body["rows"] + body["cols"]:
        assert h["value"] and (bool(h["color"]) == (h["kind"] == "college") or h["kind"] == "team")
    assert all(c["picture"] is None for c in body["cells"])
    grid = db.get_one(Question, body["challenge_id"]).payload["grid"]
    want = g.keys_of(grid, 0, 0)
    pid = next(p for p, keys in g.memberships(db, grid["cutoff"]).items() if want <= keys)
    guess = {"challenge_id": body["challenge_id"], "row": 0, "col": 0, "player_id": pid}
    cell = client.post("/grid/guess", json=guess).json()["cells"][0]
    head = db.get_one(Player, pid).headshot_url
    assert cell["player_id"] == pid and (cell["picture"] == head or cell["credit"])
