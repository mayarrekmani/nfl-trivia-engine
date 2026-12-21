import itertools

import pytest
from fastapi.testclient import TestClient
from helpers import dump
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.db.models import Player, Question
from app.nfl import dreamspin
from app.nfl import dreamteam as dt
from app.nfl.names import normalize, strip_suffix


def start(client: TestClient, **body: object) -> dict:
    r = client.post("/dreamteam/spin/start", json=body)
    assert r.status_code == 201, r.text
    return r.json()


def pick(client: TestClient, db: Session, ch: dict) -> dict:
    """Takes the first eligible player for the first open slot the constraint can fill."""
    c = db.get_one(Question, ch["challenge_id"]).payload["constraint"]
    used = {p["player_id"] for p in ch["picks"].values()}
    for slot in dt.SLOTS:
        if slot in ch["picks"]:
            continue
        for p in dt.pool(db, c, c["cutoff"]).values():
            if p.group in dt.SLOTS[slot] and p.player_id not in used:
                body = {"challenge_id": ch["challenge_id"], "slot": slot, "player_id": p.player_id}
                out = client.post("/dreamteam/spin/pick", json=body).json()
                assert out["ok"] and 0 <= out["share"] <= 100, out
                return out
    raise AssertionError(f"impossible constraint {c}")


def test_R111_eight_spins_fill_eight_slots_and_are_scored(client: TestClient, db: Session) -> None:
    ch = start(client, pack="team")
    seen = []
    while ch["constraint"]:
        seen.append(ch["constraint"]["value"])
        ch = pick(client, db, ch)
    assert len(seen) == 8 == len(set(seen)) == len(ch["picks"])
    r = client.post("/dreamteam/finish", json={"challenge_id": ch["challenge_id"]}).json()
    assert 0 < r["percent"] <= 100 and r["grade"] == dreamspin.grade(r["percent"])
    assert [x["slot"] for x in r["optimal"]] == list(dt.SLOTS)
    assert len({x["name"] for x in r["optimal"]}) == 8


def test_R111_two_respins_and_no_answers_in_the_state(client: TestClient) -> None:
    ch = start(client)
    body = {"challenge_id": ch["challenge_id"]}
    for left in (1, 0):
        again = client.post("/dreamteam/spin/respin", json=body).json()
        assert again["respins"] == left
        assert again["constraint"]["value"] != ch["constraint"]["value"]
        ch = again
    assert client.post("/dreamteam/spin/respin", json=body).status_code == 409
    assert "player_id" not in dump(ch)


def test_R111_a_wrong_player_is_refused_and_a_filled_slot_stays(
    client: TestClient, db: Session
) -> None:
    ch = start(client)
    body = {"challenge_id": ch["challenge_id"], "slot": "QB", "answer": "Nobody Atall"}
    r = client.post("/dreamteam/spin/pick", json=body).json()
    assert not r["ok"] and r["constraint"] == ch["constraint"]
    ch = pick(client, db, ch)
    body["slot"] = next(iter(ch["picks"]))
    assert client.post("/dreamteam/spin/pick", json=body).status_code == 409


def test_R112_todays_draft_spins_the_same_for_everyone(client: TestClient) -> None:
    a, b = start(client, daily=True), start(client, daily=True)
    assert a["daily"] and a["constraint"] == b["constraint"]


def test_R112_best_is_the_true_maximum() -> None:
    def c(i: int, group: str, value: float) -> dt.Candidate:
        return dt.Candidate(f"p{i}", f"P{i}", group, value, 2020)

    star, other, back = c(1, "WR", 100), c(2, "WR", 90), c(3, "RB", 10)
    pools = [{"p1": star, "p3": back}, {"p1": star, "p2": other}]
    got = dreamspin.best(pools)
    brute = max(
        a.value + b.value
        for a, b in itertools.product(pools[0].values(), pools[1].values())
        if a.player_id != b.player_id
    )
    assert sum(p.value for _, p in got) == brute == 190


def test_R111_off_by_flag(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "features", "dreamteam")
    assert client.post("/dreamteam/spin/start", json={}).status_code == 404


@pytest.mark.parametrize("pack", ["decade", "theme"])
def test_R111_a_small_pack_still_fills_every_slot(
    client: TestClient, db: Session, monkeypatch: pytest.MonkeyPatch, pack: str
) -> None:
    # one theme matching everyone: the small league cannot fill a real one
    words = {
        w
        for n in db.scalars(select(Player.display_name))
        for w in strip_suffix(normalize(n)).split()
    }
    monkeypatch.setattr(dt, "THEMES", {"Any": sorted(words)})
    ch = start(client, pack=pack)
    while ch["constraint"]:
        ch = pick(client, db, ch)
    r = client.post("/dreamteam/finish", json={"challenge_id": ch["challenge_id"]}).json()
    assert len(ch["picks"]) == 8 and 0 < r["percent"] <= 100


def test_R112_repeated_constraints_still_give_the_true_maximum() -> None:
    players = [
        dt.Candidate(f"p{i}", f"P{i}", g, v, 2020)
        for i, (g, v) in enumerate([("WR", 90), ("WR", 80), ("RB", 70), ("QB", 60), ("WR", 50)])
    ]
    a = {p.player_id: p for p in players[:4]}
    b = {p.player_id: p for p in players[1:]}
    pools = [a, a, b]
    brute = max(
        x.value + y.value + z.value
        for x, y, z in itertools.product(*(p.values() for p in pools))
        if len({x.player_id, y.player_id, z.player_id}) == 3
    )
    assert sum(p.value for _, p in dreamspin.best(pools)) == brute == 240
