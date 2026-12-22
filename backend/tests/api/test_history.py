"""R316: the session history names players, never ids."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from test_leaderboard import target

from app.db.models import Player


def test_R316_history_shows_names(client: TestClient, db: Session) -> None:
    ch = client.post("/game/generate", json={"mode": "player_identification"}).json()
    pid = target(db, ch["challenge_id"])
    client.post("/game/validate", json={"challenge_id": ch["challenge_id"], "player_id": pid})
    rounds = client.get(f"/game/session/{ch['session_id']}").json()["history"]
    assert rounds[0]["answers"][0]["submitted"] == db.get_one(Player, pid).display_name
