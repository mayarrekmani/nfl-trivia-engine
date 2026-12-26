"""R220-R224: cards are separate from players, rated by one documented formula, and described
only from stored data."""

from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.db.models import Card, CardPhoto, Player
from app.engine import tuning as t
from app.nfl import cardview
from catalogue import rating
from catalogue.build import build, validate
from photos.licenses import is_free


def _cards(db: Session) -> list[dict]:
    return build(db.connection())


def test_R220_catalogue_is_valid_and_repeatable(db: Session) -> None:
    a = _cards(db)
    assert a and validate(a) == []
    assert a == _cards(db)
    assert len({c["card_id"] for c in a}) == len(a)


def test_R220_one_player_can_hold_several_cards(db: Session) -> None:
    a = _cards(db)
    pid = a[0]["player_id"]
    twin = dict(a[0], card_id=a[0]["card_id"] + "x", card_series="Peak Season")
    assert validate([a[0], twin]) == []
    assert pid == twin["player_id"]


def test_R221_R309_ratings_are_custom_v2_with_six_attributes(db: Session) -> None:
    for c in _cards(db):
        assert c["rating_source"] == "custom"
        assert c["rating_formula_version"] == t.RATING_VERSION
        assert 0 <= c["overall_rating"] <= 99
        assert len(c["attributes"]) == 6
        assert all(1 <= a["value"] <= 99 for a in c["attributes"])
        assert c["inputs"]["games"] > 0


def test_R221_R309_rarity_follows_the_rating() -> None:
    got = [t.RARITIES.index(rating.rarity(n)) for n in range(55, 100)]
    assert got == sorted(got) and got[0] == 0 and got[-1] == len(t.RARITIES) - 1


def test_R309_a_rebuild_keeps_every_card_id(db: Session) -> None:
    first = _cards(db)
    again = build(db.connection(), [dict(c, overall_rating=1) for c in first])
    assert {c["card_id"] for c in first} <= {c["card_id"] for c in again}
    assert all(c["overall_rating"] >= t.RATING_BASE for c in again)  # re-rated, not copied


def test_R223_card_detail_comes_from_stored_rows(db: Session, client: TestClient) -> None:
    c = _cards(db)[0]
    db.add(Card(**{k: v for k, v in c.items() if k != "team"}))
    db.flush()
    body = client.get(f"/ultimate/cards/{c['card_id']}").json()
    p = db.get(Player, c["player_id"])
    assert body["display_name"] == p.display_name
    stored = db.execute(
        text("SELECT COALESCE(SUM(games), 0) FROM player_season_stats "
             "WHERE player_id = :p AND season_type = 'REG'"),
        {"p": p.player_id},
    ).scalar_one()  # fmt: skip
    games = next(x["value"] for x in body["career_line"] if x["label"] == "Games")
    assert games == stored
    assert p.display_name in body["history"]
    assert body["formula"] == f"Custom rating {t.RATING_VERSION}"
    assert body["photo"] is None
    assert [r["season"] for r in body["table"]] == sorted(r["season"] for r in body["table"])


def test_R224_photo_licences_must_be_free() -> None:
    for ok in ("CC BY 2.0", "CC BY-SA 4.0", "CC0", "Public domain", "CC BY-SA 3.0 de"):
        assert is_free(ok), ok
    for bad in ("", "Fair use", "CC BY-NC 2.0", "CC BY-ND 4.0", "All rights reserved", "Unknown"):
        assert not is_free(bad), bad


def test_R224_photo_credit_reaches_the_card(db: Session, client: TestClient) -> None:
    c = _cards(db)[0]
    db.add(Card(**{k: v for k, v in c.items() if k != "team"}))
    db.add(
        CardPhoto(
            player_id=c["player_id"],
            url="https://upload.wikimedia.org/x.jpg",
            author="A. Person",
            license="CC BY 2.0",
            page_url="https://commons.wikimedia.org/x",
        )
    )
    db.get_one(Player, c["player_id"]).headshot_url = None  # the headshot comes first (R1001)
    db.flush()
    photo = client.get(f"/ultimate/cards/{c['card_id']}").json()["photo"]
    assert photo["author"] == "A. Person" and photo["license"] == "CC BY 2.0"


def test_R220_unknown_card_is_404(client: TestClient) -> None:
    assert client.get("/ultimate/cards/nope").status_code == 404


def test_R220_catalogue_lists_every_card(db: Session, client: TestClient) -> None:
    cards = _cards(db)[:3]
    for c in cards:
        db.add(Card(**{k: v for k, v in c.items() if k != "team"}))
    db.flush()
    n = db.scalar(select(text("count(*)")).select_from(Card))
    assert len(client.get("/ultimate/cards").json()) == n


def test_R321_a_franchise_is_named_as_it_was_in_the_season_shown() -> None:
    name = cardview.franchise_name
    assert name("LAC", "Los Angeles Chargers", 2006) == "San Diego Chargers"
    assert name("LAC", "Los Angeles Chargers", 2017) == "Los Angeles Chargers"
    assert name("LV", "Las Vegas Raiders", 2019) == "Oakland Raiders"
    assert name("LA", "Los Angeles Rams", 2015) == "St. Louis Rams"
    assert name("WAS", "Washington Commanders", 2021) == "Washington"
    assert name("KC", "Kansas City Chiefs", 2006) == "Kansas City Chiefs"
