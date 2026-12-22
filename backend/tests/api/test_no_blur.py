"""R328: a photo is shown as it is; there is no degraded or progressive copy."""

from fastapi.testclient import TestClient

from app.config import FEATURES, IN_ALL


def test_R328_a_progressive_request_gets_the_plain_photo(client: TestClient) -> None:
    body = {"mode": "player_identification", "difficulty": "easy", "progressive": True}
    r = client.post("/game/generate", json=body)
    assert r.status_code == 201
    assert r.json()["headshot_url"].startswith("https://")
    assert client.get(f"/game/photo/{r.json()['challenge_id']}").status_code == 404
    assert "progressive" not in FEATURES
    assert "arcade" not in IN_ALL  # "all" still means only what needed no new tables
