"""R317: suggestions rank the exact name first, then names that start with it, then the rest."""

from sqlalchemy.orm import Session

from app.db.models import Player, PlayerAlias
from app.nfl import players
from app.nfl.names import normalize, strip_suffix


def add(db: Session, pid: str, name: str, last: int) -> None:
    db.add(Player(player_id=pid, display_name=name, first_season=2005, last_season=last))
    db.flush()
    for form in {normalize(name), strip_suffix(normalize(name))}:
        db.add(PlayerAlias(player_id=pid, alias=name, normalized=form))


def test_R317_exact_then_prefix_then_later_words(db: Session) -> None:
    add(db, "q-jr", "Quim Zorro Jr.", 2025)
    add(db, "q-longer", "Quim Zorrosen", 2024)
    add(db, "q-exact", "Quim Zorro", 2020)
    add(db, "q-mid", "Al Quim Zorro", 2025)
    db.flush()
    got = [p.player_id for p in players.search(db, "quim zorro")]
    assert got == ["q-exact", "q-jr", "q-longer", "q-mid"]
