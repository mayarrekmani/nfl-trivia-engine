# ruff: noqa: F811
"""R931, R933: purchases at once cannot overspend, and each balance is the sum of its ledger."""

import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import date

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session
from test_leaderboard import later, player  # noqa: F401
from test_packs import buy, catalogue, fund, ledger_sum  # noqa: F401
from test_progress import answered, claim, me

from app.db.models import Card, CardInventory, PackOpening, PlayerProgress, WalletEntry
from app.engine import progress
from app.engine import tuning as t
from catalogue.build import build


def test_R931_parallel_purchases_cannot_overspend(committing_app, league_engine) -> None:
    who = me()
    pid = uuid.UUID(who["x-player"])
    try:
        with Session(league_engine) as db:
            for c in build(db.connection()):
                db.add(Card(**{k: v for k, v in c.items() if k != "team"}))
            db.add(PlayerProgress(id=pid, state=progress.new_state()))
            db.flush()
            db.add(WalletEntry(progress_id=pid, amount=150, reason="round", ref="seed",
                               day=date(2026, 1, 1)))  # fmt: skip
            db.commit()
        keys = [str(uuid.uuid4()) for _ in range(3)] * 2  # three buys, each sent twice
        with ThreadPoolExecutor(6) as ex:
            got = list(ex.map(lambda k: buy(committing_app(), who, key=k), keys))
        assert sorted(r.status_code for r in got) == [200, 200, 402, 402, 402, 402]
        with Session(league_engine) as db:
            assert ledger_sum(db, pid) == 50
            assert db.scalar(select(func.count()).select_from(PackOpening)) == 1
    finally:
        with league_engine.begin() as c:
            for table in ("card_inventory", "pack_openings", "wallet_ledger"):
                c.execute(text(f"DELETE FROM {table} WHERE progress_id = '{pid}'"))
            c.execute(text(f"DELETE FROM player_progress WHERE id = '{pid}'"))
            c.execute(text("DELETE FROM cards"))


def test_R931_every_balance_reconciles_with_its_ledger(client, db, later, catalogue) -> None:
    for coins in (0, 100, 450, 900):
        who = me()
        claim(client, answered(client, db, later), who)  # earned by playing
        pid = fund(db, who, coins)
        expected = ledger_sum(db, pid)
        assert expected > coins
        for pack in ("premium", "standard", "standard", "legend"):
            if buy(client, who, pack).status_code == 200:
                expected -= t.PACKS[pack]["price"]
        card = db.scalars(select(CardInventory).where(CardInventory.progress_id == pid)).first()
        if card and expected >= t.UPGRADE_COINS[0]:
            row = db.get_one(PlayerProgress, pid)
            row.state = row.state | {"training": t.UPGRADE_POINTS[0]}
            db.commit()
            up = client.post(
                f"/ultimate/cards/{card.card_id}/upgrade", json={"to_level": 1}, headers=who
            )
            assert up.status_code == 200, up.text
            expected -= t.UPGRADE_COINS[0]
        coins_shown = client.get("/packs", headers=who).json()["coins"]
        q = select(func.coalesce(func.sum(WalletEntry.amount), 0))
        # a lucky pack can finish an album page, which pays on top of the prices
        pages = db.scalar(q.where(WalletEntry.progress_id == pid, WalletEntry.reason == "page"))
        assert ledger_sum(db, pid) == coins_shown == expected + pages
    bought = 0
    for row in db.scalars(select(PlayerProgress)):
        entries = list(db.scalars(select(WalletEntry).where(WalletEntry.progress_id == row.id)))
        assert sum(e.amount for e in entries) >= 0
        paid = {e.ref: -e.amount for e in entries if e.reason == "pack"}
        opened = db.scalars(select(PackOpening).where(PackOpening.progress_id == row.id))
        assert paid == {o.idem_key: t.PACKS[o.pack]["price"] for o in opened}
        bought += len(paid)
    assert bought >= 4


def test_R933_a_paid_pack_can_be_fetched_again_and_costs_nothing(
    client, db: Session, catalogue
) -> None:
    who, key = me(), str(uuid.uuid4())
    pid = fund(db, who, 250)
    assert client.get(f"/packs/opening/{key}", headers=who).status_code == 404
    bought = buy(client, who, key=key).json()
    for _ in range(2):
        again = client.get(f"/packs/opening/{key}", headers=who).json()
        assert [c["card_id"] for c in again["cards"]] == [c["card_id"] for c in bought["cards"]]
    assert ledger_sum(db, pid) == 150
    assert client.get(f"/packs/opening/{key}", headers=me()).status_code == 404
