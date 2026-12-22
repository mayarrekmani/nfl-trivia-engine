from datetime import UTC, date, datetime, timedelta

from fastapi.testclient import TestClient
from helpers import Clock, dump
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import DailyPuzzle, Question
from app.engine.daily import streak


def start(client: TestClient, index: int, session_id: str | None = None) -> dict:
    r = client.post("/daily/start", json={"index": index, "session_id": session_id})
    assert r.status_code == 201, r.text
    return r.json()


def answer_of(db: Session, ch: dict) -> dict:
    return db.scalars(select(Question).where(Question.id == ch["challenge_id"])).one().payload


def test_R56_everyone_gets_the_same_three_rounds(
    client: TestClient, db: Session, clock: Clock
) -> None:
    clock.t = datetime(2026, 3, 8, 12, tzinfo=UTC)
    a, b = start(client, 0), start(client, 0)
    assert a["session_id"] != b["session_id"] and a["headshot_url"] == b["headshot_url"]
    assert answer_of(db, a)["target_player_id"] == answer_of(db, b)["target_player_id"]
    modes = [start(client, i, a["session_id"])["mode"] for i in range(3)]
    assert modes == ["player_identification", "statistical_roulette", "career_detective"]
    assert len(db.scalars(select(DailyPuzzle)).all()) == 1
    clock.t += timedelta(days=1)
    other = start(client, 0)
    assert len(db.scalars(select(DailyPuzzle)).all()) == 2
    assert client.post("/daily/state", json={}).json()["date"] == "2026-03-09"
    assert other["challenge_id"] != a["challenge_id"]


def test_R56_a_started_round_is_not_dealt_again(client: TestClient) -> None:
    a = start(client, 0)
    assert start(client, 0, a["session_id"])["challenge_id"] == a["challenge_id"]
    client.post("/game/reveal", json={"challenge_id": a["challenge_id"]})
    r = client.post("/daily/start", json={"index": 0, "session_id": a["session_id"]})
    assert r.status_code == 409
    state = client.post("/daily/state", json={"session_id": a["session_id"]}).json()
    assert state["rounds"][0] == {"done": True, "solved": False, "gave_up": True}
    assert client.post("/game/next", json={"session_id": a["session_id"]}).status_code == 422


def test_R56_daily_grid_is_shared(client: TestClient) -> None:
    a = client.post("/grid/start", json={"daily": True}).json()
    b = client.post("/grid/start", json={"daily": True}).json()
    assert (a["rows"], a["cols"]) == (b["rows"], b["cols"])
    again = client.post("/grid/start", json={"daily": True, "session_id": a["session_id"]}).json()
    assert again["challenge_id"] == a["challenge_id"]


def test_R59_share_holds_only_the_result(client: TestClient, db: Session) -> None:
    first = start(client, 0)
    sid = first["session_id"]
    assert client.post("/daily/share", json={"session_id": sid}).status_code == 409
    target = answer_of(db, first)["target_player_id"]
    client.post("/game/validate", json={"challenge_id": first["challenge_id"], "player_id": target})
    for i in (1, 2):
        ch = start(client, i, sid)
        client.post("/game/reveal", json={"challenge_id": ch["challenge_id"]})
    made = client.post("/daily/share", json={"session_id": sid, "score": 99}).json()
    assert (made["score"], made["total"]) == (1, 3)
    got = client.get(f"/share/{made['id']}").json()
    assert set(got) == {"id", "mode", "day", "score", "total"}
    assert target not in dump(got) and sid not in dump(got)
    assert client.get("/share/nope").status_code == 404


def test_R57_streak_counts_consecutive_dates() -> None:
    days = {date(2026, 3, d) for d in (6, 7, 8, 9)}  # across the DST change
    assert streak(days, date(2026, 3, 9)) == 4
    assert streak(days, date(2026, 3, 10)) == 4  # today not played yet
    assert streak(days, date(2026, 3, 11)) == 0  # a day was missed
    assert streak({date(2026, 1, 1), date(2025, 12, 31)}, date(2026, 1, 1)) == 2


def test_R59_a_result_can_be_shared_just_after_midnight(client: TestClient, clock: Clock) -> None:
    clock.t = datetime(2026, 5, 2, 3, 59, tzinfo=UTC)  # 23:59 in New York
    sid = None
    for i in range(3):
        ch = start(client, i, sid)
        sid = ch["session_id"]
        client.post("/game/reveal", json={"challenge_id": ch["challenge_id"]})
    clock.t += timedelta(minutes=2)
    made = client.post("/daily/share", json={"session_id": sid})
    assert made.status_code == 201 and made.json()["day"] == "2026-05-01"
