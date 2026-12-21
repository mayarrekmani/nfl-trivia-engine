import pytest
from fastapi.testclient import TestClient
from helpers import dump
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import settings
from app.db.models import Question
from app.nfl import eligibility as el
from app.nfl import milestones


def start(client: TestClient, **body: object) -> dict:
    r = client.post("/challenges/start", json=body)
    assert r.status_code == 201, r.text
    return r.json()


@pytest.mark.parametrize("difficulty", ["easy", "medium", "hard", "expert"])
def test_R119_every_milestone_has_an_answer(
    client: TestClient, db: Session, difficulty: str
) -> None:
    for _ in range(5):
        ch = start(client, difficulty=difficulty)
        assert ch["eligible_count"] >= 1 and str(f"{ch['threshold']:,}") in ch["prompt"]
        assert '"player_id"' not in dump(ch)
        rules = db.get_one(Question, ch["challenge_id"]).payload["rules"]
        assert len(el.eligible(db, rules)) == ch["eligible_count"]


def test_R119_one_season_counts_not_the_career(client: TestClient, db: Session) -> None:
    ch = start(client)
    rules = db.get_one(Question, ch["challenge_id"]).payload["rules"]
    rows = db.execute(
        text(
            f"SELECT player_id, MAX(v), SUM(v) FROM (SELECT player_id, season, "
            f"SUM({rules['category']}) AS v FROM player_season_stats WHERE season_type = 'REG' "
            "AND season <= :c GROUP BY player_id, season) x GROUP BY player_id"
        ),
        {"c": rules["season_range"][1]},
    ).all()
    best = {p: m for p, m, _ in rows}
    pid, value = el.eligible(db, rules, limit=1)[0]
    assert float(best[pid]) == value >= rules["threshold"]
    # enough over a career, never in one season
    groups = dict(db.execute(text("SELECT player_id, position_group FROM players")).all())
    short = next(
        p
        for p, m, total in rows
        if m < rules["threshold"] <= total and groups[p] in rules["positions"]
    )
    body = {"challenge_id": ch["challenge_id"], "player_id": short}
    assert client.post("/game/validate", json=body).json()["result"] == "incorrect"
    body["player_id"] = pid
    out = client.post("/game/validate", json=body).json()
    assert out["result"] == "correct" and out["round_over"] and out["value"] == value


def test_R119_thresholds_nobody_reached_are_never_asked(client, monkeypatch) -> None:
    monkeypatch.setattr(milestones, "MILESTONES", {"rushing_yards": (10**6,) * 4})
    assert client.post("/challenges/start", json={}).status_code == 409


def test_R119_off_by_flag(client, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "features", "")
    assert client.post("/challenges/start", json={}).status_code == 404
