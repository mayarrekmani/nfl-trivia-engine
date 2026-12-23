# ruff: noqa: F811
"""R520-R522: the ladder is decided, and paid, by the server only."""

import uuid

import pytest
from fastapi.testclient import TestClient
from helpers import dump
from sqlalchemy import select
from sqlalchemy.orm import Session
from test_leaderboard import PASSWORD, later, player, target  # noqa: F401
from test_packs import catalogue, ledger_sum  # noqa: F401
from test_squad import squad_of

from app.db.models import BattleProgress, CardInventory, PlayerProgress
from app.engine import tuning as t


@pytest.fixture
def ready(client: TestClient, db: Session, catalogue):
    who, pid, seen = squad_of(db, catalogue)
    assert client.post("/squad/auto", headers=who).status_code == 200
    return who, pid, seen


def always(monkeypatch, win: bool) -> None:
    p = float(win)
    monkeypatch.setattr(t, "MATCHUP_CURVE", (0.0, p, p))


def full_squad(monkeypatch) -> None:
    """Empty slots lose whatever the curve says; give every matchup a card."""
    from app.nfl import matchup

    monkeypatch.setattr(matchup, "duel", lambda *a: t.MATCHUP_CURVE[2] == 1.0)


def ok(r) -> dict:
    assert r.status_code == 200, r.text
    return r.json()


def start(client, who, stage=1) -> dict:
    return ok(client.post("/battles/start", headers=who, json={"stage": stage}))["battle"]


def reveal(client, who, b, n, **extra):
    return client.post(
        "/battles/reveal", headers=who, json={"battle": b["id"], "matchup": n, **extra}
    )


def fight(client, who, stage=1) -> dict:
    b = start(client, who, stage)
    return [ok(reveal(client, who, b, n)) for n in range(8)][-1]


def test_R520_stages_open_in_order_and_bosses_are_named(client, db, ready, monkeypatch) -> None:
    who, _, _ = ready
    assert client.post("/battles/start", headers=who, json={"stage": 2}).status_code == 409
    assert client.post("/battles/start", headers=who, json={"stage": 31}).status_code == 422
    full_squad(monkeypatch)
    always(monkeypatch, True)
    for stage in range(1, 10):
        fight(client, who, stage)
    b = start(client, who, 10)
    assert b["boss"] and b["opponent"]["name"] == t.BOSS_NAMES[10]
    assert ok(client.get("/battles", headers=who))["next"] == 10


def test_R520_matchups_come_one_at_a_time_and_five_wins(client, db, ready) -> None:
    who, _, _ = ready
    b = start(client, who)
    assert b["matchups"] == [] and len(b["slots"]) == 8 and b["won"] is None
    assert reveal(client, who, b, 3).status_code == 409
    one = ok(reveal(client, who, b, 0))["battle"]
    assert len(one["matchups"]) == 1 and one["matchups"][0]["slot"] == b["slots"][0]
    for n in range(1, 8):
        end = ok(reveal(client, who, b, n))["battle"]
    up = sum(m["won"] for m in end["matchups"])
    assert end["done"] and end["won"] == (up >= t.BATTLE_WINS) and end["score"] == [up, 8 - up]


def test_R520_a_boost_is_earned_first_and_spent_before_the_reveal(client, db, ready, later) -> None:
    who, _, _ = ready
    b = start(client, who)
    assert reveal(client, who, b, 0, boost=True).status_code == 422
    cid = ok(client.post("/battles/question", headers=who))["challenge_id"]
    ok(
        client.post(
            "/game/validate", json={"challenge_id": cid, "player_id": target(db, cid)}, headers=who
        )
    )
    got = ok(reveal(client, who, b, 0, boost=True))["battle"]
    assert got["matchups"][0]["boosted"] and got["spent"] == 1
    assert reveal(client, who, b, 1, boost=True).status_code == 422
    again = ok(reveal(client, who, b, 0, boost=False))["battle"]  # already decided
    assert again["matchups"] == got["matchups"]


def test_R521_stars_by_margin() -> None:
    from app.nfl import battles

    assert [battles.stars_for(n) for n in range(9)] == [0, 0, 0, 0, 0, 1, 2, 3, 3]


def test_R521_first_clear_pays_once_and_replays_pay_less(client, db, ready, monkeypatch) -> None:
    who, pid, _ = ready
    full_squad(monkeypatch)
    always(monkeypatch, True)
    first = fight(client, who)["battle"]
    base, per = t.FIRST_CLEAR_COINS
    assert first["stars"] == 3 and first["rewards"]["coins"] == base + per == ledger_sum(db, pid)
    assert first["rewards"]["training"] == sum(t.FIRST_CLEAR_TRAINING)
    again = fight(client, who)["battle"]
    assert again["rewards"]["coins"] == t.REPLAY_COINS and again["rewards"]["training"] == 0
    assert ledger_sum(db, pid) == base + per + t.REPLAY_COINS


