"""R307: the pack reveal, the collection (which the Hall of Fame also reads) and the card page
show the one catalogue card."""

from test_inventory import catalogue, starter  # noqa: F401
from test_progress import me

FIELDS = ("card_id", "player_id", "display_name", "rating", "rarity", "series", "season_year")


def test_R307_reveal_collection_and_card_page_agree(client, catalogue) -> None:  # noqa: F811
    who = me()
    revealed = client.post("/packs/open/starter", headers=who).json()["cards"]
    held = {c["card_id"]: c for c in starter(client, who)["cards"]}
    assert revealed
    for card in revealed:
        want = {k: card[k] for k in FIELDS}
        page = client.get(f"/ultimate/cards/{card['card_id']}").json()
        assert {k: held[card["card_id"]][k] for k in FIELDS} == want
        assert {k: page[k] for k in FIELDS} == want


def test_R672_the_collection_sends_each_owned_cards_picture(client, catalogue) -> None:  # noqa: F811
    who = me()
    client.post("/packs/open/starter", headers=who)
    for held in starter(client, who)["cards"]:
        page = client.get(f"/ultimate/cards/{held['card_id']}").json()
        want = page["photo"]["url"] if page["photo"] else page["headshot"]
        assert held["picture"] == want
        assert {"credit", "credit_url"} <= held.keys()
