from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import CardPhoto, Player
from app.nfl.pictures import pictures
from ingest.load import drop_portraits

OTHER = "https://upload.wikimedia.org/portrait.jpg"
ROOT = Path(__file__).resolve().parents[2]


def _portrait(db: Session, pid: str) -> None:
    db.add(CardPhoto(player_id=pid, url=OTHER, author="A", license="CC BY 4.0", page_url=OTHER))
    db.flush()


def test_R1141_R1003_each_player_gets_their_own_headshot_or_nothing(
    db: Session, client: TestClient
) -> None:
    has, other, none = db.scalars(
        select(Player).where(Player.headshot_url.is_not(None)).limit(3)
    ).all()
    head, other_head = has.headshot_url, other.headshot_url
    assert head != other_head
    none.headshot_url = None
    _portrait(db, none.player_id)  # an old row from an earlier release is never shown
    got = pictures(db, [has.player_id, other.player_id, none.player_id])
    assert got[other.player_id]["picture"] == other_head
    assert got[has.player_id]["picture"] == head
    assert got[none.player_id]["picture"] is None
    shown = client.get(f"/players/{none.player_id}")
    assert shown.json()["headshot_url"] is None and OTHER not in shown.text


def test_R1141_no_code_path_reads_another_picture_source() -> None:
    """Only the model and the ingest cleanup may name the old portrait table."""
    words = ("CardPhoto", "card_photos", "wikimedia")
    found = {
        p.relative_to(ROOT).as_posix()
        for folder in ("app", "ingest")
        for p in (ROOT / folder).rglob("*.py")
        if any(w in p.read_text(encoding="utf-8") for w in words)
    }
    assert found == {"app/db/models.py", "ingest/load.py"}


def test_R1142_ingest_removes_the_old_portrait_links(db: Session) -> None:
    _portrait(db, db.scalars(select(Player.player_id).limit(1)).one())
    drop_portraits(db.connection())
    assert db.scalar(select(func.count()).select_from(CardPhoto)) == 0
