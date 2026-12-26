# ruff: noqa: F811
"""R690, R691, R694: five-card battles are decided, and paid, by the server only."""

import uuid

import pytest
from fastapi.testclient import TestClient
from helpers import dump
from sqlalchemy import select
from sqlalchemy.orm import Session
from test_leaderboard import PASSWORD, later, player  # noqa: F401
from test_packs import catalogue, ledger_sum  # noqa: F401
from test_squad import squad_of

from app.db.models import BattleProgress, CardInventory, PlayerProgress
from app.engine import tuning as t
from app.nfl import battles


@pytest.fixture
def ready(client: TestClient, db: Session, catalogue):
    return squad_of(db, catalogue)


def always(monkeypatch, winner: str) -> None:
    monkeypatch.setattr(battles, "judge", lambda *a: winner)


def ok(r) -> dict:
    assert r.status_code == 200, r.text
    return r.json()


def start(client, who, stage=1) -> dict:
    return ok(client.post("/battles/start", headers=who, json={"stage": stage}))["battle"]


def free(b: dict) -> str:
    used = {r["mine"] for r in b["rounds"]}
    return next(c["card_id"] for c in b["hand"] if c["card_id"] not in used)


def lock(client, who, b, n, card=None, **extra):
    body = {"battle": b["id"], "round": n, "card": card or free(b), **extra}
    return client.post("/battles/lock", headers=who, json=body)


def play_out(client, who, b) -> dict:
    out: dict = {}
    for n in range(len(b["rounds"]), t.HAND):
        out = ok(lock(client, who, b, n))
        b = out["battle"]
    return out


def fight(client, who, stage=1) -> dict:
    return play_out(client, who, start(client, who, stage))


def card(position: str, rating: int = 70, stat: int = 60, level: int = 0, cid: str = "a") -> dict:
    stats = dict.fromkeys(t.BATTLE_STATS, stat)
    return {"card_id": cid, "position": position, "rating": rating, "level": level, "stats": stats}


def test_R690_the_higher_number_wins_with_documented_bonuses_and_ties() -> None:
    assert battles.value(card("WR"), "spd") == 60 + t.BATTLE_BONUS
    assert battles.value(card("WR"), "def") == 60
    assert battles.value(card("CB"), "def") == 60 + t.BATTLE_BONUS
    assert battles.value(card("WR", level=2), "str") == 62
    assert battles.value(card("QB", rating=77) | {"stats": None}, "def") == 77
    assert battles.judge("def", card("QB", stat=61), card("QB", stat=60)) == "you"
    assert battles.judge("def", card("QB", rating=70), card("QB", rating=71)) == "them"
    assert battles.judge("def", card("QB"), card("QB")) == "draw"


def test_R690_each_stat_comes_once_and_the_computer_mostly_plays_its_best() -> None:
    assert sorted(battles.stat_order("x")) == sorted(t.BATTLE_STATS)
    left = [card("QB", stat=s, cid=str(s)) for s in (50, 90, 60)]
    picks = [battles.pick(str(i), 0, "def", left)["card_id"] for i in range(600)]
    assert 0.8 < picks.count("90") / 600 < 0.93 and set(picks) == {"50", "90", "60"}


def test_R690_five_rounds_and_a_used_card_is_gone(client, db, ready) -> None:
    who, _, _ = ready
    b = start(client, who)
    assert len(b["hand"]) == t.HAND and b["rounds"] == [] and b["stat"] in t.BATTLE_STATS
    first = free(b)
    after = ok(lock(client, who, b, 0, first))["battle"]
    assert after["rounds"][0]["mine"] == first and after["stat"] != b["stat"]
    assert lock(client, who, b, 1, first).status_code == 422
    assert lock(client, who, b, 1, "nobody").status_code == 422
    assert lock(client, who, b, 3, free(after)).status_code == 409  # in order
    end = play_out(client, who, after)["battle"]
    assert end["done"] and end["stat"] is None and end["result"] in ("won", "lost", "draw")
    theirs = [r["theirs"]["card_id"] for r in end["rounds"]]
    assert len(set(theirs)) == t.HAND


