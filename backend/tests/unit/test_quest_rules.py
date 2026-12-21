from datetime import date, timedelta

from app.engine import avatar, progress, quests

DAY = date(2026, 3, 2)
ON = {"grid", "detective", "dreamteam", "endless"}


def event(**kw: object) -> dict:
    return {
        "mode": "player_identification", "correct": 1, "seconds": 10.0, "difficulty": "medium",
        "surprise": None, "hour": 12, "percent": 0, "score": 0, "step": 0, "named": 1,
    } | kw  # fmt: skip


def play(state: dict, day: date = DAY, **kw: object) -> tuple[dict, list[str], list[str]]:
    e = event(**kw)
    state = progress.record(state, str(e["mode"]), 100, int(e["correct"]), day)  # type: ignore[call-overload]
    return quests.apply(state, e, day, ON)


def test_R115_forty_achievements_and_some_hidden() -> None:
    assert len(quests.FLAT) >= 40 and len(quests.ACHIEVEMENTS[quests.HIDDEN]) >= 5
    assert set(avatar.REWARDS) <= set(quests.FLAT) and len(avatar.REWARDS) == 5


def test_R115_each_is_earned_once() -> None:
    state, earned, _ = play(progress.new_state(), seconds=2.0)
    assert {"first", "fast_1", "blitz_1"} <= set(earned)
    assert "first" not in play(state)[1]


def test_R115_a_comeback_is_secret() -> None:
    state = progress.new_state()
    for _ in range(3):
        state = play(state, correct=0)[0]
    assert "comeback" in play(state)[1]


def test_R116_three_daily_quests_fixed_by_date_and_level() -> None:
    assert quests.pick(DAY, 1, ON) == quests.pick(DAY, 4, ON)
    assert len(set(quests.pick(DAY, 1, ON))) == 3
    assert all(
        q not in ("grid", "draft", "endless", "detective") for q in quests.pick(DAY, 1, set())
    )


def test_R116_a_finished_quest_pays_once_and_resets_next_day() -> None:
    state, done, paid = progress.new_state(), [], 0
    for _ in range(12):
        for mode in ("player_identification", "statistical_roulette", "random_generator",
                     "career_detective", "grid", "dream_team", "endless"):  # fmt: skip
            before = state["xp"]
            state, _, titles = play(
                state, mode=mode, correct=9 if mode == "grid" else 1, percent=99, step=20
            )
            done += titles
            paid += state["xp"] - before - 100
    view = quests.view(state, DAY, ON)
    assert len(done) == len(set(done)) == 4 == len(view)
    assert paid == 3 * 150 + 600 and all(q["value"] == q["goal"] for q in view)
    tomorrow = quests.view(state, DAY + timedelta(days=1), ON)
    assert [q["value"] for q in tomorrow if not q["weekly"]] == [0, 0, 0]


def test_R115_accuracy_counts_rounds_not_grid_squares() -> None:
    state = progress.new_state()
    for i in range(20):
        state = play(state, mode="grid", correct=9 if i < 5 else 0)[0]
    assert quests.value(state, "accuracy") == 25


def test_R116_a_streak_quest_ignores_yesterdays_streak() -> None:
    state = progress.new_state()
    for _ in range(10):
        state = play(state)[0]
    day = DAY
    while "hot" not in quests.pick(
        day := day + timedelta(days=1), progress.level(state["xp"])[0], ON
    ):
        pass
    state = play(state, day)[0]
    assert next(q for q in quests.view(state, day, ON) if "in a row" in q["title"])["value"] == 1
