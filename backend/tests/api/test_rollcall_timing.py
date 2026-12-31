"""R1131-R1134, R1137: five minutes, the streak bonus and the hint, all the server's."""
# ruff: noqa: F811  (the imported names are pytest fixtures)

import uuid
from datetime import timedelta

from helpers import Clock, dump
from test_rollcall import anon, finish, listed, ok, people, say, start  # noqa: F401

from app.db.models import RollcallAttempt
from app.engine import tuning as t


def stored(db, a) -> RollcallAttempt:
    db.expire_all()
    return db.get_one(RollcallAttempt, uuid.UUID(a["id"]))


def name_all(client, a, players, head) -> list[dict]:
    return [ok(say(client, a, p.display_name, head)) for p in players]


def test_R1131_the_clock_is_five_minutes(client, clock: Clock, listed, anon) -> None:
    assert t.ROLLCALL_SECONDS == 300
    assert ok(client.get("/rollcall", headers=anon))["seconds"] == 300
    a = start(client, anon)
    assert a["seconds"] == 300
    clock.advance(300 + t.ROLLCALL_GRACE_SECONDS + 1)
    assert say(client, a, listed[0].display_name, anon).status_code == 409


def test_R1131_a_running_attempt_keeps_its_old_limit(
    client,
    db,
    clock: Clock,
    listed,
    anon,
) -> None:
    a = start(client, anon)
    row = stored(db, a)
    row.ends_at = row.started_at + timedelta(seconds=90)  # begun before the release
    db.commit()
    clock.advance(45)
    got = ok(say(client, a, listed[0].display_name, anon))["attempt"]
    assert got["seconds"] == 90
    assert got["score"] == t.ROLLCALL_POINTS + t.ROLLCALL_SPEED_BONUS // 2
    clock.advance(50)
    assert say(client, a, listed[1].display_name, anon).status_code == 409


def test_R1131_the_speed_bonus_runs_from_full_to_nothing(
    client,
    clock: Clock,
    listed,
    anon,
) -> None:
    a = start(client, anon)
    scores = [0]
    for player, wait in zip(listed[:3], (0, 150, 150), strict=True):
        clock.advance(wait)
        scores.append(ok(say(client, a, player.display_name, anon))["attempt"]["score"])
    assert [b - x for x, b in zip(scores, scores[1:], strict=False)] == [150, 125, 100]


def test_R1133_five_in_a_row_adds_ten_seconds(client, db, clock: Clock, listed, anon) -> None:
    a = start(client, anon)
    got = name_all(client, a, listed[:4], anon)
    assert got[-1]["attempt"]["ends_at"] == a["ends_at"] and got[-1]["attempt"]["streak"] == 4
    fifth = ok(say(client, a, listed[4].display_name, anon))["attempt"]
    assert fifth["extra"] == 10 and fifth["seconds"] == 300 and fifth["ends_at"] > a["ends_at"]
    clock.advance(309)
    assert stored(db, a).finished_at is None


def test_R1133_a_wrong_name_breaks_the_row_and_a_repeat_does_not(
    client,
    clock: Clock,
    listed,
    anon,
) -> None:
    a = start(client, anon)
    name_all(client, a, listed[:2], anon)
    assert ok(say(client, a, listed[0].display_name, anon))["attempt"]["streak"] == 2
    assert ok(say(client, a, "Nobody Atall", anon))["attempt"]["streak"] == 0
    after = name_all(client, a, listed[2:5], anon)[-1]["attempt"]
    assert after["streak"] == 3 and after["extra"] == 0


def test_R1133_the_extra_time_is_capped_and_cannot_be_asked_for(
    client,
    db,
    clock: Clock,
    listed,
    anon,
) -> None:
    a = start(client, anon)
    forged = {"plus": 500, "seconds": 9999, "ends_at": "2099-01-01T00:00:00Z", "streak": 4}
    got = ok(say(client, a, listed[0].display_name, anon, **forged))["attempt"]
    assert got["extra"] == 0 and got["ends_at"] == a["ends_at"]
    row = stored(db, a)
    row.found = [row.found[0] | {"run": 4, "plus": t.ROLLCALL_STREAK_CAP}]
    row.ends_at += timedelta(seconds=t.ROLLCALL_STREAK_CAP)
    db.commit()
    fifth = ok(say(client, a, listed[1].display_name, anon))["attempt"]
    assert fifth["extra"] == t.ROLLCALL_STREAK_CAP


def test_R1134_one_hint_costs_points_and_names_nobody(client, clock: Clock, listed, anon) -> None:
    a = start(client, anon)
    name_all(client, a, listed[:1], anon)
    body = {"attempt": a["id"]}
    got = ok(client.post("/rollcall/hint", headers=anon, json=body))
    assert got["score"] == 150 - t.ROLLCALL_HINT_COST and got["hint_used"]
    letters = [(i, s["letter"]) for i, s in enumerate(got["slots"]) if s.get("letter")]
    assert len(letters) == 1 and len(letters[0][1]) == 1
    text = dump(got)
    assert not any(p.display_name in text or p.player_id in text for p in listed[1:])
    assert client.post("/rollcall/hint", headers=anon, json=body).status_code == 409
    assert finish(client, a, anon)["score"] == 100


def test_R1134_no_hint_after_the_end_or_for_someone_else(
    client, clock: Clock, listed, anon
) -> None:
    a = start(client, anon)
    other = {"x-player": str(uuid.uuid4())}
    start(client, other)
    body = {"attempt": a["id"]}
    assert client.post("/rollcall/hint", headers=other, json=body).status_code == 404
    finish(client, a, anon)
    assert client.post("/rollcall/hint", headers=anon, json=body).status_code == 409


def test_R1133_a_clock_that_ran_out_early_on_screen_does_not_end_the_attempt(
    client, clock: Clock, listed, anon
) -> None:
    a = start(client, anon)
    name_all(client, a, listed[:5], anon)
    clock.advance(305)
    body = {"attempt": a["id"], "expired": True}
    assert not ok(client.post("/rollcall/finish", headers=anon, json=body))["done"]
    clock.advance(6)
    assert ok(client.post("/rollcall/finish", headers=anon, json=body))["done"]
