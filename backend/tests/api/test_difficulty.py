"""R213-R215: Easy rounds draw only Easy-tier players. Generators run 500 rounds per mode."""

import logging
import random
import uuid
from collections import Counter
from collections.abc import Callable
from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from oracle import League
from sqlalchemy import select, text
from sqlalchemy.orm import Session
from test_leaderboard import board, later, player  # noqa: F401

from app.db.models import GameSession, Player, PlayerFame, Question
from app.engine import rounds
from app.engine import tuning as t
from app.nfl import (
    connections,
    daily,
    detective,
    dreamspin,
    endless,
    generation,
    grid,
    milestones,
    tiers,
)
from app.nfl import dreamteam as dt
from app.nfl import eligibility as el
from app.nfl.data import info

ROUNDS = 500
log = logging.getLogger(__name__)


def easy(db: Session) -> set[str]:
    return set(db.scalars(select(PlayerFame.player_id).where(PlayerFame.tier == "easy")))


def session(db: Session, mode: str, level: str = "easy") -> GameSession:
    return rounds.create_session(db, mode, daily.settings_for(info(db).cutoff, mode) | {
        "difficulty": level, "mode": mode,
    })  # fmt: skip


def spread(counts: list[int]) -> str:
    return f"min {min(counts)} median {sorted(counts)[len(counts) // 2]} max {max(counts)}"


def test_R213_the_pool_follows_the_tier(db: Session) -> None:
    by_tier = {d: set(tiers.pool(db, d) or []) for d in ("easy", "medium")}
    assert by_tier["easy"] == easy(db) and by_tier["easy"] < by_tier["medium"]
    assert tiers.pool(db, "hard") is None and tiers.pool(db, "expert") is None


