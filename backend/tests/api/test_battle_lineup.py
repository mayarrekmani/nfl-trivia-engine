# ruff: noqa: F811
"""R1022, R1023, R1025: one saved squad, the hand that follows it, and nothing of the rival's."""

from sqlalchemy import select
from test_battles import lock, ok, ready, start  # noqa: F401
from test_leaderboard import player
from test_packs import catalogue  # noqa: F401

from app.db.models import BattleHand, BattleProgress, CardInventory


def hand(client, who) -> list[str]:
    return [c["card_id"] for c in ok(client.get("/battles", headers=who))["hand"]]


def owned(db, pid) -> set[str]:
    return set(db.scalars(select(CardInventory.card_id).where(CardInventory.progress_id == pid)))


def test_R1023_a_changed_squad_picks_the_hand_again(client, ready) -> None:
    who, _, seen = ready
    worst = [c.card_id for c in sorted(seen.values(), key=lambda c: c.overall_rating)[:5]]
    ok(client.post("/battles/hand", headers=who, json={"cards": worst}))
    assert set(hand(client, who)) == set(worst)
    squad = ok(client.post("/squad/auto", headers=who))
    mine = {s["card"]["card_id"] for s in squad["slots"] if s["card"]}
    assert set(hand(client, who)) <= mine or mine <= set(hand(client, who))


def test_R1023_the_best_five_can_be_asked_for_again(client, ready) -> None:
    who, _, seen = ready
    best = hand(client, who)
    other = [c.card_id for c in sorted(seen.values(), key=lambda c: c.overall_rating)[:5]]
    ok(client.post("/battles/hand", headers=who, json={"cards": other}))
    ok(client.post("/battles/hand", headers=who, json={"cards": []}))
    assert hand(client, who) == best


def test_R1025_lineup_requests_show_nothing_of_the_rival(client, db, ready) -> None:
    who, pid, _ = ready
    b = start(client, who)
    first = ok(lock(client, who, b, 0))["battle"]["rounds"][0]["theirs"]["card_id"]
    foe = {c["card_id"] for c in db.get_one(BattleProgress, pid).current["foe"]} - {first}
    mine = {c["card_id"] for c in b["hand"]}
    for call in (
        client.post("/squad/auto", headers=who),
        client.get("/squad", headers=who),
        client.post("/battles/hand", headers=who, json={"cards": []}),
    ):
        assert call.status_code == 200
        hidden = foe - mine - owned(db, pid)
        assert hidden and not any(cid in call.text for cid in hidden)
    # the open battle keeps the hand it started with
    assert {c["card_id"] for c in ok(client.get("/battles", headers=who))["battle"]["hand"]} == mine


def test_R1023_rivals_meet_the_hand_that_follows_the_squad(client, db, ready) -> None:
    _, pid, _ = ready
    web = player(client, "captain")
    ok(web.post("/progress/import", json={"player": str(pid)}))
    ok(web.post("/squad/auto"))
    now = [c["card_id"] for c in ok(web.get("/battles"))["hand"]]
    stored = db.scalars(select(BattleHand)).one()
    assert [c["card_id"] for c in stored.cards] == now
