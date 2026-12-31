import re
from pathlib import Path

from app.config import APP_NAME

ROOT = Path(__file__).resolve().parents[3]
USER_FACING = ["frontend/app", "frontend/components", "frontend/lib", "backend/app", "README.md"]


def test_R1101_both_sides_use_the_same_name():
    brand = (ROOT / "frontend/lib/brand.ts").read_text(encoding="utf-8")
    assert f'APP_NAME = "{APP_NAME}"' in brand
    assert APP_NAME == "4th & Knowledge"


def test_R1102_the_old_name_is_gone_from_user_facing_code():
    files = []
    for entry in USER_FACING:
        path = ROOT / entry
        files += [path] if path.is_file() else path.rglob("*")
    old = re.compile(r"huddle[\s_-]?up", re.IGNORECASE)
    found = [
        str(f.relative_to(ROOT))
        for f in files
        if f.is_file()
        and f.suffix in {".ts", ".tsx", ".css", ".py", ".svg", ".md"}
        and old.search(f.read_text(encoding="utf-8"))
    ]
    assert found == []
