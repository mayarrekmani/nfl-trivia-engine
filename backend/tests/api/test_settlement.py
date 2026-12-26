"""R702: the top of a finished day gets one Ultimate pack each, once."""
# ruff: noqa: F811

import uuid
from datetime import UTC, datetime, timedelta

from helpers import Clock
from sqlalchemy import select
from sqlalchemy.orm import Session
from test_leaderboard import player
from test_packs import catalogue  # noqa: F401
from test_progress import claim

from app.db.models import DailyPrize, PlayerProgress, Question
from app.engine import tuning as t

NOON = datetime(2026, 5, 2, 16, tzinfo=UTC)  # 12:00 in New York


def answer(web, db: Session, clock: Clock) -> None:
    """Gets the step on the table right, a few seconds after seeing it."""
    ch = web.post("/daily/run", json={}).json()["challenge"]
    payload = db.get_one(Question, ch["challenge_id"]).payload
    clock.t += timedelta(seconds=5)
    body = {"challenge_id": ch["challenge_id"], "player_id": payload["target_player_id"]}
    assert web.post("/game/validate", json=body).json()["result"] == "correct"


def prizes_of(web) -> list[dict]:
    r = web.post("/daily/state", json={})
    assert r.status_code == 200, r.text
    return r.json()["prizes"]


def test_R702_the_day_settles_once_after_midnight_and_a_tie_goes_to_who_was_first(
    client, db, catalogue, clock: Clock
) -> None:
    clock.t = NOON
    webs = [player(client, f"runner_{i}") for i in range(4)]
    for web in webs:
        answer(web, db, clock)  # the same first step and score: earlier finish wins (R943)
        clock.t += timedelta(seconds=5)
    assert prizes_of(webs[0]) == []  # the day is not over
    assert not db.scalars(select(DailyPrize)).all()

    clock.t = NOON + timedelta(days=1)
    first = prizes_of(webs[0])
    assert [(p["day"], p["rank"]) for p in first] == [("2026-05-02", 1)]
    assert prizes_of(webs[0]) == first  # settling again writes nothing
    assert len(db.scalars(select(DailyPrize)).all()) == t.PRIZE_PLACES

    opened = webs[0].post(f"/packs/open/{first[0]['id']}").json()
    assert len(opened["cards"]) == t.PACKS[t.PRIZE_PACK]["size"] and not opened["replay"]
    again = webs[0].post(f"/packs/open/{first[0]['id']}").json()
    assert again["replay"]
    ids = [c["card_id"] for c in opened["cards"]]
    assert [c["card_id"] for c in again["cards"]] == ids  # the same cards, without the NEW marks
    assert prizes_of(webs[0]) == [] and len(prizes_of(webs[1])) == 1 and prizes_of(webs[3]) == []


def test_R702_only_the_top_places_and_nothing_after_midnight_counts(
    client, db, catalogue, clock: Clock
) -> None:
    clock.t = datetime(2026, 5, 3, 3, 59, 50, tzinfo=UTC)  # ten seconds before New York midnight
    ahead, late = player(client, "ahead"), player(client, "too_late")
    answer(ahead, db, clock)
    ch = late.post("/daily/run", json={}).json()["challenge"]
    target = db.get_one(Question, ch["challenge_id"]).payload["target_player_id"]
    clock.t = datetime(2026, 5, 3, 4, 0, 10, tzinfo=UTC)
    body = {"challenge_id": ch["challenge_id"], "player_id": target}
    assert late.post("/game/validate", json=body).json()["result"] == "correct"
    assert prizes_of(ahead) == []  # a few minutes' grace before the day closes
    clock.t += timedelta(minutes=t.PRIZE_GRACE_MINUTES)
    assert [p["rank"] for p in prizes_of(ahead)] == [1]
    assert prizes_of(late) == []  # the finished day's board did not move


def test_R702_no_prize_for_a_guest_and_the_account_takes_its_rows(
    client, db, catalogue, clock: Clock
) -> None:
    clock.t = NOON
    web = player(client, "leaver")
    answer(web, db, clock)
    clock.t = NOON + timedelta(days=1)
    assert client.post("/daily/state", json={}).json()["prizes"] == []
    assert len(prizes_of(web)) == 1
    password = "correct horse battery"
    assert web.post("/account/delete", json={"password": password}).status_code == 204
    assert not db.scalars(select(DailyPrize)).all()
    assert not db.scalars(
        select(PlayerProgress).where(PlayerProgress.account_id.is_not(None))
    ).all()


def test_R702_importing_a_guest_run_pays_no_step_twice(
    client,
    db,
    catalogue,
    clock: Clock,  # noqa: F811
) -> None:
    clock.t = NOON
    guest = {"x-player": str(uuid.uuid4())}
    web = player(client, "importer")
    paid = []
    for who, caller in ((guest, client), ({}, web)):
        ch = caller.post("/daily/run", json={}, headers=who).json()["challenge"]
        target = db.get_one(Question, ch["challenge_id"]).payload["target_player_id"]
        clock.t += timedelta(seconds=5)
        body = {"challenge_id": ch["challenge_id"], "player_id": target}
        assert caller.post("/game/validate", json=body, headers=who).status_code == 200
        paid.append(claim(caller, ch["challenge_id"], who))
    assert paid[0]["xp"] > 0 and paid[1]["xp"] > 0
    r = web.post("/progress/import", json={"player": guest["x-player"]})
    assert r.status_code == 200, r.text
    assert r.json()["xp"] == paid[1]["xp"]
    mine = web.get("/progress").json()
    assert mine["xp"] == paid[1]["xp"]
