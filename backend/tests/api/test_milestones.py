import pytest
from fastapi.testclient import TestClient
from helpers import dump
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import settings
from app.db.models import Question
from app.nfl import eligibility as el


@pytest.fixture(autouse=True)
def every_roulette_round_is_a_milestone(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "milestone_chance", 1.0)


def start(client: TestClient, **body: object) -> dict:
    r = client.post("/game/generate", json={"mode": "statistical_roulette", **body})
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


def test_R621_milestones_are_roulette_rounds(client: TestClient) -> None:
    ch = start(client)
    assert ch["mode"] == "milestone" and ch["threshold"]
    detail = client.get(f"/game/session/{ch['session_id']}").json()
    assert detail["settings"]["mode"] == "statistical_roulette"


@pytest.mark.parametrize(
    "body",
    [{"round_type": "timed"}, {"include_postseason": True}, {"season_range": [2015, 2020]}],
)
def test_R621_a_chosen_setup_stays_a_plain_roulette_round(client: TestClient, body: dict) -> None:
    assert start(client, **body)["mode"] == "statistical_roulette"


def test_R621_off_by_flag(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "features", "")
    assert start(client)["mode"] == "statistical_roulette"


def test_R621_the_old_endpoint_is_gone(client: TestClient) -> None:
    assert client.post("/challenges/start", json={}).status_code == 404


def test_R621_a_surprise_milestone_never_gets_a_timer(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "surprise_chance", 1.0)
    ch = start(client)
    assert ch["surprise"] == "double" and ch["ends_at"] is None


def test_R23_a_session_is_not_asked_the_same_milestone_twice(client: TestClient) -> None:
    ch = start(client)
    seen = [(ch["stat_category"], ch["threshold"])]
    for _ in range(8):
        ch = start(client, session_id=ch["session_id"])
        seen.append((ch["stat_category"], ch["threshold"]))
    assert len(set(seen)) == len(seen)
