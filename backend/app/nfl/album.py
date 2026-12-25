"""The sticker album (R330): every catalogue card has one numbered slot.

Pages are a position group, then a series, then the player's name, so a slot stays put between
visits. A page shows names only: what a missing card is worth is not sent with its slot.
"""

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Card
from app.engine import tuning as t
from app.nfl import positions

SERIES = ("Base", "Peak Season", "Legend", "Special")


def pages(db: Session) -> list[dict[str, Any]]:
    order = [*positions.GROUPS, "Other"]
    kinds: dict[tuple[int, int], list[Card]] = {}
    for c in db.scalars(select(Card).order_by(Card.display_name, Card.card_id)):
        group = order.index(positions.group(c.position) or "Other")
        series = SERIES.index(c.card_series) if c.card_series in SERIES else len(SERIES) - 1
        kinds.setdefault((group, series), []).append(c)
    out: list[dict[str, Any]] = []
    no = 0
    for (g, s), cards in sorted(kinds.items()):
        for n, start in enumerate(range(0, len(cards), t.ALBUM_PAGE), 1):
            slots = []
            for c in cards[start : start + t.ALBUM_PAGE]:
                no += 1
                slots.append({"no": no, "card_id": c.card_id, "display_name": c.display_name,
                              "position": c.position, "team": c.team_at_edition})  # fmt: skip
            slug = SERIES[s].lower().replace(" ", "-")
            out.append({"key": f"{order[g]}-{slug}-{n}", "title": f"{order[g]}, {SERIES[s]} {n}",
                        "series": SERIES[s], "slots": slots})  # fmt: skip
    return out
