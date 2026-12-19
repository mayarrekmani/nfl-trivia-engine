"""python -m ingest [--offline]"""

import argparse
import time

from app.db.models import Base
from app.db.session import engine

from .download import download, read_raw
from .headshots import verify
from .load import run


def main() -> None:
    ap = argparse.ArgumentParser(prog="ingest")
    ap.add_argument("--offline", action="store_true", help="reuse files in data/raw")
    args = ap.parse_args()
    start = time.time()
    if args.offline:
        raw, meta = read_raw()
    else:
        download()
        raw, meta = read_raw()
    verify(raw, args.offline)
    # shortcut: no migrations yet, switch to Alembic when the schema changes
    Base.metadata.create_all(engine)
    t = run(raw, meta, engine)
    print(
        f"loaded {len(t.players)} players, {len(t.season_stats)} season rows, "
        f"{len(t.career_stats)} career rows in {time.time() - start:.0f}s"
    )


if __name__ == "__main__":
    main()
