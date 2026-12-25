# ruff: noqa: F811
"""R230-R232: coins come from paid rounds and add up to the ledger; packs are honest, atomic and
safe to repeat."""

import random
import uuid
from datetime import date
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from test_leaderboard import later, player  # noqa: F401
from test_progress import answered, claim, me

from app.config import settings
from app.db.models import Card, CardInventory, PackOpening, PlayerProgress, WalletEntry
from app.engine import clock
from app.engine import daily as calendar
from app.engine import tuning as t
from app.nfl import inventory, packs
from catalogue.build import build


@pytest.fixture
def catalogue(db: Session) -> list[Card]:
    for c in build(db.connection()):
        db.add(Card(**{k: v for k, v in c.items() if k != "team"}))
    db.commit()  # as a request does, so a later rollback keeps the setup
    return list(db.scalars(select(Card)))


def fund(db: Session, who: dict[str, str], coins: int) -> uuid.UUID:
    pid = uuid.UUID(who["x-player"])
    if db.get(PlayerProgress, pid) is None:
        from app.engine import progress

        db.add(PlayerProgress(id=pid, state=progress.new_state()))
        db.flush()
    db.add(WalletEntry(progress_id=pid, amount=coins, reason="round", ref=str(uuid.uuid4()),
                       day=date(2026, 1, 1)))  # fmt: skip
    db.commit()
    return pid


def buy(client: TestClient, who: dict[str, str], pack="standard", key: str | None = None, **body):
    h = {**who, "idempotency-key": key or str(uuid.uuid4())}
    return client.post(f"/packs/{pack}/buy", headers=h, json=body)


def ledger_sum(db: Session, pid: uuid.UUID) -> int:
    return db.scalar(
        select(func.coalesce(func.sum(WalletEntry.amount), 0)).where(WalletEntry.progress_id == pid)
    )


def test_R230_a_paid_round_earns_coins_once_and_the_balance_is_the_ledger(
    client, db, later
) -> None:  # noqa: F811
    who = me()
    got = claim(client, answered(client, db, later), who)
    assert got["coins"] == round(got["xp"] * t.COIN_RATE) > 0
    pid = uuid.UUID(who["x-player"])
    gift = sum(g["coins"] for g in got["gifts"])  # R602
    assert client.get("/packs", headers=who).json()["coins"] == got["coins"] + gift
    assert ledger_sum(db, pid) == got["coins"] + gift


def test_R230_a_miss_or_a_replay_earns_no_extra(client, db, later) -> None:  # noqa: F811
    who = me()
    cid = answered(client, db, later)
    first = claim(client, cid, who)["coins_total"]
    assert claim(client, cid, who)["coins"] == 0
    assert client.get("/packs", headers=who).json()["coins"] == first


def test_R601_coins_have_no_daily_cap(client, db, later) -> None:  # noqa: F811
    who = me()
    pid = uuid.UUID(who["x-player"])
    claim(client, answered(client, db, later), who)
    packs.earn(db, pid, 100_000, "big", calendar.puzzle_date(clock.now()))
    got = claim(client, answered(client, db, later), who)
    assert got["coins"] > 0 and "coins_left" not in got
    shop = client.get("/packs", headers=who).json()
    assert shop["coins"] > 20_000 and "cap" not in shop


def test_R231_the_shop_shows_price_size_guarantee_and_odds_that_add_up(client) -> None:
    shop = client.get("/packs", headers=me()).json()["packs"]
    assert [p["pack"] for p in shop] == [k for k, v in t.PACKS.items() if v["price"] is not None]
    for p in shop:
        assert p["price"] > 0 and p["size"] >= 3 and p["guarantee"]
        assert sum(p["odds"]) == pytest.approx(100) and sum(p["first_card_odds"]) == pytest.approx(
            100
        )
        assert len(p["odds"]) == len(t.RARITIES)


def test_R703_the_ultimate_pack_is_far_better_than_standard_and_not_sold(client, db) -> None:
    ultimate, standard = t.PACKS["ultimate"], t.PACKS["standard"]
    assert ultimate["price"] is None and ultimate["size"] == 5 and ultimate["min"] == "Elite"
    assert ultimate["odds"] == (0, 15, 40, 33, 12)
    assert sum(ultimate["odds"][3:]) > 10 * sum(standard["odds"][3:])
    who = me()
    fund(db, who, 10_000)
    assert buy(client, who, "ultimate").status_code == 404


def _pool(n: int = 40) -> list[SimpleNamespace]:
    return [SimpleNamespace(card_id=f"{r}{i}", rarity=r) for r in t.RARITIES for i in range(n)]


@pytest.mark.parametrize("pack", list(t.PACKS))
def test_R231_odds_hold_over_a_large_sample(pack: str) -> None:
    rng, pool = random.Random(7), _pool()
    rarity = {c.card_id: c.rarity for c in pool}
    first, rest = [], []
    for _ in range(20_000):
        ids = packs.draw(pack, pool, rng)  # type: ignore[arg-type]
        first.append(rarity[ids[0]])
        rest += [rarity[i] for i in ids[1:]]
    p = t.PACKS[pack]
    floor = t.RARITIES.index(p["min"])
    assert all(t.RARITIES.index(r) >= floor for r in first)
    for i, r in enumerate(t.RARITIES):
        assert 100 * rest.count(r) / len(rest) == pytest.approx(p["odds"][i], abs=0.8)
        want = 100 * (p["odds"][i] if i >= floor else 0) / sum(p["odds"][floor:])
        assert 100 * first.count(r) / len(first) == pytest.approx(want, abs=0.8)