def test_R213_nothing_is_limited_while_the_flag_is_off(
    db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("app.config.settings.features", "arcade")
    assert tiers.pool(db, "easy") is None


def test_R213_an_empty_table_leaves_rounds_unrestricted(db: Session) -> None:
    db.execute(text("DELETE FROM player_fame"))
    assert tiers.pool(db, "easy") is None


@pytest.mark.parametrize("mode", ["player_identification", "statistical_roulette"])
def test_R214_easy_rounds_of_the_basic_modes(db: Session, mode: str) -> None:
    famous = easy(db)
    sess = session(db, mode)
    st = sess.settings
    answers = []
    for _ in range(ROUNDS):
        q = generation.generate(db, sess, st, {}, {})
        pub = q.payload["public"]
        assert pub["difficulty"] == "easy"
        if mode == "player_identification":
            assert q.payload["target_player_id"] in famous
            assert len(pub["choices"]) == t.EASY_CHOICES == len(set(pub["choices"]))
        else:
            rules = q.payload["rules"]
            assert "pool" not in rules  # judging a guess still looks at every player
            n = el.famous(db, rules, list(famous))
            assert n >= t.FAMOUS_MIN["easy"], rules
            answers.append(n)
    if answers:
        log.warning("easy %s famous answers: %s", mode, spread(answers))


def test_R214_easy_wheels_show_a_famous_reference(db: Session) -> None:
    famous = easy(db)
    sess = session(db, "random_generator")
    counts = []
    for _ in range(ROUNDS):
        q = generation.generate(db, sess, sess.settings, {}, {})
        ref = q.payload["public"]["reference_player"]
        assert ref["player_id"] in famous
        counts.append(el.famous(db, q.payload["rules"], list(famous)))
    assert min(counts) >= t.FAMOUS_MIN["easy"]
    log.warning("easy wheels famous answers: %s", spread(counts))


def test_R214_easy_detective_picks_a_famous_player(db: Session) -> None:
    famous = easy(db)
    sess = session(db, "career_detective")
    for _ in range(ROUNDS):
        q = detective.start(db, sess, sess.settings)
        assert q.payload["target_player_id"] in famous


def test_R214_easy_milestones_have_famous_answers(db: Session) -> None:
    famous = list(easy(db))
    sess = session(db, "milestone")
    counts = []
    for _ in range(ROUNDS):
        q = milestones.new_round(db, sess, "easy")
        counts.append(el.famous(db, q.payload["rules"], famous))
    assert min(counts) >= t.FAMOUS_MIN["easy"]
    log.warning("easy milestones famous answers: %s", spread(counts))


def test_R214_easy_connections_show_only_famous_players(db: Session) -> None:
    famous = easy(db)
    seen = Counter()
    for i in range(ROUNDS):
        built = connections.build(db, info(db).cutoff, "easy", random.Random(i))
        assert len(built["ids"]) == 4 and len(built["options"]) == 4
        # easy widens to medium only when the easy pool cannot make a round
        seen["famous" if set(built["ids"]) <= famous else "wider"] += 1
    log.warning("easy connections: %s", dict(seen))
    assert seen["famous"] > 0.8 * ROUNDS


def test_R214_easy_grids_have_famous_players_in_every_cell(db: Session) -> None:
    famous = easy(db)
    cutoff = info(db).cutoff
    member = grid.memberships(db, cutoff)
    cells = []
    for i in range(ROUNDS // 5):  # a grid is nine rounds' worth of cells
        g = grid.build(db, cutoff, random.Random(i), "easy")
        for r in range(3):
            for c in range(3):
                want = grid.keys_of(g, r, c)
                n = sum(1 for p, keys in member.items() if p in famous and want <= keys)
                cells.append(n)
    log.warning("easy grid famous per cell: %s", spread(cells))
    assert min(cells) >= grid.MIN_CELL


def test_R214_easy_dream_team_slots_have_several_famous_players(db: Session) -> None:
    famous = easy(db)
    cutoff = info(db).cutoff
    for _ in range(100):
        c = dt.choose(db, "surprise", None, "easy")
        found = dt.pool(db, c, cutoff)
        for slot, groups in dt.SLOTS.items():
            n = sum(p.group in groups and p.player_id in famous for p in found.values())
            assert n >= t.FAMOUS_SLOT["easy"], (c["label"], slot, n)
    for _ in range(100):  # the first spin of a draft, with every slot open
        c, _ = dreamspin.spin(db, "team", list(dt.SLOTS), set(), [], "easy")
        found = dt.pool(db, c, cutoff)
        for slot, groups in dt.SLOTS.items():
            n = sum(p.group in groups and p.player_id in famous for p in found.values())
            assert n >= t.FAMOUS_SLOT["easy"], (c["label"], slot, n)


def test_R214_endless_ramps_up_to_the_chosen_difficulty() -> None:
    assert [endless.tier(n, "medium") for n in (0, 3, 7, 12)] == [
        "easy",
        "medium",
        "medium",
        "medium",
    ]
    assert [endless.tier(n) for n in (0, 3, 7, 12)] == ["easy", "medium", "hard", "expert"]


def test_R215_easy_photo_round_has_four_names_one_right_and_no_short_timer(
    client: TestClient, db: Session
) -> None:
    sid = client.post("/game/session", json={
        "mode": "player_identification", "difficulty": "easy", "round_type": "timed",
        "time_limit_seconds": 15,
    }).json()["session_id"]  # fmt: skip
    ch = client.post("/game/next", json={"session_id": sid}).json()
    assert len(ch["choices"]) == 4
    secs = (datetime.fromisoformat(ch["ends_at"]) - datetime.fromisoformat(ch["starts_at"])).seconds
    assert secs >= t.EASY_MIN_SECONDS
    q = db.get(Question, uuid.UUID(ch["challenge_id"]))
    target = db.get_one(Player, q.payload["target_player_id"]).display_name
    assert ch["choices"].count(target) == 1
    out = client.post("/game/validate", json={"challenge_id": ch["challenge_id"], "answer": target})
    assert out.json()["result"] == "correct"


def test_R213_the_chosen_difficulty_is_remembered_per_player(client: TestClient) -> None:
    me = {"x-player": "8d1d6a2e-3c57-4a52-9a2c-0c1d2e3f4a5b"}
    assert client.get("/progress", headers=me).json()["difficulty"] == "easy"  # the default
    out = client.post("/progress/difficulty", json={"difficulty": "hard"}, headers=me)
    assert out.json()["difficulty"] == "hard"
    assert client.get("/progress", headers=me).json()["difficulty"] == "hard"
    assert (
        client.get("/progress", headers={"x-player": str(uuid.uuid4())}).json()["difficulty"]
        == "easy"
    )
    bad = client.post("/progress/difficulty", json={"difficulty": "random"}, headers=me)
    assert bad.status_code == 422


def test_R213_boards_are_kept_per_difficulty(
    client: TestClient,
    db: Session,
    later: Callable[[], None],  # noqa: F811
) -> None:
    ann = player(client, "Ann_A")
    sid = ann.post(
        "/game/session", json={"mode": "player_identification", "difficulty": "easy"}
    ).json()["session_id"]
    ch = ann.post("/game/next", json={"session_id": sid}).json()
    later()
    q = db.get_one(Question, ch["challenge_id"])
    pid = q.payload["target_player_id"]
    r = ann.post("/game/validate", json={"challenge_id": ch["challenge_id"], "player_id": pid})
    assert r.json()["result"] == "correct"
    mode = "player_identification"
    assert len(board(ann)["entries"]) == 1
    assert len(ann.get(f"/boards?mode={mode}&period=all&difficulty=easy").json()["entries"]) == 1
    assert ann.get(f"/boards?mode={mode}&period=all&difficulty=hard").json()["entries"] == []


def test_R213_a_difficulty_label_is_ignored_while_the_flag_is_off(
    client: TestClient, db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("app.config.settings.features", "arcade,grid")
    out = client.post("/grid/start", json={"difficulty": "expert"})
    assert out.status_code == 201, out.text
    q = db.get(Question, out.json()["challenge_id"])
    assert q is not None and q.payload["public"]["difficulty"] == "medium"


def test_R319_easy_limits_what_is_shown_never_what_is_accepted(
    client: TestClient, db: Session, league: League
) -> None:
    famous = easy(db)
    for _ in range(10):
        ch = client.post(
            "/game/generate",
            json={"mode": "statistical_roulette", "difficulty": "easy", "round_type": "unlimited"},
        ).json()
        everyone = league.eligible(ch)
        assert ch["eligible_count"] == len(everyone), ch["prompt"]  # not just the easy tier
        if outside := sorted(set(everyone) - famous):
            body = {"challenge_id": ch["challenge_id"], "player_id": outside[0]}
            assert client.post("/game/validate", json=body).json()["result"] == "correct"
            return
    raise AssertionError("every answer of every round was in the easy tier")
