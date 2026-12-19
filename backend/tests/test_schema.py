import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import Settings
from app.db.models import (
    GameSession,
    Player,
    PlayerSeasonStats,
    Question,
    Team,
    UserAnswer,
)


def _seed(s: Session) -> None:
    s.add_all([Player(player_id="p1", display_name="A B"), Team(team_id="KC", name="Kansas City")])
    s.flush()


def test_R40_season_type_check_rejects_bad_value(session: Session) -> None:
    _seed(session)
    session.add(PlayerSeasonStats(player_id="p1", season=2020, season_type="PRE", team_id="KC"))
    with pytest.raises(IntegrityError):
        session.flush()


def test_R40_reg_and_post_rows_are_separate(session: Session) -> None:
    _seed(session)
    for st, g in (("REG", 16), ("POST", 2)):
        session.add(
            PlayerSeasonStats(player_id="p1", season=2020, season_type=st, team_id="KC", games=g)
        )
    session.flush()
    rows = session.scalars(select(PlayerSeasonStats.games).order_by(PlayerSeasonStats.games)).all()
    assert rows == [2, 16]


def test_R40_duplicate_accepted_answer_rejected(session: Session) -> None:
    _seed(session)
    q = Question(mode="x")
    session.add(q)
    session.flush()
    session.add(UserAnswer(question_id=q.id, submitted="a", player_id="p1", result="accepted"))
    session.add(UserAnswer(question_id=q.id, submitted="b", player_id="p1", result="rejected"))
    session.flush()  # only accepted rows are unique
    session.add(UserAnswer(question_id=q.id, submitted="c", player_id="p1", result="accepted"))
    with pytest.raises(IntegrityError):
        session.flush()


def test_R40_session_defaults(session: Session) -> None:
    gs = GameSession(mode="x")
    session.add(gs)
    session.flush()
    assert isinstance(gs.id, uuid.UUID)


@pytest.mark.parametrize("scheme", ["postgresql", "postgres", "postgresql+psycopg"])
def test_R40_database_url_normalised(scheme: str) -> None:
    s = Settings(database_url=f"{scheme}://u:p@h:5/d")
    assert s.database_url == "postgresql+psycopg://u:p@h:5/d"


def test_R40_health_ok(client: TestClient) -> None:
    r = client.get("/health")
    assert r.status_code == 200 and r.json() == {"status": "ok"}
