"""python -m catalogue: write backend/catalogue/cards.json and docs/catalogue.md from the database.

Repeatable: the same data gives the same file. Ingest loads the file into `cards`.
"""

import json
import sys
from pathlib import Path

from app.db.session import engine

from .build import build, report, validate

OUT = Path(__file__).with_name("cards.json")
DOC = Path(__file__).resolve().parents[2] / "docs" / "catalogue.md"


def main() -> int:
    with engine.connect() as conn:
        cards = build(conn)
    bad = validate(cards)
    if bad:
        print("\n".join(bad[:20]))
        return 1
    OUT.write_text(json.dumps(cards, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    DOC.write_text(report(cards), encoding="utf-8")
    print(f"{len(cards)} cards")
    return 0


sys.exit(main())
