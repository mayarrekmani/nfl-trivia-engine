import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from test_leaderboard import later, player, win  # noqa: F401
from test_progress import answered, claim, me

from app.config import settings
from app.engine import avatar


def save(web: TestClient, who: dict[str, str] | None = None, **change: object):
    return web.post("/avatar", json=avatar.DEFAULT | change, headers=who or {})


def test_R114_most_parts_unlock_early_then_steadily() -> None:
    levels = [n for locks in avatar.LOCKS.values() for n in locks if n]
    assert sorted(levels) == [*range(2, 11), *range(13, 50, 3)]
    assert all(locks[:2] == [0, 0] for locks in avatar.LOCKS.values())


def test_R114_a_locked_part_or_a_rude_nickname_is_refused(client, db: Session, later) -> None:  # noqa: F811
    who = me()
    assert save(client, who, helmet=1, number=88, nickname="Big_Tuna").status_code == 200
    assert client.get("/progress", headers=who).json()["avatar"]["number"] == 88
    part, level = next((p, locks) for p, locks in avatar.LOCKS.items() if 2 in locks)
    locked = {part: level.index(2)}
    assert save(client, who, **locked).status_code == 422
    for bad in ({"nickname": "adm1n"}, {"number": 100}, {"helmet": 99}, {"mask": -1}):
        assert save(client, who, **bad).status_code == 422, bad
    claim(client, answered(client, db, later), who)  # enough XP for level 2
    assert save(client, who, **locked).status_code == 200


def test_R114_the_profile_names_the_favourite_team(client, db: Session, later) -> None:  # noqa: F811
    who = me()
    assert client.get("/avatar", headers=who).json()["favorite_team"] is None
    claim(client, answered(client, db, later), who)
    got = client.get("/avatar", headers=who).json()
    assert got["favorite_team"] and got["avatar"] == avatar.DEFAULT and got["level"] >= 2


def test_R114_boards_carry_the_avatar(client, db: Session, later) -> None:  # noqa: F811
    web = player(client, "Dresser")
    assert save(web, jersey=1).status_code == 200
    win(web, db, later)
    board = web.get("/boards?mode=player_identification&period=all").json()
    assert board["entries"][0]["avatar"]["jersey"] == 1


def test_R114_off_by_flag(client, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "features", "arcade")
    assert client.get("/avatar", headers=me()).status_code == 404
