import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.db.models import Player, Question
from app.nfl import photo

REAL_FETCH = photo.fetch


def noise() -> bytes:
    img = Image.effect_noise((320, 400), 80).convert("RGB")
    out = io.BytesIO()
    img.save(out, "PNG")
    return out.getvalue()


@pytest.fixture(autouse=True)
def source(monkeypatch: pytest.MonkeyPatch) -> None:
    data = noise()
    monkeypatch.setattr(photo, "fetch", lambda url: data)


def start(client: TestClient) -> dict:
    r = client.post(
        "/game/generate",
        json={"mode": "player_identification", "difficulty": "easy", "progressive": True},
    )
    assert r.status_code == 201, r.text
    return r.json()


def colors(client: TestClient, ch: dict, extra: str = "") -> int:
    r = client.get(ch["headshot_url"] + extra)
    assert r.status_code == 200 and r.headers["content-type"] == "image/jpeg"
    assert r.headers["cache-control"] == "no-store"
    with Image.open(io.BytesIO(r.content)) as img:
        small = img.resize((80, 100), Image.Resampling.NEAREST)
        px = small.load()
        return sum(abs(px[x, 50][0] - px[x + 1, 50][0]) > 12 for x in range(79))


def test_R60_sharper_only_after_a_wrong_guess(client: TestClient, db: Session) -> None:
    ch = start(client)
    pid = (
        db.scalars(select(Question).where(Question.id == ch["challenge_id"]))
        .one()
        .payload["target_player_id"]
    )
    target = db.get_one(Player, pid)
    assert ch["headshot_url"] == f"/game/photo/{ch['challenge_id']}"
    assert target.headshot_url not in str(ch)
    first = colors(client, ch)
    assert colors(client, ch, "?v=9&step=9") == first  # nothing in the address changes it
    wrong = db.scalars(select(Player.player_id).where(Player.player_id != pid).limit(1)).one()
    client.post("/game/validate", json={"challenge_id": ch["challenge_id"], "player_id": wrong})
    assert colors(client, ch) > first
    r = client.post(
        "/game/validate", json={"challenge_id": ch["challenge_id"], "player_id": pid}
    ).json()
    assert r["points"] == 70  # easy, one wrong guess
    assert r["reveal"]["player"]["headshot_url"] == target.headshot_url
    assert client.get(ch["headshot_url"]).status_code == 404


def test_R60_off_without_the_feature(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "features", "")
    ch = start(client)
    assert ch["headshot_url"].startswith("https://")


def test_R60_only_https_sources() -> None:
    with pytest.raises(OSError):
        REAL_FETCH("file:///etc/passwd")


def test_R60_a_timed_round_keeps_the_time_bonus(client: TestClient, db: Session) -> None:
    ch = client.post(
        "/game/generate",
        json={
            "mode": "player_identification",
            "difficulty": "easy",
            "progressive": True,
            "round_type": "timed",
            "time_limit_seconds": 60,
        },
    ).json()
    q = db.get_one(Question, ch["challenge_id"])
    r = client.post(
        "/game/validate",
        json={"challenge_id": ch["challenge_id"], "player_id": q.payload["target_player_id"]},
    ).json()
    assert r["points"] == 150


def test_R60_a_huge_picture_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", 100)
    with pytest.raises(OSError):
        photo.degrade(noise(), 0)


def test_R60_no_redirect_away_from_https() -> None:
    with pytest.raises(OSError):
        photo._HttpsOnly().redirect_request(None, None, 302, "", {}, "http://127.0.0.1/")