def test_R521_a_defeat_costs_nothing(client, db, ready, monkeypatch) -> None:
    who, pid, _ = ready
    full_squad(monkeypatch)
    always(monkeypatch, False)
    got = fight(client, who)
    assert not got["battle"]["won"] and got["battle"]["rewards"]["coins"] == 0
    assert got["cleared"] == {} and got["next"] == 1 and ledger_sum(db, pid) == 0


def test_R521_milestone_packs_and_daily_caps(client, db, ready, monkeypatch) -> None:
    who, pid, _ = ready
    full_squad(monkeypatch)
    always(monkeypatch, True)
    monkeypatch.setitem(t.REWARD_CAPS, "battle", (0, 50, 3))
    for stage in range(1, 11):
        end = fight(client, who, stage)
    assert end["battle"]["rewards"]["packs"] == ["standard"]
    state = db.get_one(PlayerProgress, pid).state
    assert len([k for k in state["waiting"] if k.startswith("prize-standard")]) == 1
    assert state["training"] == 50 and end["caps"]["training"] == {"cap": 50, "left": 0}
    # R601: coins are never capped
    assert (
        ledger_sum(db, pid) == sum(30 + 2 * s for s in range(1, 11)) and "coins" not in end["caps"]
    )


def test_R522_no_seed_leaks_and_nothing_pays_twice_or_for_strangers(
    client, db, ready, monkeypatch
) -> None:
    who, pid, _ = ready
    full_squad(monkeypatch)
    always(monkeypatch, True)
    b = start(client, who)
    seen = [b, ok(client.get("/battles", headers=who))]
    seed = db.get_one(BattleProgress, pid).current["seed"]
    other = {"x-player": str(uuid.uuid4())}
    assert reveal(client, other, b, 0).status_code == 409
    for n in range(8):
        seen.append(ok(reveal(client, who, b, n, won=True, coins=999)))
    coins = ledger_sum(db, pid)
    for n in range(8):
        ok(reveal(client, who, b, n))
    assert ledger_sum(db, pid) == coins
    assert seed not in dump(seen) and "seed" not in dump(seen)


def test_R522_the_open_battle_keeps_its_snapshot(client, db, ready) -> None:
    who, _, _ = ready
    b = start(client, who)
    ok(reveal(client, who, b, 0))
    client.post("/squad", headers=who, json={"slots": {}})
    again = start(client, who)
    assert again["id"] == b["id"] and again["lineup"] == b["lineup"]
    assert len(again["matchups"]) == 1


def test_R522_stars_move_with_sign_up_and_go_with_the_account(
    client, db, ready, monkeypatch
) -> None:
    who, pid, _ = ready
    full_squad(monkeypatch)
    always(monkeypatch, True)
    fight(client, who)
    web = player(client, "battler")
    ok(web.post("/progress/import", json={"player": str(pid)}))
    assert ok(web.get("/battles"))["cleared"] == {"1": 3}
    assert web.post("/account/delete", json={"password": PASSWORD}).status_code == 204
    assert not db.scalars(select(BattleProgress)).all()


@pytest.mark.parametrize("off", ["battles", "packs", "ultimate", "squad"])
def test_R520_off_by_flag(client, monkeypatch, off) -> None:
    from app.config import FEATURES, settings

    monkeypatch.setattr(settings, "features", ",".join(f for f in FEATURES if f != off))
    assert client.get("/battles", headers={"x-player": str(uuid.uuid4())}).status_code == 404


def test_R522_sign_up_keeps_an_open_battle_over_a_finished_one(client, db, ready) -> None:
    who, pid, _ = ready
    web = player(client, "keeper")
    web.post("/squad/auto")
    account = db.scalars(select(PlayerProgress).where(PlayerProgress.account_id.is_not(None))).one()
    db.add(BattleProgress(progress_id=account.id, stars={}, current={"done": True}))
    db.commit()
    b = start(client, who)
    ok(web.post("/progress/import", json={"player": str(pid)}))
    db.expire_all()
    assert db.get_one(BattleProgress, account.id).current["id"] == b["id"]


def test_R530_stage_ten_and_an_upgraded_card_earn_achievements(
    client, db, ready, monkeypatch
) -> None:
    who, pid, seen = ready
    full_squad(monkeypatch)
    always(monkeypatch, True)
    fight(client, who)
    assert "upgraded_win" not in db.get_one(PlayerProgress, pid).state.get("achievements", {})
    db.get_one(CardInventory, (pid, seen["QB"].card_id)).level = 1
    db.commit()
    for stage in range(2, 11):
        fight(client, who, stage)
    have = db.get_one(PlayerProgress, pid).state["achievements"]
    assert {"stage_10", "upgraded_win"} <= set(have) and "stage_30" not in have
