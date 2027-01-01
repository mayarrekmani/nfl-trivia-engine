"""`python -m backup [--out PATH]`: every public table to a gzipped JSON-lines file, no Docker.

Read only. The file holds password hashes: keep it private. There is no restore tool.
"""

import argparse
import gzip
import json
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date
from pathlib import Path

from sqlalchemy import Connection, Engine, MetaData, create_engine, text

from app.config import settings

REPO = Path(__file__).resolve().parents[2]


def target(out: str | None) -> Path:
    """Where to write; never inside the repository, so the file cannot be committed."""
    name = f"4th-and-knowledge-backup-{date.today().isoformat()}.jsonl.gz"
    path = Path(out).expanduser() if out else Path.home()
    if path.is_dir():
        path /= name
    path = path.resolve()
    if path.is_relative_to(REPO):
        raise SystemExit(f"Refused: {path} is inside the repository. Choose a folder outside it.")
    if path.exists():
        raise SystemExit(f"Refused: {path} already exists. Move it or choose another name.")
    return path


@contextmanager
def read_only(engine: Engine) -> Iterator[Connection]:
    """One transaction that cannot write and sees every table as of the same moment."""
    with engine.connect() as c:
        c = c.execution_options(isolation_level="REPEATABLE READ", postgresql_readonly=True)
        with c.begin():
            # fail loudly, not with empty tables, if row security would hide rows from this user
            c.execute(text("SET LOCAL row_security = off"))
            yield c


def dump(engine: Engine, out: Path) -> dict[str, int]:
    """Writes {"table": ..., "row": {...}} lines; returns the rows written per table."""
    counts = {}
    part = out.with_name(out.name + ".part")  # a stopped run never looks like a whole backup
    try:
        with read_only(engine) as c, gzip.open(part, "wt", encoding="utf-8") as f:
            meta = MetaData()
            meta.reflect(c, schema="public")
            for table in meta.sorted_tables:
                n = 0
                for row in c.execution_options(yield_per=1000).execute(table.select()).mappings():
                    f.write(json.dumps({"table": table.name, "row": dict(row)}, default=str) + "\n")
                    n += 1
                counts[table.name] = n
    except BaseException:
        part.unlink(missing_ok=True)  # it may hold password hashes
        raise
    part.replace(out)
    return counts


def main() -> None:
    p = argparse.ArgumentParser(prog="python -m backup", description=__doc__)
    p.add_argument("--out", help="a folder or file outside the repository (default: home folder)")
    path = target(p.parse_args().out)
    engine = create_engine(settings.database_url)
    # never the password: only enough to see it is the live database and not the local one
    print(f"Backing up {engine.url.database} on {engine.url.host}")
    counts = dump(engine, path)
    for name, n in counts.items():
        print(f"{n:>8}  {name}")
    print(f"{sum(counts.values()):>8}  rows written to {path}")
    print("This file holds password hashes. Keep it private.")


if __name__ == "__main__":
    main()