def test_R232_a_purchase_charges_once_and_grants_catalogue_cards(client, db, catalogue) -> None:
    who = me()
    pid = fund(db, who, 250)
    got = buy(client, who, "standard", price=0, card_ids=["x"], rating=99)  # tampering is ignored
    assert got.status_code == 200, got.text
    body = got.json()
    assert body["coins"] == 150 == ledger_sum(db, pid)
    assert len(body["cards"]) == t.PACKS["standard"]["size"]
    ids = {c.card_id for c in catalogue}
    assert all(c["card_id"] in ids for c in body["cards"])
    owned = db.scalars(select(CardInventory).where(CardInventory.progress_id == pid)).all()
    assert sum(i.quantity for i in owned) == len(body["cards"])
    assert {i.source for i in owned} == {"pack"}


def test_R232_a_replayed_key_changes_nothing(client, db, catalogue) -> None:
    who = me()
    pid = fund(db, who, 500)
    key = str(uuid.uuid4())
    a = buy(client, who, "standard", key).json()
    b = buy(client, who, "standard", key).json()
    assert b["replay"] and [c["card_id"] for c in a["cards"]] == [c["card_id"] for c in b["cards"]]
    assert ledger_sum(db, pid) == 400
    assert db.scalar(select(func.count()).select_from(PackOpening)) == 1
    assert buy(client, who, "premium", key).status_code == 409


def test_R232_not_enough_coins_buys_nothing(client, db, catalogue) -> None:
    who = me()
    pid = fund(db, who, 99)
    assert buy(client, who, "standard").status_code == 402
    assert ledger_sum(db, pid) == 99
    assert db.scalars(select(CardInventory).where(CardInventory.progress_id == pid)).all() == []


def test_R232_a_failure_midway_takes_no_coins_and_grants_no_cards(
    db, catalogue, monkeypatch
) -> None:
    who = me()
    pid = fund(db, who, 300)
    row = db.get(PlayerProgress, pid)

    def boom(*_a, **_k) -> None:
        raise RuntimeError("disk full")

    monkeypatch.setattr(inventory, "grant", boom)
    with pytest.raises(RuntimeError):
        packs.buy(db, row.id, "standard", "k" * 12, date(2026, 1, 2))
    db.rollback()  # what the route does on any failure
    assert ledger_sum(db, pid) == 300
    assert db.get(PackOpening, (pid, "k" * 12)) is None


def test_R232_bad_requests(client, db, catalogue) -> None:
    who = me()
    fund(db, who, 500)
    assert buy(client, who, "gold").status_code == 404
    assert client.post("/packs/standard/buy", headers=who).status_code == 422


def test_R231_the_legend_pack_holds_only_legends(client, db, catalogue) -> None:
    if not any(c.card_series == "Legend" and c.rarity in ("Elite", "Iconic") for c in catalogue):
        pytest.skip("the test league has no Elite Legend")
    who = me()
    fund(db, who, 500)
    cards = buy(client, who, "legend").json()["cards"]
    assert {c["series"] for c in cards} == {"Legend"}


def test_R230_packs_follow_a_sign_up(client, db, catalogue) -> None:
    anon = me()
    fund(db, anon, 300)
    buy(client, anon, "standard")
    web = player(client, "Spender")
    assert web.post("/progress/import", json={"player": anon["x-player"]}).status_code == 200
    assert web.get("/packs").json()["coins"] == 200


def test_R230_off_by_flag(client, monkeypatch) -> None:
    monkeypatch.setattr(settings, "features", "arcade")
    assert client.get("/packs", headers=me()).status_code == 404


def test_R62_deleting_an_account_removes_its_coins_cards_and_packs(client, db, catalogue) -> None:
    web = player(client, "Leaver")
    assert web.post("/packs/open/starter").status_code == 200
    pid = db.scalar(select(PlayerProgress.id).where(PlayerProgress.account_id.is_not(None)))
    db.add(WalletEntry(progress_id=pid, amount=500, reason="round", ref="r", day=date(2026, 1, 1)))
    db.commit()
    assert web.post("/packs/standard/buy", headers={"idempotency-key": "k" * 12}).status_code == 200
    body = {"password": "correct horse battery"}
    assert web.post("/account/delete", json=body).status_code == 204
    for model in (CardInventory, WalletEntry, PackOpening):
        assert db.scalar(select(func.count()).select_from(model)) == 0


def test_R831_R832_the_opening_says_what_is_new_and_what_a_duplicate_is_worth(
    client, db, catalogue
) -> None:
    who = {"x-player": str(uuid.uuid4())}
    pid = fund(db, who, 2000)
    first = buy(client, who).json()
    assert [c["new"] for c in first["cards"]] == [True] * 3  # nothing was owned
    assert first["total"] == len(catalogue) and first["owned"] == 3
    # own the whole catalogue: every further card is a duplicate
    inventory.grant(db, pid, [c.card_id for c in catalogue], "pack")
    db.commit()
    key = str(uuid.uuid4())
    for card in buy(client, who, key=key).json()["cards"]:
        assert card["new"] is False
        assert card["points"] == t.TRAINING_POINTS[t.RARITIES.index(card["rarity"])]
    assert "new" not in buy(client, who, key=key).json()["cards"][0]  # a replay claims nothing
