import gzip
import json
from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import Engine, text

import backup.__main__ as backup
from app.db.models import Team


@pytest.fixture
def team(engine: Engine) -> Iterator[None]:
    with engine.begin() as c:
        c.execute(Team.__table__.insert().values(team_id="ZZZ", name="Backup Test"))
    yield
    with engine.begin() as c:
        c.execute(Team.__table__.delete().where(Team.team_id == "ZZZ"))


def test_R1181_every_public_table_is_written_and_counted(
    engine: Engine, team: None, tmp_path: Path
) -> None:
    out = tmp_path / "b.jsonl.gz"
    counts = backup.dump(engine, out)
    with engine.connect() as c:
        tables = set(c.scalars(text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")))
    assert set(counts) == tables and {"accounts", "card_inventory", "rollcall_attempts"} <= tables
    with gzip.open(out, "rt", encoding="utf-8") as f:
        rows = [json.loads(line) for line in f]
    assert len(rows) == sum(counts.values())
    assert {"team_id": "ZZZ", "name": "Backup Test"}.items() <= next(
        r["row"] for r in rows if r["table"] == "teams" and r["row"]["team_id"] == "ZZZ"
    ).items()


def test_R1181_the_backup_transaction_cannot_write(engine: Engine, tmp_path: Path) -> None:
    with backup.read_only(engine) as c, pytest.raises(Exception, match="read-only"):
        c.execute(text("DELETE FROM teams"))


def test_R1181_a_path_inside_the_repository_is_refused(tmp_path: Path) -> None:
    for inside in (backup.REPO, backup.REPO / "data" / "x.jsonl.gz", backup.REPO / "backend"):
        with pytest.raises(SystemExit, match="inside the repository"):
            backup.target(str(inside))
    assert backup.target(str(tmp_path)).parent == tmp_path
    (tmp_path / "old.gz").write_bytes(b"x")
    with pytest.raises(SystemExit, match="already exists"):
        backup.target(str(tmp_path / "old.gz"))
    default = backup.target(None)
    assert default.parent == Path.home() and default.name.startswith("4th-and-knowledge-backup-")
    assert default.name.endswith(".jsonl.gz") and "&" not in default.name
