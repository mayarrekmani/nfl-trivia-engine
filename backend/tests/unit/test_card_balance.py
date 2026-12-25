"""R937: no card is best at everything unless its rarity says so. Read from the committed cards."""

import json
from pathlib import Path

CARDS = Path(__file__).parents[2] / "catalogue" / "cards.json"


def test_R937_no_card_is_good_at_everything_below_rare_and_none_is_near_perfect() -> None:
    data = json.loads(CARDS.read_text(encoding="utf-8"))
    cards = data if isinstance(data, list) else data["cards"]
    assert len(cards) > 400
    for c in cards:
        worst = min(c["inputs"]["stats"].values())
        assert worst < 90, c["card_id"]
        assert worst < 80 or c["rarity"] in ("Rare", "Elite", "Iconic"), c["card_id"]
