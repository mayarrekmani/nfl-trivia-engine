"""R323: card ownership is written in one place, reached only by pack opening and grandfathering."""

import re
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent


def test_R323_only_grant_writes_ownership_and_only_packs_call_it() -> None:
    writers, callers = [], []
    for folder in ("app", "ingest", "catalogue", "photos", "fame", "rollcall_data"):
        for f in (BACKEND / folder).rglob("*.py"):
            text = f.read_text(encoding="utf-8")
            name = f.relative_to(BACKEND).as_posix()
            if name != "app/db/models.py" and re.search(
                r"insert\(CardInventory\)|\bCardInventory\(|INSERT INTO card_inventory", text, re.I
            ):
                writers.append(name)
            callers += [name] * len(re.findall(r"(?<!def )\bgrant\(", text))
    assert writers == ["app/nfl/inventory.py"]
    # sync_earned (grandfathering) in inventory.py; buying and opening in packs.py
    assert sorted(callers) == ["app/nfl/inventory.py", "app/nfl/packs.py", "app/nfl/packs.py"]
