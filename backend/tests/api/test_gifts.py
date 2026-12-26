"""R602 level-up gifts and R603 streak surprise packs: server-decided, once each."""

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from test_packs import answered, claim, later, ledger_sum, me  # noqa: F401

from app.db.models import PlayerProgress
from app.engine import clock, progress
from app.engine import tuning as t
from app.nfl import gifts, rewards


def test_R602_the_gift_table() -> None:
    assert gifts.gift(2) == {"level": 2, "coins": 35, "pack": None}
    assert [gifts.gift(n)["pack"] for n in (5, 10, 15, 25)] == [
        "standard", "premium", "premium", "legend",
    ]  # fmt: skip
    assert gifts.next_gift(t.MAX_LEVEL) is None


def test_R602_each_level_is_gifted_once(client: TestClient, db: Session, later) -> None:  # noqa: F811
    who = me()
    pid = uuid.UUID(who["x-player"])
    cid = answered(client, db, later)
    got = claim(client, cid, who)  # 100 XP reaches level 2
    assert [g["level"] for g in got["gifts"]] == [2]
    assert got["progress"]["next_gift"]["level"] == 3
    assert client.post("/progress/gifts/claim", headers=who).status_code == 200
    assert ledger_sum(db, pid) == got["coins"] + 35
    again = claim(client, cid, who)
    assert again["gifts"] == [] and ledger_sum(db, pid) == got["coins"] + 35


def test_R602_old_levels_are_not_paid_and_packs_wait(
    client: TestClient,
    db: Session,
    later,  # noqa: F811
) -> None:  # noqa: F811
    who = me()
    pid = uuid.UUID(who["x-player"])
    old = progress.new_state() | {"xp": sum(60 + 40 * n for n in range(3)) + 80}  # nearly level 5
    db.add(PlayerProgress(id=pid, state=old))
    db.flush()
    got = claim(client, answered(client, db, later), who)
    assert [g["level"] for g in got["gifts"]] == [5]
    client.post("/progress/gifts/claim", headers=who)
    shop = client.get("/packs", headers=who).json()
    assert "Standard" in [w["title"] for w in shop["waiting"]]


def test_R602_season_xp_gifts_too(db: Session) -> None:
    row = PlayerProgress(id=uuid.uuid4(), state=progress.new_state())
    db.add(row)
    db.flush()
    paid = rewards.pay(db, row, "season", "x:1", clock.now().date(), (0, 100, 0))
    assert [g["level"] for g in paid["gifts"]] == [2]
    assert rewards.pay(db, row, "season", "x:2", clock.now().date(), (0, 0, 0))["gifts"] == []


def test_R603_every_fifth_correct_in_a_row_may_give_one_pack(
    client: TestClient,
    db: Session,
    later,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,  # noqa: F811
) -> None:
    monkeypatch.setattr(t, "STREAK_PACK_CHANCE", 1.0)
    who = me()
    claims = [(c := answered(client, db, later), claim(client, c, who)) for _ in range(6)]
    assert [bool(r["streak_pack"]) for _, r in claims] == [False] * 4 + [True, False]
    assert claim(client, claims[4][0], who)["streak_pack"] is None


def test_R603_the_chance_can_miss(client: TestClient, db: Session, later) -> None:  # noqa: F811
    who = me()
    got = [claim(client, answered(client, db, later), who) for _ in range(5)]
    assert got[-1]["streak_pack"] is None