def test_R691_the_opponent_is_hidden_until_each_lock(client, db, ready) -> None:
    who, pid, _ = ready
    b = start(client, who)
    stored = db.get_one(BattleProgress, pid).current
    own = {c["card_id"] for c in stored["hand"]}
    foe = {c["card_id"] for c in stored["foe"]} - own
    shown = dump([b, ok(client.get("/battles", headers=who))])
    assert not [i for i in foe if i in shown] and stored["seed"] not in shown
    assert "foe" not in shown
    after = ok(lock(client, who, b, 0))
    seen = after["battle"]["rounds"][0]["theirs"]["card_id"]
    assert not [i for i in foe - {seen} if i in dump(after)]


def test_R690_a_repeat_changes_nothing_and_strangers_cannot_play(
    client, db, ready, monkeypatch
) -> None:
    who, pid, _ = ready
    always(monkeypatch, "you")
    b = start(client, who)
    other = {"x-player": str(uuid.uuid4())}
    assert lock(client, other, b, 0).status_code == 409
    end = play_out(client, who, b)
    coins = ledger_sum(db, pid)
    again = ok(lock(client, who, b, 4, free(b), winner="you", coins=999))
    assert again["battle"]["rounds"] == end["battle"]["rounds"] and ledger_sum(db, pid) == coins


def test_R694_stars_by_margin_and_first_clear_pays_once(client, db, ready, monkeypatch) -> None:
    who, pid, _ = ready
    always(monkeypatch, "you")
    first = fight(client, who)["battle"]
    base, per = t.FIRST_CLEAR_COINS
    assert first["stars"] == 3 and first["rewards"]["coins"] == base + per == ledger_sum(db, pid)
    again = fight(client, who)["battle"]
    assert again["rewards"]["coins"] == t.REPLAY_COINS
    for wins, stars in ((["you", "them", "draw", "draw", "draw"], 0), (["you"] * 3, 3)):
        order = iter(wins + ["draw"] * (t.HAND - len(wins)))
        monkeypatch.setattr(battles, "judge", lambda *a, o=order: next(o))
        assert fight(client, who)["battle"]["stars"] == stars


def test_R694_a_loss_or_a_forfeit_costs_and_pays_nothing(client, db, ready, monkeypatch) -> None:
    who, pid, _ = ready
    always(monkeypatch, "them")
    assert fight(client, who)["battle"]["result"] == "lost"
    b = start(client, who)
    got = ok(client.post("/battles/forfeit", headers=who, json={"battle": b["id"]}))
    assert got["battle"]["done"] and got["battle"]["forfeit"] and got["cleared"] == {}
    assert ledger_sum(db, pid) == 0


def test_R693_an_abandoned_battle_ends_after_the_timeout(client, db, ready, later) -> None:
    who, _, _ = ready
    b = start(client, who)
    later(3600)
    assert not ok(client.get("/battles", headers=who))["battle"]["done"]
    later(t.BATTLE_TIMEOUT_HOURS * 3600)
    got = ok(client.get("/battles", headers=who))["battle"]
    assert got["id"] == b["id"] and got["done"] and got["result"] == "lost"
    assert got["rewards"]["coins"] == 0


def test_R690_the_hand_is_five_owned_cards(client, db, ready) -> None:
    who, _, seen = ready
    ids = [c.card_id for c in seen.values()]
    post = lambda cards: client.post("/battles/hand", headers=who, json={"cards": cards})  # noqa: E731
    assert post(ids[:4]).status_code == 422
    assert post([*ids[:4], ids[0]]).status_code == 422
    assert post([*ids[:4], "nobody"]).status_code == 422
    got = ok(post(ids[:5]))
    assert [c["card_id"] for c in got["hand"]] == ids[:5]
    assert [c["card_id"] for c in start(client, who)["hand"]] == ids[:5]


