# ruff: noqa: F811
"""R692, R693: other accounts' hands, the trophy ladder, and no farming."""

from sqlalchemy import select
from test_battles import always, ok, play_out
from test_leaderboard import PASSWORD, later, player  # noqa: F401
from test_packs import catalogue, ledger_sum  # noqa: F401

from app.db.models import (
    Account,
    BattleHand,
    BattleProgress,
    BattleResult,
    CardInventory,
    PlayerProgress,
)
from app.engine import tuning as t
from app.nfl import battles


def account(client, db, catalogue, name: str):
    """A signed-in player who owns a card of every position."""
    web = player(client, name)
    ok(web.post("/squad/auto"))
    row = db.scalars(
        select(PlayerProgress)
        .join(Account, Account.id == PlayerProgress.account_id)
        .where(Account.username == name)
    ).one()
    seen: dict[str, str] = {}
    for c in catalogue:
        seen.setdefault(c.position, c.card_id)
    for card_id in seen.values():
        db.add(CardInventory(progress_id=row.id, card_id=card_id, quantity=1, source="test"))
    db.commit()
    return web, row.id


def share(web) -> None:
    """Saves the hand the player has, so others can meet it."""
    ids = [c["card_id"] for c in ok(web.get("/battles"))["hand"]]
    ok(web.post("/battles/hand", json={"cards": ids}))


def match(web) -> dict:
    return ok(web.post("/battles/match"))["battle"]


def test_R692_a_saved_hand_is_met_by_name_only(client, db, catalogue) -> None:
    alice, _ = account(client, db, catalogue, "alice_b")
    bob, bob_id = account(client, db, catalogue, "bob_b")
    alone = match(alice)
    assert alone["kind"] == "practice" and alone["name"] == "Practice opponent"
    ok(alice.post("/battles/forfeit", json={"battle": alone["id"]}))
    share(bob)
    met = match(alice)
    assert met["kind"] == "online" and met["name"] == "bob_b" and met["rounds"] == []
    assert str(bob_id) not in str(met) and "foe" not in str(met)


def test_R693_trophies_once_no_rematch_for_a_day_and_the_other_side_is_untouched(
    client, db, catalogue, monkeypatch, later
) -> None:
    alice, alice_id = account(client, db, catalogue, "alice_c")
    bob, bob_id = account(client, db, catalogue, "bob_c")
    ok(
        bob.post(
            "/battles/hand", json={"cards": [c["card_id"] for c in ok(bob.get("/battles"))["hand"]]}
        )
    )
    always(monkeypatch, "you")
    b = match(alice)
    end = play_out(alice, {}, b)
    assert end["battle"]["trophies"] == t.TROPHIES["won"]
    assert end["battle"]["rewards"]["coins"] == t.ONLINE_PAY["won"][0]
    paid = ledger_sum(db, alice_id)  # the battle, and the gift if the XP levelled the player up
    assert paid >= t.ONLINE_PAY["won"][0]
    assert ledger_sum(db, bob_id) == 0 and ok(bob.get("/battles"))["online"]["trophies"] == 0
    ladder = end["online"]
    assert (
        ladder["week"]
        == ladder["all"]
        == [{"rank": 1, "name": "alice_c", "trophies": t.TROPHIES["won"], "you": True}]
    )
    body = {"battle": b["id"], "round": 4, "card": b["hand"][0]["card_id"]}
    ok(alice.post("/battles/lock", json=body))  # a repeat
    assert len(db.scalars(select(BattleResult)).all()) == 1 and ledger_sum(db, alice_id) == paid
    assert match(alice)["kind"] == "practice"  # bob again only tomorrow
    later(8 * 86_400)
    got = ok(alice.get("/battles"))  # the practice battle has timed out
    assert got["online"]["week"] == [] and got["online"]["all"][0]["name"] == "alice_c"
    assert match(alice)["name"] == "bob_c"


