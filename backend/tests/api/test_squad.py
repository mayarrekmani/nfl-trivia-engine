# ruff: noqa: F811
"""R240, R241: eight slots, checked by the server, weighted overall, saved; a Dream Team loads only
owned cards."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session
from test_packs import catalogue, fund  # noqa: F401
from test_progress import me
from test_upgrades import own

from app.config import settings
from app.db.models import Card, CardInventory, PlayerProgress, UserAnswer
from app.engine import tuning as t
from app.nfl.dreamteam import SLOTS


def squad_of(db: Session, catalogue: list[Card]):
    """A player who owns the first card of every position the catalogue has."""
    who = me()
    pid = fund(db, who, 0)
    seen: dict[str, Card] = {}
    for c in catalogue:
        seen.setdefault(c.position, c)
    for c in seen.values():
        own(db, pid, c)
    return who, pid, seen


def put(client: TestClient, who, **slots):
    return client.post("/squad", headers=who, json={"slots": slots})


def test_R240_weights_add_up_and_slots_match_the_dream_team() -> None:
    assert sum(t.SQUAD_WEIGHTS.values()) == pytest.approx(1)
    assert list(t.SQUAD_WEIGHTS) == sorted(SLOTS, key=list(t.SQUAD_WEIGHTS).index)
    assert set(t.SQUAD_WEIGHTS) == set(SLOTS)


def test_R240_a_valid_squad_is_saved_and_its_overall_is_weighted(client, db, catalogue) -> None:
    who, _, seen = squad_of(db, catalogue)
    qb, rb, wr = seen["QB"], seen["RB"], seen["WR"]
    r = put(client, who, QB=qb.card_id, RB1=rb.card_id, WR1=wr.card_id)
    assert r.status_code == 200, r.text
    want = round(
        t.SQUAD_WEIGHTS["QB"] * qb.overall_rating
        + t.SQUAD_WEIGHTS["RB1"] * rb.overall_rating
        + t.SQUAD_WEIGHTS["WR1"] * wr.overall_rating,
        1,
    )
    assert r.json()["overall"] == want
    again = client.get("/squad", headers=who).json()  # saved, and reloads
    assert again["overall"] == want
    assert next(s for s in again["slots"] if s["slot"] == "QB")["card"]["card_id"] == qb.card_id


def test_R240_the_server_refuses_a_wrong_position_a_card_not_owned_or_a_repeat(
    client, db, catalogue
) -> None:
    who, _, seen = squad_of(db, catalogue)
    assert put(client, who, QB=seen["RB"].card_id).status_code == 422
    stranger = next(c for c in catalogue if c.card_id not in {x.card_id for x in seen.values()})
    assert put(client, who, **{"QB" if stranger.position == "QB" else "FLEX": stranger.card_id}
               ).status_code == 422  # fmt: skip
    assert put(client, who, WR1=seen["WR"].card_id, WR2=seen["WR"].card_id).status_code == 422
    assert put(client, who, NOPE=seen["QB"].card_id).status_code == 422
    assert put(client, who, DEF="made-up").status_code == 422


def test_R240_flex_takes_rb_wr_or_te_and_def_takes_defence(client, db, catalogue) -> None:
    who, _, seen = squad_of(db, catalogue)
    for pos in ("RB", "WR", "TE"):
        if pos in seen:
            assert put(client, who, FLEX=seen[pos].card_id).status_code == 200
    if "QB" in seen:
        assert put(client, who, FLEX=seen["QB"].card_id).status_code == 422
    for pos in ("DL", "LB", "DB"):
        if pos in seen:
            assert put(client, who, DEF=seen[pos].card_id).status_code == 200


def test_R240_an_upgraded_card_counts_at_its_shown_rating(client, db, catalogue) -> None:
    who, pid, seen = squad_of(db, catalogue)

    db.get(CardInventory, (pid, seen["QB"].card_id)).level = 2
    db.commit()
    got = put(client, who, QB=seen["QB"].card_id).json()
    assert got["overall"] == round(
        t.SQUAD_WEIGHTS["QB"] * min(99, seen["QB"].overall_rating + 2), 1
    )


def test_R241_a_dream_team_loads_only_owned_cards(client, db, catalogue) -> None:
    who, pid, seen = squad_of(db, catalogue)
    from app.db.models import Question, XpAward
    from app.engine import clock
    from app.engine import daily as calendar

    qb, rb = seen["QB"], seen["RB"]
    # a finished, paid Dream Team that named a QB we own, an RB we own and a WR we do not
    held = set(db.scalars(select(CardInventory.card_id).where(CardInventory.progress_id == pid)))
    mine = {c.player_id for c in catalogue if c.card_id in held}
    stranger = next(c for c in catalogue if c.position == "WR" and c.player_id not in mine)
    q = Question(mode="dream_team", payload={"result": {"percent": 80}})
    db.add(q)
    db.flush()
    for slot, who_ in (("QB", qb), ("RB1", rb), ("WR1", stranger)):
        db.add(UserAnswer(question_id=q.id, submitted=f"{slot}: x", player_id=who_.player_id,
                          result="correct", points=0))  # fmt: skip
    db.add(XpAward(question_id=q.id, progress_id=pid, day=calendar.puzzle_date(clock.now()),
                   mode="dream_team", xp=1, correct=1))  # fmt: skip
    db.commit()
    got = client.get("/squad/from-dream-team", headers=who).json()
    assert got["QB"] == qb.card_id and got["RB1"] == rb.card_id
    assert got["WR1"] is None  # not owned, so not loaded
    assert db.get(PlayerProgress, pid).state.get("squad") is None  # nothing saved by loading


def test_R240_off_by_flag(client, monkeypatch) -> None:
    monkeypatch.setattr(settings, "features", "arcade,ultimate")
    assert client.get("/squad", headers=me()).status_code == 404


def test_R310_a_defensive_end_or_safety_card_fills_the_defense_slot(client, db, catalogue) -> None:
    who, pid, seen = squad_of(db, catalogue)
    card = next(c for c in catalogue if c.card_id not in {x.card_id for x in seen.values()})
    own(db, pid, card)
    for listed in ("DE", "SAF", "MLB"):
        card.position = listed
        db.commit()
        assert put(client, who, DEF=card.card_id).status_code == 200, listed
    card.position = "K"
    db.commit()
    r = put(client, who, DEF=card.card_id)
    assert r.status_code == 422 and "cannot play" in r.json()["detail"]
