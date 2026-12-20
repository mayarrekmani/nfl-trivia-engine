from datetime import UTC, date, datetime

from app.engine.daily import puzzle_date, seconds_to_next, seed


def test_R43_date_is_the_new_york_date() -> None:
    assert puzzle_date(datetime(2026, 1, 2, 4, 59, tzinfo=UTC)) == date(2026, 1, 1)  # EST
    assert puzzle_date(datetime(2026, 1, 2, 5, 0, tzinfo=UTC)) == date(2026, 1, 2)
    assert puzzle_date(datetime(2026, 7, 2, 4, 0, tzinfo=UTC)) == date(2026, 7, 2)  # EDT


def test_R43_countdown_across_dst() -> None:
    # 2026-03-08 has 23 hours in New York, 2026-11-01 has 25
    assert seconds_to_next(datetime(2026, 3, 8, 5, 0, tzinfo=UTC)) == 23 * 3600
    assert seconds_to_next(datetime(2026, 11, 1, 4, 0, tzinfo=UTC)) == 25 * 3600


def test_R43_seed_is_stable_and_differs_by_date_and_kind() -> None:
    a = seed(date(2026, 1, 1), "who")
    assert a == seed(date(2026, 1, 1), "who")
    assert len({a, seed(date(2026, 1, 2), "who"), seed(date(2026, 1, 1), "grid")}) == 3