def test_R692_guests_only_practise_and_an_account_leaves_with_its_rows(
    client, db, catalogue, monkeypatch
) -> None:
    bob, _ = account(client, db, catalogue, "bob_d")
    ok(
        bob.post(
            "/battles/hand", json={"cards": [c["card_id"] for c in ok(bob.get("/battles"))["hand"]]}
        )
    )
    alice, _ = account(client, db, catalogue, "alice_d")
    always(monkeypatch, "them")
    play_out(alice, {}, match(alice))
    assert bob.post("/account/delete", json={"password": PASSWORD}).status_code == 204
    assert alice.post("/account/delete", json={"password": PASSWORD}).status_code == 204
    assert not db.scalars(select(BattleHand)).all()
    assert not db.scalars(select(BattleResult)).all()


def test_R692_without_the_flag_nobody_is_met(client, db, catalogue, monkeypatch) -> None:
    from app.config import FEATURES, settings

    bob, _ = account(client, db, catalogue, "bob_e")
    ok(
        bob.post(
            "/battles/hand", json={"cards": [c["card_id"] for c in ok(bob.get("/battles"))["hand"]]}
        )
    )
    alice, _ = account(client, db, catalogue, "alice_e")
    monkeypatch.setattr(settings, "features", ",".join(f for f in FEATURES if f != "pvp"))
    assert match(alice)["kind"] == "practice"
    assert ok(alice.get("/battles"))["online"] is None


def test_R693_a_lock_after_the_timeout_keeps_the_timeout(client, db, catalogue, later) -> None:
    alice, _ = account(client, db, catalogue, "alice_e")
    b = match(alice)
    later(t.BATTLE_TIMEOUT_HOURS * 3600 + 1)
    late = {"battle": b["id"], "round": 0, "card": b["hand"][0]["card_id"]}
    assert alice.post("/battles/lock", json=late).status_code == 409
    now = db.scalars(select(BattleProgress)).one().current
    assert now["done"] and now["result"] == "lost" and now["rounds"] == []


def test_R693_a_pack_for_every_fifth_online_win(client, db, catalogue, monkeypatch) -> None:
    monkeypatch.setattr(t, "WINS_PER_PACK", 1)
    bob, _ = account(client, db, catalogue, "bob_f")
    share(bob)
    alice, _ = account(client, db, catalogue, "alice_f")
    always(monkeypatch, "you")
    end = play_out(alice, {}, match(alice))
    assert end["battle"]["rewards"]["packs"] == [t.ONLINE_PACK]


def test_R692_before_the_migration_everyone_practises(client, db, catalogue, monkeypatch) -> None:
    monkeypatch.setattr(battles, "_online", lambda db: False)
    alice, _ = account(client, db, catalogue, "alice_g")
    share(alice)
    assert match(alice)["kind"] == "practice"
    assert ok(alice.get("/battles"))["online"]["week"] == []


def test_R852_recent_battles_list_names_and_results_only(
    client, db, catalogue, monkeypatch
) -> None:
    alice, _ = account(client, db, catalogue, "alice_r")
    bob, bob_id = account(client, db, catalogue, "bob_r")
    share(bob)
    always(monkeypatch, "you")
    play_out(alice, {}, match(alice))
    (got,) = ok(alice.get("/battles"))["online"]["recent"]
    assert (got["name"], got["result"], got["trophies"]) == ("bob_r", "won", t.TROPHIES["won"])
    assert set(got) == {"name", "result", "trophies", "day"} and str(bob_id) not in str(got)
    assert ok(bob.get("/battles"))["online"]["recent"] == []


def test_R953_a_deleted_rival_leaves_no_name_in_the_history(
    client, db, catalogue, monkeypatch
) -> None:
    alice, _ = account(client, db, catalogue, "alice_h")
    bob, bob_id = account(client, db, catalogue, "bob_h")
    share(bob)
    always(monkeypatch, "you")
    play_out(alice, {}, match(alice))
    (got,) = ok(alice.get("/battles"))["history"]
    assert got["name"] == "bob_h" and str(bob_id) not in str(got)
    gone = bob.post("/account/delete", json={"password": PASSWORD})
    assert gone.status_code == 204
    (got,) = ok(alice.get("/battles"))["history"]
    assert got["name"] == "A former player"
