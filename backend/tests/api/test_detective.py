import pytest
from fastapi.testclient import TestClient
from helpers import dump
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.config import settings
from app.db.models import Player, Question
from app.nfl.detective import BANDS, KINDS

MULTIPLIER = {"easy": 1.0, "medium": 1.5, "hard": 2.0, "expert": 3.0}


def start(client: TestClient, **body: object) -> dict:
    r = client.post("/detective/start", json={"difficulty": "easy"} | body)
    assert r.status_code == 201, r.text
    return r.json()


def target(db: Session, challenge_id: str) -> Player:
    q = db.scalars(select(Question).where(Question.id == challenge_id)).one()
    return db.get_one(Player, q.payload["target_player_id"])


def clue(client: TestClient, ch: dict) -> dict:
    r = client.post("/detective/clue", json={"challenge_id": ch["challenge_id"]})
    assert r.status_code == 200, r.text
    return r.json()


@pytest.mark.usefixtures("no_difficulty")
def test_R47_clues_come_one_at_a_time_in_order(client: TestClient, db: Session) -> None:
    ch = start(client)
    who = target(db, ch["challenge_id"])
    bodies = [ch]
    assert [c["kind"] for c in ch["clues"]] == list(KINDS[:1])
    assert ch["headshot_url"] is None
    for n in range(2, len(KINDS) + 1):
        out = clue(client, ch)
        bodies.append(out)
        assert [c["kind"] for c in out["clues"]] == list(KINDS[:n])
    for b in bodies:
        assert who.player_id not in dump(b)
        assert who.display_name not in dump(b)
    for b in bodies[:-1]:  # the photo is the last clue only
        assert who.headshot_url not in dump(b)
    assert bodies[-1]["clues"][-1]["image"] == who.headshot_url
    again = client.post("/detective/clue", json={"challenge_id": ch["challenge_id"]})
    assert again.status_code == 409


@pytest.mark.parametrize(("extra", "wrong"), [(0, 0), (2, 1), (5, 4)])
def test_R48_score_falls_with_clues_and_wrong_guesses(
    client: TestClient, db: Session, extra: int, wrong: int
) -> None:
    ch = start(client, difficulty="hard")
    who = target(db, ch["challenge_id"])
    for _ in range(extra):
        clue(client, ch)
    others = db.scalars(select(Player).where(Player.player_id != who.player_id).limit(wrong))
    for p in others:
        client.post(
            "/game/validate", json={"challenge_id": ch["challenge_id"], "player_id": p.player_id}
        )
    r = client.post(
        "/game/validate",
        json={"challenge_id": ch["challenge_id"], "player_id": who.player_id},
    ).json()
    assert r["result"] == "correct"
    assert r["points"] == round(max(10, 100 - 15 * extra - 10 * wrong) * MULTIPLIER["hard"])
    assert r["reveal"]["player"]["player_id"] == who.player_id


def test_R47_no_clue_after_the_round_ends(client: TestClient) -> None:
    ch = start(client)
    client.post("/game/reveal", json={"challenge_id": ch["challenge_id"]})
    r = client.post("/detective/clue", json={"challenge_id": ch["challenge_id"]})
    assert r.status_code == 409


def test_R49_only_complete_players_and_tiers_do_not_overlap(
    client: TestClient, db: Session
) -> None:
    for tier in MULTIPLIER:
        ch = start(client, difficulty=tier)
        who = target(db, ch["challenge_id"])
        assert who.headshot_url
    bands = sorted(BANDS.values())
    assert all(a[1] <= b[0] for a, b in zip(bands, bands[1:], strict=False))


def test_R47_detective_sessions_stay_in_their_mode(client: TestClient) -> None:
    ch = start(client)
    assert client.get(f"/game/session/{ch['session_id']}").status_code == 200
    r = client.post("/game/next", json={"session_id": ch["session_id"]})
    assert r.status_code == 422


def test_R42_detective_off_is_404(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "features", "")
    assert client.post("/detective/start", json={}).status_code == 404


@pytest.mark.parametrize("difficulty", ["easy", "medium", "hard"])
def test_R301_the_photo_address_arrives_only_with_the_photo_clue(
    client: TestClient, db: Session, difficulty: str
) -> None:
    ch = start(client, difficulty=difficulty)
    who = target(db, ch["challenge_id"])
    body = ch
    for _ in range(len(KINDS) - 1):
        said = dump(body)
        assert "http" not in said and who.player_id not in said
        assert who.display_name not in said
        body = clue(client, ch)
    assert body["clues"][-1]["kind"] == "photo"
    image = body["clues"][-1]["image"]
    assert image == who.headshot_url and who.player_id not in image
    assert who.display_name.split()[-1].lower() not in image.lower()


def test_R314_easy_has_as_many_clues_as_medium(client: TestClient) -> None:
    total = {}
    for level in ("easy", "medium"):
        ch = client.post("/detective/start", json={"difficulty": level}).json()
        body = {"challenge_id": ch["challenge_id"]}
        total[level] = client.post("/detective/clue", json=body).json()["total"]
    assert total["easy"] >= total["medium"] > 1


@pytest.mark.usefixtures("no_difficulty")
def test_R801_a_missing_jersey_number_is_never_a_clue(client: TestClient, db: Session) -> None:
    """The source stores 0 for a missing number; 0 was not legal before 2023."""
    db.execute(text("UPDATE player_bio SET jersey_number = 0"))
    db.execute(text("UPDATE players SET last_season = 2019"))
    db.commit()
    assert client.post("/detective/start", json={"difficulty": "easy"}).status_code != 201
