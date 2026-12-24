from datetime import UTC, date, datetime, timedelta

from fastapi.testclient import TestClient
from helpers import Clock, dump
from sqlalchemy import select
from sqlalchemy.orm import Session
from test_progress import claim, me

from app.db.models import DailyPuzzle, Question
from app.engine import tuning as t
from app.engine.daily import streak


def run(client: TestClient, session_id: str | None = None) -> dict:
    r = client.post("/daily/run", json={"session_id": session_id})
    assert r.status_code == 200, r.text
    return r.json()


def payload_of(db: Session, ch: dict) -> dict:
    return db.scalars(select(Question).where(Question.id == ch["challenge_id"])).one().payload


def miss(client: TestClient, got: dict) -> dict:
    """Passes the step on the table and returns what comes next."""
    client.post("/game/reveal", json={"challenge_id": got["challenge"]["challenge_id"]})
    return run(client, got["session_id"])


def test_R700_everyone_gets_the_same_hard_run(
    client: TestClient, db: Session, clock: Clock
) -> None:
    clock.t = datetime(2026, 3, 8, 12, tzinfo=UTC)
    a, b = run(client), run(client)
    assert a["session_id"] != b["session_id"]
    for _ in range(2):
        first, second = payload_of(db, a["challenge"]), payload_of(db, b["challenge"])
        assert a["challenge"]["difficulty"] == "hard" == t.RUN_LEVEL
        assert first["public"] == second["public"] and first["daily"] == second["daily"]
        a, b = miss(client, a), miss(client, b)
    assert len(db.scalars(select(DailyPuzzle)).all()) == 3
    clock.t += timedelta(days=1)
    other = run(client, a["session_id"])
    assert other["step"] == 1 and other["lives"] == 3
    assert client.post("/daily/state", json={}).json()["date"] == "2026-03-09"


def test_R700_three_lives_then_the_run_is_over(client: TestClient) -> None:
    got = run(client)
    again = run(client, got["session_id"])  # a reload costs nothing
    assert again["challenge"]["challenge_id"] == got["challenge"]["challenge_id"]
    for lives in (2, 1, 0):
        got = miss(client, got)
        assert got["lives"] == lives
    assert got["over"] and got["challenge"] is None and got["marks"] == [False] * 3
    sid = got["session_id"]
    assert run(client, sid)["step"] == 3
    state = client.post("/daily/state", json={"session_id": sid}).json()
    assert state["run"]["over"] and not state["run"]["counts"] and not state["rounds"][0]["done"]
    assert client.post("/game/next", json={"session_id": sid}).status_code == 422


def test_R56_daily_grid_is_shared(client: TestClient) -> None:
    a = client.post("/grid/start", json={"daily": True}).json()
    b = client.post("/grid/start", json={"daily": True}).json()
    assert (a["rows"], a["cols"]) == (b["rows"], b["cols"])
    again = client.post("/grid/start", json={"daily": True, "session_id": a["session_id"]}).json()
    assert again["challenge_id"] == a["challenge_id"]


def test_R59_share_holds_only_the_result(client: TestClient, db: Session) -> None:
    got = run(client)
    sid = got["session_id"]
    assert client.post("/daily/share", json={"session_id": sid}).status_code == 409
    for _ in range(3):
        got = miss(client, got)
    made = client.post("/daily/share", json={"session_id": sid, "score": 99}).json()
    assert (made["score"], made["total"]) == (0, 3)
    shared = client.get(f"/share/{made['id']}").json()
    assert set(shared) == {"id", "mode", "day", "score", "total"}
    assert sid not in dump(shared)
    assert client.get("/share/nope").status_code == 404


def test_R57_streak_counts_consecutive_dates() -> None:
    days = {date(2026, 3, d) for d in (6, 7, 8, 9)}  # across the DST change
    assert streak(days, date(2026, 3, 9)) == 4
    assert streak(days, date(2026, 3, 10)) == 4  # today not played yet
    assert streak(days, date(2026, 3, 11)) == 0  # a day was missed
    assert streak({date(2026, 1, 1), date(2025, 12, 31)}, date(2026, 1, 1)) == 2


def test_R59_a_result_can_be_shared_just_after_midnight(client: TestClient, clock: Clock) -> None:
    clock.t = datetime(2026, 5, 2, 3, 59, tzinfo=UTC)  # 23:59 in New York
    got = run(client)
    for _ in range(3):
        got = miss(client, got)
    clock.t += timedelta(minutes=2)
    made = client.post("/daily/share", json={"session_id": got["session_id"]})
    assert made.status_code == 201 and made.json()["day"] == "2026-05-01"


def test_R700_the_run_pays_double_and_each_step_once(
    client: TestClient, db: Session, clock
) -> None:
    who = me()

    def win() -> dict:
        ch = client.post("/daily/run", json={}, headers=who).json()["challenge"]
        clock.t += timedelta(seconds=5)
        body = {
            "challenge_id": ch["challenge_id"],
            "player_id": payload_of(db, ch)["target_player_id"],
        }
        got = client.post("/game/validate", json=body, headers=who)
        assert got.json().get("result") == "correct", got.text
        return claim(client, ch["challenge_id"], who)

    first = win()
    assert first["xp"] >= t.RUN_XP * t.XP_CORRECT
    assert first["coins"] == round(first["xp"] * t.RUN_COIN_RATE)
    again = win()  # a fresh session deals step one again: nothing more for it
    assert (again["xp"], again["coins"], again["correct"]) == (0, 0, 0)


def test_R700_nothing_asked_earlier_in_the_run_comes_back(client: TestClient, db: Session) -> None:
    for _ in range(2):  # the second player copies the same stored steps
        got, seen = run(client), []
        for _ in range(3):
            payload = payload_of(db, got["challenge"])
            seen.append(payload.get("target_player_id") or str(payload.get("signature")))
            got = miss(client, got)
        asked = [x for x in seen if x != "None"]
        assert len(asked) == len(set(asked))


def test_R701_the_old_three_rounds_are_not_a_run(client: TestClient, db: Session) -> None:
    got = run(client)
    q = db.get_one(Question, got["challenge"]["challenge_id"])
    q.payload = q.payload | {"daily": {"day": q.payload["daily"]["day"], "slot": 0}}  # v1.4's tag
    db.commit()
    again = run(client, got["session_id"])
    assert again["step"] == 1 and again["lives"] == 3
