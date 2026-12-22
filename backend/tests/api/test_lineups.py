# ruff: noqa: F811
"""R312: the Hall of Fame's lineups load for a new player and after either kind of Dream Team."""

from test_dreamteam import start as lineup
from test_giveup import fill
from test_leaderboard import later  # noqa: F401
from test_progress import claim, me

from app.nfl import dreamteam as dt


def test_R312_lineups_load_for_a_new_player_and_after_a_classic_team(client, db, later) -> None:
    who = me()
    assert client.get("/progress/lineups", headers=who).json() == []
    ch = lineup(client)  # classic: its result holds no grade
    later()
    fill(client, db, ch, list(dt.SLOTS))
    client.post("/dreamteam/finish", json={"challenge_id": ch["challenge_id"]})
    claim(client, ch["challenge_id"], who)
    r = client.get("/progress/lineups", headers=who)
    assert r.status_code == 200, r.text
    assert len(r.json()) == 1 and r.json()[0]["grade"] and len(r.json()[0]["players"]) == 8
