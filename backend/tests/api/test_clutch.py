# ruff: noqa: F811
"""R682-R683: five-stat matchups and the clutch question, both decided by the server."""

import pytest
from sqlalchemy import select
from test_leaderboard import later, target  # noqa: F401
from test_packs import catalogue  # noqa: F401
from test_season import always, close, ok, ready  # noqa: F401

from app.api import trivia
from app.db.models import SeasonGame
from app.engine import tuning as t
from app.nfl import matchup


def side(rating: int, stat: int) -> matchup.Lineup:
    stats = dict.fromkeys(("str", "spd", "skl", "def", "clt"), stat)
    positions = {"QB": "QB", "WR1": "WR", "WR2": "WR", "RB1": "RB", "RB2": "RB", "TE": "TE",
                 "FLEX": "WR", "DEF": "CB"}  # fmt: skip
    return {
        s: {"name": s, "position": p, "rating": rating, "level": 0, "stats": stats}
        for s, p in positions.items()
    }


def test_R682_better_stats_win_more_at_the_same_rating() -> None:
    assert matchup.odds(side(80, 90), side(80, 60)) > 0.5
    assert matchup.odds(side(80, 70), side(80, 70)) == 0.5
    bare = {s: c | {"stats": None} for s, c in side(80, 0).items()}
    assert matchup.odds(bare, bare) == 0.5  # cards from before the reload still play


@pytest.mark.parametrize("position", ["QB", "RB", "WR", "TE", "CB", "S", "DE", "DT", "LB"])
def test_R682_the_stats_reach_every_position(position) -> None:
    card = {"position": position, "rating": 80, "stats": side(80, 0)["QB"]["stats"]}
    assert matchup.strength(card) == pytest.approx(80 * (1 - t.STAT_SHARE))


def test_R683_only_close_games_have_moments_and_the_bonus_only_helps() -> None:
    assert len(matchup.moments("s", side(80, 70), side(80, 70))) == 2
    assert matchup.moments("s", side(95, 90), side(60, 60)) == []
    mine = theirs = side(80, 70)
    plain = [matchup.play(str(n), mine, theirs)["won"] for n in range(2000)]
    helped = [matchup.play(str(n), mine, theirs, True)["won"] for n in range(2000)]
    assert all(b for a, b in zip(plain, helped, strict=True) if a)
    assert abs((sum(helped) - sum(plain)) / 2000 - t.CLUTCH_BONUS) < 0.02


def answer(client, db, who, right: bool) -> None:
    cid = ok(client.post("/season/question", headers=who))["challenge_id"]
    if right:
        body = {"challenge_id": cid, "player_id": target(db, cid)}
        ok(client.post("/game/validate", json=body, headers=who))
    else:
        ok(client.post("/game/reveal", json={"challenge_id": cid}, headers=who))


def play(client, who, game: int) -> dict:
    ok(client.post("/season/game", headers=who))
    body = {"season": 1, "game": game, "clutch": True, "boosts": ["team"]}
    return ok(client.post("/season/play", headers=who, json=body))["result"]


def test_R683_one_question_and_only_a_right_answer_helps(
    client, db, ready, later, monkeypatch
) -> None:
    who, _, _ = ready
    close(monkeypatch)
    monkeypatch.setattr(trivia, "CLUTCH_KINDS", ("player_identification",))  # answerable here
    ok(client.post("/season/game", headers=who))
    answer(client, db, who, True)
    assert client.post("/season/question", headers=who).status_code == 409
    state = ok(client.get("/season", headers=who))["season"]["next"]["clutch"]
    assert state["earned"] and state["asked"] and state["open"] is None
    assert play(client, who, 1)["clutch"]["bonus"] == t.CLUTCH_BONUS
    ok(client.post("/season/game", headers=who))
    answer(client, db, who, False)
    assert play(client, who, 2)["clutch"]["bonus"] == 0  # no penalty, no bonus
    assert play(client, who, 3)["clutch"]["bonus"] == 0  # skipped, whatever the client says


def test_R683_a_lopsided_game_offers_no_question(client, db, ready, monkeypatch) -> None:
    who, _, _ = ready
    always(monkeypatch, True)
    ok(client.post("/season/game", headers=who))
    assert client.post("/season/question", headers=who).status_code == 409
    assert db.scalars(select(SeasonGame.trivia)).one() == {}


def test_R683_the_questions_are_of_mixed_kinds(client, db, ready, monkeypatch) -> None:
    who, _, _ = ready
    close(monkeypatch)
    seen = set()
    for game in range(1, 13):
        ok(client.post("/season/game", headers=who))
        seen.add(ok(client.post("/season/question", headers=who))["mode"])
        ok(client.post("/season/play", headers=who, json={"season": 1, "game": game}))
    assert len(seen) >= 2 and seen <= set(trivia.CLUTCH_KINDS)
