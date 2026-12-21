from datetime import date, timedelta

from app.engine import progress as p

DAY = date(2026, 3, 7)


def test_R101_one_medium_answer_levels_up_and_the_curve_slows() -> None:
    assert p.level(0) == (1, 0, 60)
    assert p.level(150)[0] == 2
    assert p.level(60 + 100) == (3, 0, 140)
    assert p.level(10**7) == (50, 0, 0)
    assert p.title(1) == "Rookie" and p.title(50) == "Hall of Famer"


def test_R103_streak_multiplier_is_capped_and_resets() -> None:
    assert p.multiplier(0) == 1 and p.multiplier(5) == 1.5 and p.multiplier(99) == 2
    s = p.record(p.new_state(), "grid", 100, 1, DAY)
    s = p.record(s, "grid", 10, 0, DAY)
    assert (s["streak"], s["best_streak"], s["rounds"], s["correct"]) == (0, 1, 2, 1)
    assert s["modes"]["grid"]["best_xp"] == 100


def test_R104_a_freeze_covers_a_missed_day_and_is_earned_weekly() -> None:
    days = p.new_state()["days"]
    for i in range(7):
        days = p.play_day(days, DAY + timedelta(days=i))
    assert (days["streak"], days["freezes"]) == (7, 1)
    days = p.play_day(days, DAY + timedelta(days=8))  # one day missed
    assert (days["streak"], days["freezes"]) == (8, 0)
    days = p.play_day(days, DAY + timedelta(days=10))  # and again, no freeze left
    assert days["streak"] == 1
    assert p.play_day(days, DAY) == days  # an older date changes nothing


def test_R105_merge_is_the_same_every_time() -> None:
    a = p.record(p.new_state(), "grid", 100, 1, DAY)
    b = p.record(p.new_state(), "grid", 300, 1, DAY + timedelta(days=1))
    m = p.merge(a, b)
    assert m == p.merge(a, b)
    assert (m["xp"], m["rounds"], m["modes"]["grid"]["best_xp"]) == (400, 2, 300)
    assert m["days"]["last"] == (DAY + timedelta(days=1)).isoformat()
