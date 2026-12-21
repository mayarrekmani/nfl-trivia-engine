from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from test_dreamspin import pick, start
from test_leaderboard import later  # noqa: F401
from test_progress import claim, me


def test_R120_the_hall_lists_your_best_lineups(client: TestClient, db: Session, later) -> None:  # noqa: F811
    who = me()
    assert client.get("/progress/lineups", headers=who).json() == []
    ch = start(client)
    later()
    while ch["constraint"]:
        ch = pick(client, db, ch)
    client.post("/dreamteam/finish", json={"challenge_id": ch["challenge_id"]})
    claim(client, ch["challenge_id"], who)
    [best] = client.get("/progress/lineups", headers=who).json()
    assert 0 < best["percent"] <= 100 and best["grade"] and len(best["players"]) == 8
    assert client.get("/progress/lineups", headers=me()).json() == []
