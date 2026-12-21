MULTIPLIER = {"easy": 1.0, "medium": 1.5, "hard": 2.0, "expert": 3.0}
BASE = 100
STREAK_STEP, STREAK_CAP, TIMER_CAP = 0.10, 0.50, 0.50


def score(difficulty: str, streak: int, time_left_fraction: float) -> int:
    """Points for one correct answer. `streak` counts earlier correct answers in a row.

    The streak and timer bonuses add together.
    """
    streak_bonus = min(STREAK_CAP, STREAK_STEP * max(0, streak))
    timer_bonus = TIMER_CAP * min(1.0, max(0.0, time_left_fraction))
    return round(BASE * MULTIPLIER[difficulty] * (1 + streak_bonus + timer_bonus))


def endless_multiplier(streak: int) -> float:
    """`streak` counts earlier correct answers in a row."""
    from app.engine import tuning as t  # tuning imports this module

    return min(t.ENDLESS_MAX, 1 + t.ENDLESS_STEP * streak)
