"""R17, R18: scoring as pure functions, no database."""

import ast
from pathlib import Path

import pytest

from app.engine.scoring import score

BASE = {"easy": 100, "medium": 150, "hard": 200, "expert": 300}


@pytest.mark.parametrize("difficulty,points", BASE.items())
def test_R17_base_points_by_difficulty(difficulty: str, points: int) -> None:
    assert score(difficulty, 0, 0.0) == points


@pytest.mark.parametrize(
    "streak,pct", [(0, 0), (1, 10), (2, 20), (3, 30), (4, 40), (5, 50), (6, 50), (40, 50)]
)
def test_R17_streak_bonus_is_ten_percent_per_answer_capped_at_fifty(streak: int, pct: int) -> None:
    assert score("easy", streak, 0.0) == 100 + pct
    assert score("expert", streak, 0.0) == 300 * (100 + pct) // 100


@pytest.mark.parametrize("fraction,expected", [(0.0, 100), (0.2, 110), (0.5, 125), (1.0, 150)])
def test_R18_timer_bonus_is_up_to_fifty_percent_in_proportion(
    fraction: float, expected: int
) -> None:
    assert score("easy", 0, fraction) == expected


def test_R17_R18_points_are_whole_numbers() -> None:
    assert isinstance(score("medium", 3, 0.37), int)


@pytest.mark.parametrize(
    "difficulty,streak,fraction,expected",
    [
        ("medium", 2, 1.0, 255),
        ("easy", 3, 0.2, 140),
        ("expert", 5, 1.0, 600),
        ("hard", 9, 0.4, 340),
    ],
)
def test_R17_R18_streak_and_timer_bonuses_add(
    difficulty: str, streak: int, fraction: float, expected: int
) -> None:
    # round(100 * multiplier * (1 + streak_bonus + timer_bonus)); multiplying gives 270, 143, ...
    assert score(difficulty, streak, fraction) == expected


def test_R18_out_of_range_fraction_is_clamped() -> None:
    assert score("easy", 0, 1.7) == score("easy", 0, 1.0)
    assert score("easy", 0, -0.3) == score("easy", 0, 0.0)


def test_R17_unknown_difficulty_is_rejected() -> None:
    with pytest.raises((KeyError, ValueError)):
        score("insane", 0, 0.0)


def test_R40_engine_never_imports_the_nfl_package() -> None:
    engine = Path(__file__).parents[2] / "app" / "engine"
    files = list(engine.rglob("*.py"))
    assert files, "app/engine does not exist yet"
    for f in files:
        for node in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            names = (
                [a.name for a in node.names]
                if isinstance(node, ast.Import)
                else [node.module or ""]
                if isinstance(node, ast.ImportFrom) and node.level == 0
                else []
            )
            assert not any(n == "app.nfl" or n.startswith("app.nfl.") for n in names), f
            if isinstance(node, ast.ImportFrom) and node.module == "app":
                assert all(a.name != "nfl" for a in node.names), f
            if (
                isinstance(node, ast.ImportFrom)
                and node.level
                and (node.module or "").startswith("nfl")
            ):
                pytest.fail(f"{f} imports nfl relatively")
