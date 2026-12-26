import csv
import json
from datetime import date

import httpx
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

import photos.__main__ as script
from app.db.models import CardPhoto, Player
from app.nfl.pictures import pictures
from photos.licenses import is_free

PORTRAIT = "https://upload.wikimedia.org/portrait.jpg"


def _portrait(db: Session, pid: str) -> None:
    db.add(
        CardPhoto(player_id=pid, url=PORTRAIT, author="A", license="CC BY 4.0", page_url=PORTRAIT)
    )


def test_R1001_R1003_headshot_then_portrait_then_nothing_each_by_player_id(
    db: Session, client: TestClient
) -> None:
    both, only, none = db.scalars(
        select(Player).where(Player.headshot_url.is_not(None)).limit(3)
    ).all()
    head = both.headshot_url
    only.headshot_url = none.headshot_url = None
    _portrait(db, both.player_id)
    _portrait(db, only.player_id)
    db.flush()
    got = pictures(db, [both.player_id, only.player_id, none.player_id])
    assert got[both.player_id]["picture"] == head and got[both.player_id]["credit"] is None
    assert got[only.player_id]["picture"] == PORTRAIT and got[only.player_id]["credit"]
    assert got[none.player_id]["picture"] is None
    shown = client.get(f"/players/{only.player_id}").json()
    assert shown["headshot_url"] == PORTRAIT and shown["credit"] == "A, CC BY 4.0"


def _wiki(born: str, description: str = "Portrait") -> httpx.Client:
    def answer(req: httpx.Request) -> httpx.Response:
        if "pageimages" in str(req.url):
            page = {"extract": f"X (born {born}) is a football player.", "pageimage": "X.jpg"}
        else:
            meta = {
                "LicenseShortName": {"value": "CC BY 4.0"},
                "Artist": {"value": "A\nB"},
                "ImageDescription": {"value": description},
            }
            info = {"thumburl": PORTRAIT, "descriptionurl": PORTRAIT, "extmetadata": meta}
            page = {"imageinfo": [info]}
        return httpx.Response(200, json={"query": {"pages": {"1": page}}})

    return httpx.Client(transport=httpx.MockTransport(answer))


def test_R1003_a_namesake_with_another_birth_date_is_refused() -> None:
    born = date(1973, 12, 21)
    assert script.find(_wiki("December 21, 1973"), "X", born)
    assert script.find(_wiki("December 21, 1956"), "X", born) is None


def test_R1002_action_shots_are_refused() -> None:
    client = _wiki("December 21, 1973", "X during a game against Y")
    assert script.find(client, "X", date(1973, 12, 21)) is None


def test_R1002_R1003_the_committed_list_is_free_known_and_has_one_row_per_player() -> None:
    rows = list(csv.DictReader(script.OUT.open(encoding="utf-8")))
    known = {c["player_id"] for c in json.loads(script.CARDS.read_text(encoding="utf-8"))}
    ids = [r["player_id"] for r in rows]
    assert len(ids) == len(set(ids)) and set(ids) <= known and not set(ids) & script.REFUSED
    for r in rows:
        assert set(r) == set(script.COLS)
        assert is_free(r["license"]) and r["author"] and r["url"].startswith(script.HOSTS)
