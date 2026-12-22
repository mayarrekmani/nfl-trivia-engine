"""API tests run against a synthetic league in their own database per xdist worker."""

import os
import time
import uuid
from collections.abc import Callable, Iterator

import pytest
from factories import build_league_once
from fastapi.testclient import TestClient
from helpers import Clock
from oracle import League
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.config import settings
from app.db.models import Base
from app.db.session import get_session
from app.main import app
from app.nfl import categories


@pytest.fixture(scope="session")
def league_engine() -> Iterator[Engine]:
    worker = os.environ.get("PYTEST_XDIST_WORKER", "main")
    base = make_url(settings.database_url)
    run = os.environ.get("PYTEST_XDIST_TESTRUNUID", uuid.uuid4().hex)[:8]  # concurrent runs
    name = f"trivia_league_{run}_{worker}"
    admin = create_engine(base.set(database="postgres"), isolation_level="AUTOCOMMIT")
    for attempt in range(15):
        try:
            with admin.connect() as c:
                c.execute(text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))
                c.execute(text(f'CREATE DATABASE "{name}"'))
            break
        except Exception:
            if attempt == 14:
                raise
            time.sleep(2)
    eng = create_engine(base.set(database=name))
    try:
        Base.metadata.create_all(eng)
        build_league_once(eng)
        yield eng
    finally:
        eng.dispose()
        with admin.connect() as c:
            c.execute(text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))
        admin.dispose()


@pytest.fixture(scope="session")
def league(league_engine: Engine) -> League:
    return League.load(league_engine)


@pytest.fixture
def db(league_engine: Engine) -> Iterator[Session]:
    """Each test runs in a transaction that is rolled back, so game state never leaks."""
    conn = league_engine.connect()
    trans = conn.begin()
    s = Session(conn, join_transaction_mode="create_savepoint")
    yield s
    s.close()
    trans.rollback()
    conn.close()


@pytest.fixture(autouse=True)
def nfl_roulette_on(monkeypatch: pytest.MonkeyPatch) -> None:
    """The retired mode's server code is still tested; test_no_roulette covers it switched off."""
    monkeypatch.setattr(categories, "NFL_ROULETTE", True)


@pytest.fixture
def client(db: Session) -> Iterator[TestClient]:
    app.dependency_overrides[get_session] = lambda: db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def committing_app(league_engine: Engine) -> Iterator[Callable[[], TestClient]]:
    """For concurrency: each request gets its own committed session; game tables are wiped after."""

    def one() -> Iterator[Session]:
        with Session(league_engine) as s:
            yield s

    app.dependency_overrides[get_session] = one
    yield lambda: TestClient(app)
    app.dependency_overrides.clear()
    with league_engine.begin() as c:
        c.execute(text("DELETE FROM user_answers"))
        c.execute(text("DELETE FROM user_stats"))
        c.execute(text("DELETE FROM questions"))
        c.execute(text("DELETE FROM game_sessions"))


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> Clock:
    """The single injectable clock: app.engine.clock.now() returns a tz-aware UTC datetime."""
    c = Clock()
    monkeypatch.setattr("app.engine.clock.now", lambda: c.t)
    return c


@pytest.fixture
def no_difficulty(monkeypatch: pytest.MonkeyPatch) -> None:
    """The v1.2.0 behaviour: every flag but `difficulty`, so rounds draw from all players."""
    from app.config import FEATURES

    monkeypatch.setattr(settings, "features", ",".join(f for f in FEATURES if f != "difficulty"))
