import itertools
import random

import pytest
from fastapi.testclient import TestClient
from helpers import dump
from sqlalchemy.orm import Session

from app.nfl import dreamteam as dt
from app.nfl import wheel


def start(client: TestClient, constraint: str = "all_time", **body: object) -> dict:
    r = client.post("/dreamteam/start", json={"constraint": constraint} | body)
    assert r.status_code == 201, r.text
    return r.json()


def put(client: TestClient, ch: dict, slot: str, p: dt.Candidate) -> dict:
    r = client.post(
        "/dreamteam/pick",
        json={"challenge_id": ch["challenge_id"], "slot": slot, "player_id": p.player_id},
    )
    assert r.status_code == 200, r.text
    return r.json()


def eligible(db: Session, ch: dict) -> dict[str, dt.Candidate]:
    return dt.pool(db, ch["constraint"], ch["constraint"]["cutoff"])


def test_R50_wrong_position_and_repeats_are_rejected(client: TestClient, db: Session) -> None:
    ch = start(client)
    assert [x["slot"] for x in ch["slots"]] == list(dt.SLOTS)
    by_group = {p.group: p for p in eligible(db, ch).values()}
    assert put(client, ch, "QB", by_group["WR"]) == {
        "ok": False, "reason": "QB needs a quarterback.", "picks": {},
    }  # fmt: skip
    assert put(client, ch, "WR1", by_group["WR"])["ok"]
    again = put(client, ch, "FLEX", by_group["WR"])
    assert not again["ok"] and "already" in again["reason"]


@pytest.mark.parametrize("kind", ["team", "decade", "college", "all_time"])
def test_R51_every_slot_can_be_filled(client: TestClient, db: Session, kind: str) -> None:
    r = client.post("/dreamteam/start", json={"constraint": kind})
    if r.status_code == 409:  # the small test league may have no college that fills eight slots
        assert kind == "college"
        return
    players = eligible(db, r.json())
    for slot, n in dt.MINIMUM.items():
        assert sum(p.group in dt.SLOTS[slot] for p in players.values()) >= n, slot


def test_R51_theme_matches_whole_words_only(
    client: TestClient, db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    words = (
        "stroud okafor brandt castellan eriksen fontaine garrity ibarra montalvo prescott "
        "rousseau sandoval whitlock xiong"
    ).split()
    monkeypatch.setitem(wheel.THEMES, "Test", words)
    ch = start(client, "theme", theme="Test")
    names = [p.name for p in eligible(db, ch).values()]
    assert names and all(set(n.lower().replace(".", "").split()) & set(words) for n in names)
    assert not any("Stroudmann" in n for n in names)


def test_R52_optimal_equals_brute_force_with_flex() -> None:
    rng = random.Random(5)
    for _ in range(30):
        players = {
            f"{g}{i}": dt.Candidate(f"{g}{i}", f"{g}{i}", g, rng.randint(1, 99), 2020)
            for g, n in {"QB": 2, "RB": 3, "WR": 3, "TE": 2, "DL": 2}.items()
            for i in range(n)
        }
        options = [[p for p in players.values() if p.group in g] for g in dt.SLOTS.values()]
        brute = max(
            sum(p.value for p in combo)
            for combo in itertools.product(*options)
            if len({p.player_id for p in combo}) == len(combo)
        )
        assert sum(p.value for p in dt.optimal(players).values()) == brute


def test_R52_R53_result_only_at_the_end(client: TestClient, db: Session) -> None:
    ch = start(client)
    players = eligible(db, ch)
    best = dt.optimal(players)
    assert not any(k in dump(ch) for k in ("optimal", 'value": 1', "share"))
    for slot, p in best.items():
        out = put(client, ch, slot, p)
        assert out["ok"] and set(out) == {"ok", "reason", "picks"}
    done = client.post("/dreamteam/finish", json={"challenge_id": ch["challenge_id"]}).json()
    assert done["percent"] == 100 and done["points"] == 100
    assert [r["share"] for r in done["lineup"] if r["slot"] == "QB"] == [100]
    again = client.post("/dreamteam/finish", json={"challenge_id": ch["challenge_id"]}).json()
    assert again == done
    # the best lineup is now known and the rule can be replayed, so it adds no score
    assert client.get(f"/game/session/{ch['session_id']}").json()["stats"]["score"] == 0
    late = client.post(
        "/dreamteam/pick",
        json={"challenge_id": ch["challenge_id"], "slot": "QB", "answer": "x"},
    )
    assert late.status_code == 409
    hist = client.get(f"/game/session/{ch['session_id']}").json()["history"]
    assert len(hist[0]["answers"]) == 8


def test_R50_search_returns_only_eligible_players(client: TestClient, db: Session) -> None:
    ch = start(client, "team")
    ok = eligible(db, ch)
    hits = client.get(
        "/dreamteam/search",
        params={"challenge_id": ch["challenge_id"], "slot": "FLEX", "q": "Mar"},
    ).json()
    assert all(h["player_id"] in ok and h["position"] in ("RB", "WR", "TE") for h in hits)


@pytest.mark.parametrize("path", ["/game/validate", "/game/reveal"])
def test_R53_shared_game_endpoints_refuse_a_lineup(client: TestClient, path: str) -> None:
    ch = start(client)
    r = client.post(path, json={"challenge_id": ch["challenge_id"], "answer": "x"})
    assert r.status_code == 422
