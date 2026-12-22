# ruff: noqa: F811
"""R325: XP for naming a player whose card you own. Server only, capped, never on a board."""

import pytest
from test_dreamteam import start as lineup
from test_giveup import fill
from test_inventory import _clone, book, catalogue  # noqa: F401
from test_leaderboard import later, player, target  # noqa: F401
from test_progress import answered, claim, me

from app.db.models import Card, PlayerProgress, UserAnswer
from app.engine import tuning as t


def owns(
    db, who: dict[str, str], pid: str, base: Card, rarity: str = "Iconic", key="bonus"
) -> None:
    from app.db.models import CardInventory

    db.add(Card(**{**_clone(base), "card_id": key, "player_id": pid, "rarity": rarity}))
    if db.get(PlayerProgress, who["x-player"]) is None:
        db.add(PlayerProgress(id=who["x-player"], state=_state()))
    db.flush()
    db.add(CardInventory(progress_id=who["x-player"], card_id=key, source="pack"))
    db.flush()


def _state() -> dict:
    from app.engine import progress

    return progress.new_state() | {"starter": True}


def round_for(client, db, later, who, base, rarity="Iconic", right=True, key="bonus") -> tuple:
    cid = answered(client, db, later, right=right)
    owns(db, who, target(db, cid), base, rarity, key)
    return cid, claim(client, cid, who, card_bonus=999)


def test_R325_owned_and_correct_pays_by_the_best_rarity(client, db, later, catalogue) -> None:
    who = me()
    cid, got = round_for(client, db, later, who, catalogue[0], "Rare")
    assert [b["xp"] for b in got["card_bonus"]] == [t.CARD_BONUS["Rare"]]
    assert got["progress"]["xp"] == got["xp"] + t.CARD_BONUS["Rare"]
    assert got["coins"] == round(got["xp"] * t.COIN_RATE)  # the bonus never turns into coins
    mine = book(client, who)["cards"]
    assert next(c for c in mine if c["card_id"] == "bonus")["used"] == 1
    assert claim(client, cid, who)["card_bonus"] == []  # once


def test_R325_no_bonus_without_the_card_or_for_a_miss(client, db, later, catalogue) -> None:
    assert claim(client, answered(client, db, later), me())["card_bonus"] == []
    who = me()
    cid, _ = answered(client, db, later, right=False), None
    owns(db, who, target(db, cid), catalogue[0])
    client.post("/game/reveal", json={"challenge_id": cid})
    assert claim(client, cid, who)["card_bonus"] == []


def test_R325_the_daily_and_round_caps_hold(
    client, db, later, catalogue, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(t, "CARD_BONUS_ROUND_CAP", 20)
    monkeypatch.setattr(t, "CARD_BONUS_DAILY_CAP", 25)
    who, paid = me(), []
    for i in range(3):
        _, got = round_for(client, db, later, who, catalogue[0], key=f"bonus-{i}")
        paid.append(sum(b["xp"] for b in got["card_bonus"]))
    assert paid[0] == 20 and sum(paid) <= 25


def test_R325_a_given_up_lineup_pays_no_bonus(client, db, later, catalogue) -> None:
    who = me()
    ch = lineup(client)
    later()
    fill(client, db, ch, ["QB"])
    client.post("/dreamteam/finish", json={"challenge_id": ch["challenge_id"]})
    pid = db.query(UserAnswer.player_id).filter_by(question_id=ch["challenge_id"]).scalar()
    owns(db, who, pid, catalogue[0])
    assert claim(client, ch["challenge_id"], who)["card_bonus"] == []


def test_R325_the_bonus_never_reaches_a_leaderboard(client, db, later, catalogue) -> None:
    web = player(client, "Owner_1")
    cid = answered(web, db, later)
    row = db.query(PlayerProgress).filter(PlayerProgress.account_id.is_not(None)).first()
    if row is None:
        web.post("/ultimate/collection")
        row = db.query(PlayerProgress).filter(PlayerProgress.account_id.is_not(None)).one()
    owns(db, {"x-player": str(row.id)}, target(db, cid), catalogue[0])
    before = web.get("/boards", params={"mode": "player_identification"}).json()
    assert claim(web, cid)["card_bonus"]
    assert web.get("/boards", params={"mode": "player_identification"}).json() == before


def test_R325_the_badge_list_is_only_what_is_owned(client, db, catalogue) -> None:
    who = me()
    assert client.get("/ultimate/owned", headers=who).json() == []
    owns(db, who, catalogue[0].player_id, catalogue[0])
    assert client.get("/ultimate/owned", headers=who).json() == [catalogue[0].player_id]
