import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from test_leaderboard import later  # noqa: F401
from test_progress import answered, claim, me

from app.config import settings


def test_R115_R116_a_claim_earns_achievements_and_moves_quests(
    client: TestClient,
    db: Session,
    later,  # noqa: F811
) -> None:  # noqa: F811
    who = me()
    got = claim(client, answered(client, db, later), who)
    assert "First down" in got["achievements"]
    assert len(got["progress"]["quests"]) == 4
    case = client.get("/quests/trophies", headers=who).json()
    assert len(case) >= 40
    first = next(a for a in case if a["title"] == "First down")
    assert first["earned"] and first["rarity"] is None  # too few players for a percentage
    hidden = [a for a in case if a["group"] == "secrets" and not a["earned"]]
    assert hidden and all(a["title"] == "Hidden" and a["text"] == "" for a in hidden)


def test_R116_off_by_flag(client, db: Session, later, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    monkeypatch.setattr(settings, "features", "arcade")
    assert client.get("/quests/trophies", headers=me()).status_code == 404
    got = claim(client, answered(client, db, later), me())
    assert got["achievements"] == [] and got["progress"]["quests"] == []
