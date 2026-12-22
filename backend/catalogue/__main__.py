"""python -m catalogue: write backend/catalogue/cards.json and docs/catalogue.md from the database.

Repeatable: the same data gives the same file. Ingest loads the file into `cards`.
"""

import json
import sys
from pathlib import Path

from sqlalchemy import text

from app.db.session import engine

from .build import build, report, validate

OUT = Path(__file__).with_name("cards.json")
DOC = Path(__file__).resolve().parents[2] / "docs" / "catalogue.md"


def main() -> int:
    previous = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else []
    with engine.connect() as conn:
        cards = build(conn, previous)
        easy = {
            r[0]: r[1]
            for r in conn.execute(
                text(
                    "SELECT player_id, p.display_name FROM player_fame f "
                    "JOIN players p USING (player_id) WHERE f.tier = 'easy'"
                )
            )
        }
    bad = validate(cards)
    if bad:
        print("\n".join(bad[:20]))
        return 1
    OUT.write_text(
        json.dumps(cards, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n"
    )
    DOC.write_text(report(cards, easy), encoding="utf-8", newline="\n")
    print(f"{len(cards)} cards")
    return 0


sys.exit(main())