def test_R694_a_battle_from_before_the_new_rules_is_let_go(client, db, ready) -> None:
    who, pid, _ = ready
    db.add(BattleProgress(progress_id=pid, stars={"1": 2}, current={"stage": 2, "done": False}))
    db.commit()
    got = ok(client.get("/battles", headers=who))
    assert got["battle"] is None and got["cleared"] == {"1": 2} and got["next"] == 2
    assert start(client, who, 2)["rounds"] == []


def test_R694_stars_move_with_sign_up_and_go_with_the_account(
    client, db, ready, monkeypatch
) -> None:
    who, pid, _ = ready
    always(monkeypatch, "you")
    fight(client, who)
    five = [c["card_id"] for c in ok(client.get("/battles", headers=who))["hand"]][::-1]
    ok(client.post("/battles/hand", json={"cards": five}, headers=who))
    web = player(client, "battler")
    ok(web.post("/progress/import", json={"player": str(pid)}))
    got = ok(web.get("/battles"))
    assert got["cleared"] == {"1": 3} and [c["card_id"] for c in got["hand"]] == five
    assert web.post("/account/delete", json={"password": PASSWORD}).status_code == 204
    assert not db.scalars(select(BattleProgress)).all()


@pytest.mark.parametrize("off", ["battles", "packs", "ultimate", "squad"])
def test_R690_off_by_flag(client, monkeypatch, off) -> None:
    from app.config import FEATURES, settings

    monkeypatch.setattr(settings, "features", ",".join(f for f in FEATURES if f != off))
    assert client.get("/battles", headers={"x-player": str(uuid.uuid4())}).status_code == 404


def test_R530_stage_ten_and_an_upgraded_card_earn_achievements(
    client, db, ready, monkeypatch
) -> None:
    who, pid, seen = ready
    always(monkeypatch, "you")
    fight(client, who)
    assert "upgraded_win" not in db.get_one(PlayerProgress, pid).state.get("achievements", {})
    for c in seen.values():
        db.get_one(CardInventory, (pid, c.card_id)).level = 1
    db.commit()
    for stage in range(2, 11):
        end = fight(client, who, stage)
    assert end["battle"]["rewards"]["packs"] == ["standard"]
    have = db.get_one(PlayerProgress, pid).state["achievements"]
    assert {"stage_10", "upgraded_win"} <= set(have) and "stage_30" not in have


def test_R951_two_stats_are_offered_and_only_those_can_be_chosen(client, db, ready) -> None:
    who, _, _ = ready
    b = start(client, who)
    first, second = b["stats"]
    assert first == b["stat"] and first != second
    other = next(s for s in t.BATTLE_STATS if s not in b["stats"])
    assert lock(client, who, b, 0, stat=other).status_code == 422
    after = ok(lock(client, who, b, 0, stat=second))["battle"]
    assert after["rounds"][0]["stat"] == second
    assert first in after["stats"] and second not in after["stats"]
    end = play_out(client, who, after)["battle"]
    assert sorted(r["stat"] for r in end["rounds"]) == sorted(t.BATTLE_STATS)
    assert end["stats"] == []


def test_R953_every_kind_of_battle_is_listed_and_moves_with_sign_up(
    client, db, ready, monkeypatch
) -> None:
    who, pid, _ = ready
    always(monkeypatch, "you")
    end = fight(client, who)
    got = end["history"][0]
    assert got["kind"] == "campaign" and got["result"] == "won" and got["score"] == [5, 0]
    assert got["coins"] == end["battle"]["rewards"]["coins"]
    assert got["name"] == end["battle"]["name"] and got["card"] and got["stat"] in t.BATTLE_STATS
    for _ in range(11):
        fight(client, who)
    assert len(ok(client.get("/battles", headers=who))["history"]) == 10
    web = player(client, "keeper")
    ok(web.post("/progress/import", json={"player": str(pid)}))
    assert len(ok(web.get("/battles"))["history"]) == 10
