# ruff: noqa: F811
"""R330: the Collection album's pages, and the one-time coin reward for a finished page."""

from sqlalchemy import func, select
from test_packs import catalogue  # noqa: F401
from test_upgrades import own, setup

from app.db.models import CardInventory, WalletEntry
from app.engine import tuning as t


def book(client, who):
    return client.post("/ultimate/collection", headers=who).json()


def test_R330_every_card_has_one_numbered_slot_on_a_page_of_its_own_kind(
    client, db, catalogue
) -> None:
    who, _, _ = setup(db, catalogue, coins=0)
    pages = book(client, who)["pages"]
    slots = [s for p in pages for s in p["slots"]]
    assert sorted(s["card_id"] for s in slots) == sorted(c.card_id for c in catalogue)
    assert [s["no"] for s in slots] == list(range(1, len(catalogue) + 1))
    by_id = {c.card_id: c for c in catalogue}
    for p in pages:
        assert 1 <= len(p["slots"]) <= t.ALBUM_PAGE
        assert {by_id[s["card_id"]].card_series for s in p["slots"]} == {p["series"]}
    # a missing card's rating and rarity are not part of its slot
    assert set(slots[0]) == {"no", "card_id", "display_name", "position", "team"}


def test_R330_a_finished_page_pays_coins_once_and_never_a_card(client, db, catalogue) -> None:
    who, pid, _ = setup(db, catalogue, coins=0)
    page = book(client, who)["pages"][0]
    by_id = {c.card_id: c for c in catalogue}
    for s in page["slots"][:-1]:
        own(db, pid, by_id[s["card_id"]])
    assert page["title"] not in book(client, who)["rewards"]["pages"]
    own(db, pid, by_id[page["slots"][-1]["card_id"]])
    assert page["title"] in book(client, who)["rewards"]["pages"]
    assert book(client, who)["rewards"]["pages"] == []
    paid = db.scalars(select(WalletEntry.amount).where(WalletEntry.reason == "page")).all()
    assert paid == [t.ALBUM_SLOT_COINS * len(page["slots"])]
    assert db.scalar(select(func.sum(CardInventory.quantity))) == len(page["slots"])
