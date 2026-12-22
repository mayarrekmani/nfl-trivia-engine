"""R303: a round the player did not complete pays no streak, correct credit or cards."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from test_dreamteam import eligible, put
from test_dreamteam import start as lineup
from test_grid import fits
from test_grid import guess as square
from test_grid import start as grid
from test_leaderboard import later  # noqa: F401
from test_progress import claim, me

from app.engine import tuning
from app.nfl import cards
from app.nfl import dreamteam as dt


def fill(client: TestClient, db: Session, ch: dict, slots: list[str]) -> None:
    used: set[str] = set()
    pool = sorted(eligible(db, ch).values(), key=lambda p: -p.value)
    for slot in slots:
        p = next(p for p in pool if p.group in dt.SLOTS[slot] and p.player_id not in used)
        used.add(p.player_id)
        assert put(client, ch, slot, p)["ok"]


def nothing_earned(client: TestClient, db: Session, cid: str, who: dict[str, str]) -> dict:
    out = claim(client, cid, who)
    assert out["correct"] == 0 and out["progress"]["streak"] == 0
    assert out["card_bonus"] == [] and out["achievements"] == [] and out["quests"] == []
    assert cards.owned(db, who["x-player"]) == []
    return out


def test_R303_given_up_lineup_pays_only_for_its_picks(client, db: Session, later) -> None:  # noqa: F811
    who = me()
    ch = lineup(client)
    later()
    fill(client, db, ch, ["QB", "WR1"])
    client.post("/dreamteam/finish", json={"challenge_id": ch["challenge_id"]})
    out = nothing_earned(client, db, ch["challenge_id"], who)
    assert out["xp"] == 2 * tuning.XP_GIVE_UP_PICK
    assert out["progress"]["day_streak"] == 0
    assert client.get("/progress/lineups", headers=who).json() == []


def test_R303_a_full_lineup_still_pays(client, db: Session, later) -> None:  # noqa: F811
    who = me()
    ch = lineup(client)
    later()
    fill(client, db, ch, list(dt.SLOTS))
    client.post("/dreamteam/finish", json={"challenge_id": ch["challenge_id"]})
    out = claim(client, ch["challenge_id"], who)
    assert out["correct"] == 1 and out["xp"] > tuning.GIVE_UP_XP_CAP


def test_R303_given_up_grid_pays_only_for_its_squares(client, db: Session, later) -> None:  # noqa: F811
    who = me()
    ch = grid(client)
    later()
    pid = fits(db, ch)[(0, 0)][0]
    assert square(client, ch, 0, 0, pid)["result"] == "correct"
    client.post("/grid/finish", json={"challenge_id": ch["challenge_id"]})
    assert nothing_earned(client, db, ch["challenge_id"], who)["xp"] == tuning.XP_GIVE_UP_PICK


def test_R303_giving_up_after_a_wrong_guess_pays_nothing(client) -> None:
    for mode, path, body in (
        ("who", "/game/generate", {"mode": "player_identification"}),
        ("detective", "/detective/start", {"difficulty": "medium"}),
    ):
        cid = client.post(path, json=body).json()["challenge_id"]
        client.post("/game/validate", json={"challenge_id": cid, "answer": "Nobody Atall"})
        r = client.post("/game/validate", json={"challenge_id": cid, "player_id": "none"})
        assert r.status_code == 200, mode
        client.post("/game/reveal", json={"challenge_id": cid})
        assert claim(client, cid, me())["xp"] == 0, mode
