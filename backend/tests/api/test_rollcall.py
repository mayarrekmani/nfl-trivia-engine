"""R1041-R1047: Roll Call. The list, the clock, the checking and the pay are the server's."""

import collections
import json
import uuid
from datetime import timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from helpers import Clock, dump
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from test_leaderboard import player

from app.config import settings
from app.db.models import Player, PlayerAlias, RollcallAttempt, WalletEntry
from app.engine import daily as calendar
from app.engine import tuning as t
from app.nfl import rollcall


def ok(r) -> dict:
    assert r.status_code == 200, r.text
    return r.json()


@pytest.fixture
def people(db: Session) -> list[Player]:
    """Six players whose full name is theirs alone."""
    once = (
        select(PlayerAlias.normalized)
        .group_by(PlayerAlias.normalized)
        .having(func.count(PlayerAlias.player_id) == 1)
    )
    q = (
        select(Player)
        .join(PlayerAlias, PlayerAlias.player_id == Player.player_id)
        .where(PlayerAlias.normalized.in_(once), PlayerAlias.alias == Player.display_name)
        .order_by(Player.player_id)
    )
    found = {p.display_name: p for p in db.scalars(q)}
    return list(found.values())[:6]


@pytest.fixture
def listed(people, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> list[Player]:
    """The only list there is, so it is the one every day."""
    answers = [{"player_id": p.player_id, "name": p.display_name, "hint": "QB"} for p in people]
    puzzle = {
        "id": "six", "family": "top_ten", "title": "Six players", "hint": "Position",
        "rule": "Six of them.", "source": "nflverse data", "seasons": [1999, 2025],
        "difficulty": "Medium", "answers": answers,
    }  # fmt: skip
    path = tmp_path / "puzzles.json"
    path.write_text(json.dumps([puzzle]), encoding="utf-8")
    monkeypatch.setattr(settings, "rollcall_file", str(path))
    monkeypatch.setattr(settings, "features", "everything")
    return people


@pytest.fixture
def anon() -> dict[str, str]:
    return {"x-player": str(uuid.uuid4())}


def start(client: TestClient, head: dict[str, str] | None = None, **body) -> dict:
    return ok(client.post("/rollcall/start", headers=head, json=body))


def say(client: TestClient, a: dict, text: str, head: dict[str, str] | None = None, **body):
    body = {"attempt": a["id"], "text": text} | body
    return client.post("/rollcall/guess", headers=head, json=body)


def finish(client: TestClient, a: dict, head: dict[str, str] | None = None) -> dict:
    return ok(client.post("/rollcall/finish", headers=head, json={"attempt": a["id"]}))


def payments(db: Session) -> int:
    q = select(func.count()).select_from(WalletEntry).where(WalletEntry.reason == "rollcall")
    return db.scalar(q)


def test_R1041_off_flag_answers_404(client, listed, anon, monkeypatch) -> None:
    monkeypatch.setattr(settings, "features", "")
    assert client.get("/rollcall", headers=anon).status_code == 404
    assert client.post("/rollcall/start", headers=anon, json={}).status_code == 404


def test_R1043_nothing_names_an_answer_before_the_end(client, clock: Clock, listed, anon) -> None:
    secrets = [p.player_id for p in listed] + [p.display_name for p in listed]
    before = ok(client.get("/rollcall", headers=anon))
    a = start(client, anon)
    wrong = ok(say(client, a, "Nobody Atall", anon))
    during = ok(client.get("/rollcall", headers=anon))
    board = ok(client.get("/rollcall/board", headers=anon))
    for body in (before, a, wrong, during, board):
        assert not any(s in dump(body) for s in secrets)
    one = ok(say(client, a, listed[0].display_name, anon))
    assert not any(s in dump(one) for s in secrets if s != listed[0].display_name)
    assert a["rule"] is None and a["source"] is None


def test_R1042_names_fill_slots_and_wrong_or_repeated_ones_do_not(
    client, clock: Clock, listed, anon
) -> None:
    a = start(client, anon)
    first = listed[0].display_name
    got = ok(say(client, a, first.upper().replace(" ", "  "), anon))
    assert got["result"] == "correct" and got["attempt"]["found"] == 1
    assert [s["name"] for s in got["attempt"]["slots"] if s["name"]] == [first]
    again = ok(say(client, a, first, anon))
    assert again["result"] == "repeat" and again["attempt"]["score"] == got["attempt"]["score"]
    assert ok(say(client, a, "Nobody Atall", anon))["result"] == "wrong"
    assert ok(say(client, a, "nobody atall", anon))["result"] == "repeat"
    picked = ok(say(client, a, "x", anon, player_id=listed[1].player_id))
    assert picked["result"] == "correct" and picked["attempt"]["found"] == 2


def test_R1042_a_last_name_counts_only_when_one_player_has_it(
    client, db, clock: Clock, listed, anon
) -> None:
    ends = collections.defaultdict(set)
    for pid, n in db.execute(select(PlayerAlias.player_id, PlayerAlias.normalized)):
        if " " in n:
            ends[n.split(" ")[-1]].add(pid)
    shared = next(n for n, ids in sorted(ends.items()) if 1 < len(ids) <= rollcall.MAX_CHOICES)
    a = start(client, anon)
    got = ok(say(client, a, shared, anon))
    assert got["result"] == "choose" and len(got["choices"]) > 1
    assert got["attempt"]["found"] == 0
    one = PlayerAlias(player_id=listed[0].player_id, alias="Zed Quorvax", normalized="zed quorvax")
    db.add(one)
    db.flush()
    assert ok(say(client, a, "Quorvax", anon))["result"] == "correct"


def test_R1044_the_server_clock_ends_the_attempt(client, clock: Clock, listed, anon) -> None:
    a = start(client, anon)
    clock.advance(t.ROLLCALL_SECONDS + t.ROLLCALL_GRACE_SECONDS)
    assert ok(say(client, a, listed[0].display_name, anon))["result"] == "correct"  # in the grace
    clock.advance(1)
    late = say(client, a, listed[1].display_name, anon)
    assert late.status_code == 409
    over = ok(client.get("/rollcall", headers=anon))
    assert over["status"] == "done" and over["found"] == 1
    assert [s["missed"] for s in over["attempt"]["slots"]].count(True) == 5


def test_R1044_the_client_cannot_move_the_clock(client, clock: Clock, listed, anon) -> None:
    a = start(client, anon)
    extra = {"ends_at": "2030-01-01T00:00:00Z", "elapsed": 0, "score": 9999}
    r = client.post(
        "/rollcall/guess",
        headers=anon,
        json={"attempt": a["id"], "text": listed[0].display_name} | extra,
    )
    assert r.status_code == 422 or r.json()["attempt"]["ends_at"] == a["ends_at"]


def test_R1045_one_ranked_attempt_resumes_with_the_time_left(
    client, db, clock: Clock, listed, anon
) -> None:
    a = start(client, anon)
    ok(say(client, a, listed[0].display_name, anon))
    clock.advance(30)
    again = start(client, anon)
    assert again["id"] == a["id"] and again["ends_at"] == a["ends_at"] and again["found"] == 1
    finish(client, a, anon)
    assert start(client, anon)["id"] == a["id"] and start(client, anon)["done"]
    assert db.scalar(select(func.count()).select_from(RollcallAttempt)) == 1


def test_R1045_attempts_are_private(client, clock: Clock, listed, anon) -> None:
    a = start(client, anon)
    other = {"x-player": str(uuid.uuid4())}
    assert say(client, a, listed[0].display_name, other).status_code == 404


def test_R1044_more_names_and_more_time_score_more(client, clock: Clock, listed, anon) -> None:
    a = start(client, anon)
    early = ok(say(client, a, listed[0].display_name, anon))["attempt"]["score"]
    assert early == t.ROLLCALL_POINTS + t.ROLLCALL_SPEED_BONUS
    clock.advance(t.ROLLCALL_SECONDS / 2)
    both = ok(say(client, a, listed[1].display_name, anon))["attempt"]["score"]
    assert both - early == t.ROLLCALL_POINTS + t.ROLLCALL_SPEED_BONUS // 2


def test_R1047_rewards_are_paid_once(client, db, clock: Clock, listed, anon) -> None:
    a = start(client, anon)
    for p in listed:
        last = ok(say(client, a, p.display_name, anon))
    done = last["attempt"]
    assert done["done"] and done["source"] == "nflverse data"
    xp, coins = rollcall.band(1.0)
    assert done["paid"] and payments(db) == 1
    finish(client, a, anon)
    finish(client, a, anon)
    start(client, anon)
    assert payments(db) == 1
    assert (xp, coins) == (t.ROLLCALL_BANDS[0][1], t.ROLLCALL_BANDS[0][2])


def test_R1047_practice_is_unranked_and_pays_nothing(
    client, db, clock: Clock, listed, anon
) -> None:
    day = ok(client.get("/rollcall", headers=anon))["archive"][0]
    a = start(client, anon, day=day)
    ok(say(client, a, listed[0].display_name, anon))
    done = finish(client, a, anon)
    assert not done["ranked"] and not done["paid"] and payments(db) == 0
    assert ok(client.get("/rollcall", headers=anon))["status"] == "new"
    tomorrow = "2099-01-01"
    r = client.post("/rollcall/start", headers=anon, json={"day": tomorrow})
    assert r.status_code == 409


def test_R1046_the_board_shows_names_and_scores_only(client, clock: Clock, listed, anon) -> None:
    quick, slow = player(client, "quickone"), player(client, "slowone")
    for web, wait in ((quick, 5), (slow, 40)):
        a = start(web)
        clock.advance(wait)
        ok(say(web, a, listed[0].display_name))
        finish(web, a)
    got = ok(quick.get("/rollcall/board"))
    assert [r["name"] for r in got["today"]] == ["quickone", "slowone"]
    assert got["today"][0]["you"] and got["all"] == got["today"]
    assert listed[0].display_name not in dump(got)


def test_R1045_signing_up_keeps_the_attempt(client, clock: Clock, listed, anon) -> None:
    a = start(client, anon)
    finish(client, a, anon)
    web = player(client, "newcomer")
    ok(web.post("/progress/import", json={"player": anon["x-player"]}))
    assert ok(web.get("/rollcall"))["status"] == "done"


def test_R1045_an_open_attempt_survives_midnight_and_cannot_be_practised(
    client, clock: Clock, listed, anon
) -> None:
    midnight = clock.t + timedelta(seconds=calendar.seconds_to_next(clock.t))
    clock.set(midnight - timedelta(seconds=10))
    a = start(client, anon)
    clock.set(midnight + timedelta(seconds=10))
    assert start(client, anon, day=a["day"])["id"] == a["id"]
    assert ok(client.get("/rollcall", headers=anon))["attempt"]["id"] == a["id"]


def test_R1045_an_abandoned_attempt_is_closed_and_paid_on_return(
    client, db, clock: Clock, listed, anon
) -> None:
    a = start(client, anon)
    ok(say(client, a, listed[0].display_name, anon))
    clock.advance(3 * 86400)
    ok(client.get("/rollcall", headers=anon))
    row = db.get_one(RollcallAttempt, uuid.UUID(a["id"]))
    assert row.finished_at is not None and row.paid and payments(db) == 1


def test_R1047_signing_up_never_pays_a_day_twice(client, db, clock: Clock, listed) -> None:
    web = player(client, "doubler")
    anon = {"x-player": str(uuid.uuid4())}
    for who, head in ((client, anon), (web, None)):
        a = start(who, head)
        ok(say(who, a, listed[0].display_name, head))
        finish(who, a, head)
    before = ok(web.get("/progress"))["xp"]
    ok(web.post("/progress/import", json={"player": anon["x-player"]}))
    assert ok(web.get("/progress"))["xp"] == before


def test_R1042_a_son_is_not_credited_as_his_father(client, db, clock: Clock, listed, anon) -> None:
    other = db.scalars(
        select(Player.player_id).where(Player.player_id.not_in([p.player_id for p in listed]))
    ).first()
    db.add(
        PlayerAlias(player_id=listed[0].player_id, alias="Zed Quorvax", normalized="zed quorvax")
    )
    db.add(PlayerAlias(player_id=other, alias="Zed Quorvax Jr.", normalized="zed quorvax jr"))
    db.flush()
    a = start(client, anon)
    assert ok(say(client, a, "Zed Quorvax Jr.", anon))["result"] == "wrong"
    assert ok(say(client, a, "Zed Quorvax", anon))["result"] == "correct"
