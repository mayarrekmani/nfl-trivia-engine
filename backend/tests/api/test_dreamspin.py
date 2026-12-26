import itertools
import random

import pytest
from fastapi.testclient import TestClient
from helpers import dump
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.db.models import Player, Question
from app.nfl import dreamspin, wheel
from app.nfl import dreamteam as dt
from app.nfl.data import info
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
    monkeypatch.setattr(wheel, "THEMES", {"Any": sorted(words)})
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


@pytest.mark.parametrize("pack", dreamspin.PACKS)
def test_R327_no_spin_of_any_pack_is_impossible(db: Session, pack: str) -> None:
    """500 spins per pack, drafts played out: the landed wedge always has a player to pick."""
    rng = random.Random(pack)
    cutoff = info(db).cutoff
    rows = dt.roster(db, cutoff)
    spins = 0
    while spins < 500:
        picks: dict[str, str] = {}
        spent: list[str] = []
        level = rng.choice(("easy", "medium", "hard"))
        while len(picks) < len(dt.SLOTS) and spins < 500:
            open_slots = [s for s in dt.SLOTS if s not in picks]
            used = set(picks.values())
            c, face = dreamspin.spin(db, pack, open_slots, used, spent, level)
            spins += 1
            assert c["type"] in wheel.PACKS[pack]
            assert 8 <= len(face["wedges"]) <= 12
            assert face["wedges"][face["landed"]]["full"] == c["label"]
            found = dt.among(rows, c["type"], c["value"])
            fits = [
                (s, p.player_id)
                for s in open_slots
                for p in found.values()
                if p.group in dt.SLOTS[s] and p.player_id not in used
            ]
            assert fits, c
            slot, player = rng.choice(fits)
            picks[slot] = player
            spent.append(f"{c['type']}:{c['value']}")


def test_R326_every_wedge_has_a_short_label_and_a_full_one(db: Session) -> None:
    rows = dt.roster(db, info(db).cutoff)
    for kind in wheel.PACKS["mixed"]:
        for value in wheel.values(db, kind, rows):
            w = wheel.wedge(db, kind, value)
            assert 0 < len(w["label"]) <= 12 and w["full"] and w["tag"], (kind, value, w)


def test_R652_double_spin_fixes_the_slot_and_both_rules_hold(
    client: TestClient, db: Session
) -> None:
    ch = start(client, pack="team", double=True)
    spun = []
    while ch["constraint"]:
        slot, c = ch["slot"], ch["constraint"]
        assert slot not in ch["picks"]
        assert ch["slot_wheel"]["wedges"][ch["slot_wheel"]["landed"]]["label"] == slot
        eligible = dt.pool(db, c, c["cutoff"])
        used = {p["player_id"] for p in ch["picks"].values()}
        mine = next(
            p for p in eligible.values() if p.group in dt.SLOTS[slot] and p.player_id not in used
        )
        body = {"challenge_id": ch["challenge_id"], "player_id": mine.player_id}
        other = next(s for s in dt.SLOTS if s != slot)
        refused = client.post("/dreamteam/spin/pick", json=body | {"slot": other})
        assert refused.status_code == 409
        spun.append(slot)
        ch = client.post("/dreamteam/spin/pick", json=body | {"slot": slot}).json()
        assert ch["ok"], ch
    assert sorted(spun) == sorted(dt.SLOTS)
    r = client.post("/dreamteam/finish", json={"challenge_id": ch["challenge_id"]}).json()
    assert 0 < r["percent"] <= 100
    history = db.get_one(Question, ch["challenge_id"]).payload["spin"]["history"]
    fits = {h["slot"]: h["constraint"] for h in history}
    for row in r["optimal"]:
        c = fits[row["slot"]]
        assert row["name"] in {
            p.name for p in dt.pool(db, c, c["cutoff"]).values() if p.group in dt.SLOTS[row["slot"]]
        }


def test_R652_respinning_turns_both_wheels_and_todays_draft_has_one(client: TestClient) -> None:
    ch = start(client, double=True)
    again = client.post("/dreamteam/spin/respin", json={"challenge_id": ch["challenge_id"]}).json()
    assert again["double"] and again["slot"] and again["slot_wheel"]
    today = start(client, daily=True, double=True)
    assert not today["double"] and today["slot"] is None


def test_R652_the_fixed_slot_best_is_the_true_maximum() -> None:
    rng = random.Random(7)
    for _ in range(30):
        people = [dt.Candidate(f"p{i}", f"P{i}", "WR", rng.randint(1, 99), 2020) for i in range(6)]
        spins = [
            (slot, {p.player_id: p for p in rng.sample(people, 4)})
            for slot in ("WR1", "WR2", "FLEX")
        ]
        brute = max(
            a.value + b.value + c.value
            for a, b, c in itertools.product(*(pool.values() for _, pool in spins))
            if len({a.player_id, b.player_id, c.player_id}) == 3
        )
        got = dreamspin.best_fixed(spins)
        assert sum(c.value for _, c in got) == brute
        assert [s for s, _ in got] == ["WR1", "WR2", "FLEX"]


def test_R650_picks_carry_a_picture_and_the_players_card(client: TestClient, db: Session) -> None:
    ch = start(client)
    ch = pick(client, db, ch)
    (got,) = ch["picks"].values()
    head = db.get_one(Player, got["player_id"]).headshot_url
    assert got["picture"] == head or got["credit"]
    assert set(got) >= {"picture", "credit", "credit_url", "card_id"}


def test_R1032_R1033_one_request_decides_a_possible_pair_and_reading_again_keeps_it(
    client: TestClient, db: Session
) -> None:
    for _ in range(15):
        ch = start(client, pack="mixed", double=True)
        eligible = dt.pool(db, ch["constraint"], ch["constraint"]["cutoff"])
        assert any(p.group in dt.SLOTS[ch["slot"]] for p in eligible.values())
    body = {"challenge_id": ch["challenge_id"]}
    for _ in range(2):
        again = client.post("/dreamteam/spin/state", json=body).json()
        same = ("slot", "constraint", "wheel", "slot_wheel")
        assert [again[k] for k in same] == [ch[k] for k in same]
