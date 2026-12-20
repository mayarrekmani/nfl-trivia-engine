from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import Engine, create_engine, text

from app.db.models import Base

BACKEND = Path(__file__).resolve().parents[1]


@pytest.fixture
def empty(engine: Engine) -> Iterator[str]:
    name = f"{engine.url.database}_mig"
    admin = create_engine(engine.url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as c:
        c.execute(text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))
        c.execute(text(f'CREATE DATABASE "{name}"'))
    yield engine.url.set(database=name).render_as_string(hide_password=False)
    with admin.connect() as c:
        c.execute(text(f'DROP DATABASE "{name}" WITH (FORCE)'))
    admin.dispose()


def upgrade(url: str, to: str = "head") -> None:
    cfg = Config(BACKEND / "alembic.ini")
    cfg.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    command.upgrade(cfg, to)


def drift(url: str) -> list[object]:
    eng = create_engine(url)
    with eng.connect() as c:
        diff = compare_metadata(MigrationContext.configure(c), Base.metadata)
    eng.dispose()
    return list(diff)


def test_R41_empty_database_upgrades_to_the_models(empty: str) -> None:
    upgrade(empty)
    assert drift(empty) == []


def test_R41_v1_database_upgrades_and_keeps_its_rows(empty: str) -> None:
    upgrade(empty, "0001")
    eng = create_engine(empty)
    with eng.begin() as c:  # v1.0.0 used create_all: the tables exist, alembic_version does not
        c.execute(text("DROP TABLE alembic_version"))
        c.execute(text("INSERT INTO teams (team_id, name) VALUES ('AAA', 'A')"))
    upgrade(empty)
    with eng.connect() as c:
        assert c.execute(text("SELECT count(*) FROM teams")).scalar_one() == 1
    eng.dispose()
    assert drift(empty) == []
