"""Achievements and quests. Pure functions on the progress state; every number is counted by us.

An event is one paid round: {mode, correct, seconds, difficulty, surprise, hour, percent, score,
step, named}. Counters grow from events and an achievement is a counter reaching a goal.
"""

import random
from datetime import date
from typing import Any

from app.engine import progress
from app.engine import tuning as t

State = dict[str, Any]

# group -> (id, title, what it takes, counter, goal); the "secrets" stay hidden until earned
ACHIEVEMENTS: dict[str, list[tuple[str, str, str, str, int]]] = {
    "streaks": [
        ("streak_3", "Heating up", "3 correct rounds in a row", "best_streak", 3),
        ("streak_5", "Hat trick plus two", "5 correct rounds in a row", "best_streak", 5),
        ("streak_10", "On fire", "10 correct rounds in a row", "best_streak", 10),
        ("streak_15", "Unstoppable", "15 correct rounds in a row", "best_streak", 15),
        ("streak_25", "Perfect season", "25 correct rounds in a row", "best_streak", 25),
        ("days_3", "Regular", "Play 3 days in a row", "day_streak", 3),
        ("days_7", "Full week", "Play 7 days in a row", "day_streak", 7),
        ("days_30", "Iron man", "Play 30 days in a row", "day_streak", 30),
    ],
    "accuracy": [
        ("first", "First down", "Your first correct answer", "correct", 1),
        ("hard_10", "Film study", "10 hard or expert answers", "hard", 10),
        ("expert_1", "Deep cut", "An expert answer", "expert", 1),
        ("expert_10", "Scout", "10 expert answers", "expert", 10),
        ("sharp_75", "Sharp", "75% right after 20 rounds", "accuracy", 75),
        ("sharp_90", "Surgical", "90% right after 20 rounds", "accuracy", 90),
    ],
    "speed": [
        ("fast_1", "Quick slant", "Answer within 5 seconds", "fast5", 1),
        ("fast_10", "Hurry-up offense", "10 answers within 5 seconds", "fast5", 10),
        ("fast_50", "Two-minute drill", "50 answers within 5 seconds", "fast5", 50),
        ("blitz_1", "Blitz", "Answer within 3 seconds", "fast3", 1),
        ("blitz_10", "Edge rusher", "10 answers within 3 seconds", "fast3", 10),
        ("blitz_25", "Unfair reflexes", "25 answers within 3 seconds", "fast3", 25),
    ],
    "modes": [
        ("modes_3", "Utility player", "Play 3 modes", "modes", 3),
        ("modes_6", "Do it all", "Play 6 modes", "modes", 6),
        ("photo_25", "Face of the league", "25 photos named", "mode:player_identification", 25),
        ("stat_25", "Stat head", "25 statistical roulette wins", "mode:statistical_roulette", 25),
        # old NFL Roulette wins still count, so nobody goes backwards when the mode was retired
        ("wheel_25", "Link up", "25 Connections wins", "mode:connections+random_generator", 25),
        ("detective_25", "Private eye", "25 careers solved", "mode:career_detective", 25),
        ("grid_full", "Clean board", "Fill all nine grid squares", "full_grids", 1),
        ("draft_a", "All-Pro draft", "A lineup at 90% or better", "draft_percent", 90),
        ("endless_10", "Still standing", "Reach question 10 in Endless", "endless_step", 10),
        ("endless_2000", "Marathon", "2,000 points in one Endless run", "endless_score", 2000),
    ],
    "collection": [
        ("named_10", "Rookie class", "Name 10 different players", "named", 10),
        ("named_25", "Depth chart", "Name 25 different players", "named", 25),
        ("named_50", "Training camp", "Name 50 different players", "named", 50),
        ("named_100", "Full roster", "Name 100 different players", "named", 100),
        ("named_250", "Personnel office", "Name 250 different players", "named", 250),
        ("named_500", "Walking almanac", "Name 500 different players", "named", 500),
    ],
    "secrets": [
        ("night", "Night owl", "A correct answer between midnight and 5 a.m.", "night", 1),
        ("comeback", "Comeback", "A correct answer after 3 misses in a row", "comeback", 1),
        ("surprised", "Ready for anything", "Win a surprise round", "surprise", 1),
        ("draft_100", "The perfect draft", "A lineup at 100%", "draft_percent", 100),
        ("century", "Century", "100 rounds played", "rounds", 100),
        ("veteran", "Ten-year vet", "Reach level 25", "level", 25),
    ],
    "season": [
        ("champion", "Champion", "Win a season", "champion", 1),
        ("stage_10", "Ladder climber", "Beat stage 10 in Card battles", "stage_10", 1),
        ("stage_30", "Top of the ladder", "Beat stage 30 in Card battles", "stage_30", 1),
        ("upgraded_win", "Coached up", "Win a game with a card you upgraded", "upgraded_win", 1),
    ],
}  # fmt: skip
HIDDEN = "secrets"
FLAT = {a[0]: a for group in ACHIEVEMENTS.values() for a in group}

# id, title, counter, goal per level band, the feature it needs
DAILY: list[tuple[str, str, str, tuple[int, int, int], str | None]] = [
    ("answers", "Get {n} correct rounds", "correct", (3, 5, 8), None),
    ("hot", "Win {n} rounds in a row", "streak", (2, 3, 5), None),
    ("photo", "Name {n} players by photo", "mode:player_identification", (2, 3, 5), None),
    ("stat", "Win {n} statistical rounds", "mode:statistical_roulette", (2, 3, 4), None),
    # the id is kept so a quest saved before NFL Roulette was retired keeps its progress
    ("wheels", "Win {n} Connections rounds", "mode:connections", (1, 2, 3), "connections"),
    ("detective", "Solve careers: {n}", "mode:career_detective", (1, 2, 3), "detective"),
    ("grid", "Fill {n} grid squares", "squares", (3, 5, 7), "grid"),
    ("draft", "Finish a lineup at {n}% or better", "percent", (50, 65, 80), "dreamteam"),
    ("endless", "Reach question {n} in Endless", "step", (4, 7, 10), "endless"),
]
MOST = ("streak", "percent", "step")  # best single value, not a running total
WEEKLY = ("week", "Get {n} correct rounds this week", "correct", (20, 30, 45), None)


def band(level: int) -> int:
    return 0 if level < 5 else 1 if level < 18 else 2


def pick(day: date, level: int, on: set[str]) -> list[str]:
    """Three daily quests, the same for everyone in a level band on a date."""
    pool = [q[0] for q in DAILY if q[4] is None or q[4] in on]
    return random.Random(f"{day.isoformat()}:{band(level)}").sample(pool, 3)


def _week(day: date) -> str:
    y, w, _ = day.isocalendar()
    return f"{y}-{w}"


def current(state: State, today: date, on: set[str]) -> State:
    """This day's and week's quest records; yesterday's are dropped."""
    level = progress.level(state["xp"])[0]
    saved = state.get("quests", {})
    daily, weekly = saved.get("daily", {}), saved.get("weekly", {})
    if daily.get("day") != today.isoformat():
        daily = {
            "day": today.isoformat(),
            "band": band(level),
            "ids": pick(today, level, on),
            "n": {},
        }
    if weekly.get("week") != _week(today):
        weekly = {"week": _week(today), "band": band(level), "ids": [WEEKLY[0]], "n": {}}
    return {"daily": daily, "weekly": weekly}


def view(state: State, today: date, on: set[str]) -> list[dict[str, Any]]:
    by_id = {q[0]: q for q in (*DAILY, WEEKLY)}
    out = []
    for period, rec in current(state, today, on).items():
        for qid in rec["ids"]:
            _, title, _, goals, _ = by_id[qid]
            goal = goals[rec["band"]]
            out.append(
                {
                    "title": title.format(n=goal),
                    "value": min(goal, rec["n"].get(qid, 0)),
                    "goal": goal,
                    "weekly": period == "weekly",
                    "xp": t.WEEKLY_XP if period == "weekly" else t.QUEST_XP,
                }
            )
    return out


def _step(event: dict[str, Any]) -> dict[str, int]:
    """What one round adds to each quest counter."""
    won = int(event["correct"] > 0)
    out = {"correct": won, f"mode:{event['mode']}": won, "streak": event["streak"]}
    if event["mode"] == "grid":
        out["squares"] = event["correct"]
    if event["mode"] == "endless":
        out["step"] = event["step"]
    out["percent"] = int(event["percent"])
    return out


def _counts(old: dict[str, int], event: dict[str, Any]) -> dict[str, int]:
    c = dict(old)
    won = event["correct"] > 0

    def add(key: str, n: int = 1) -> None:
        c[key] = c.get(key, 0) + n

    def most(key: str, n: int) -> None:
        c[key] = max(c.get(key, 0), n)

    if won:
        for seconds in (3, 5):
            if event["seconds"] is not None and event["seconds"] <= seconds:
                add(f"fast{seconds}")
        if event["difficulty"] in ("hard", "expert"):
            add("hard")
        if event["difficulty"] == "expert":
            add("expert")
        if event["hour"] < 5:
            add("night")
        if c.get("misses", 0) >= 3:
            add("comeback")
        if event["surprise"]:
            add("surprise")
        if event["mode"] == "grid" and event["correct"] == 9:
            add("full_grids")
    add("played")
    add("won", int(won))  # rounds, not squares
    c["misses"] = 0 if won else c.get("misses", 0) + 1
    most("draft_percent", int(event["percent"]))
    most("endless_step", event["step"])
    most("endless_score", event["score"])
    most("named", event["named"])
    return c


def value(state: State, counter: str) -> int:
    if counter.startswith("mode:"):
        modes = counter[5:].split("+")
        return sum(int(state["modes"].get(m, {}).get("correct", 0)) for m in modes)
    if counter == "modes":
        return len(state["modes"])
    if counter == "day_streak":
        return int(state["days"]["streak"])
    if counter == "level":
        return progress.level(state["xp"])[0]
    if counter == "accuracy":
        won, played = (state.get("counts", {}).get(k, 0) for k in ("won", "played"))
        return 100 * won // played if played >= 20 else 0
    if counter in ("correct", "rounds", "best_streak"):
        return int(state[counter])
    return int(state.get("counts", {}).get(counter, 0))


def unlock(state: State, names: list[str], today: date) -> State:
    """Achievements earned outside a claimed round; an earlier date is kept."""
    if not names:
        return state
    have = state.get("achievements", {})
    return state | {"achievements": dict.fromkeys(names, today.isoformat()) | have}


def apply(
    state: State, event: dict[str, Any], today: date, on: set[str]
) -> tuple[State, list[str], list[str]]:
    """(the state after this round, achievement ids just earned, quest titles just finished).

    `state` already holds the round itself (progress.record ran first).
    """
    quests = current(state, today, on)
    before = view(state | {"quests": quests}, today, on)
    for rec in quests.values():
        n = dict(rec["n"])
        n["run"] = n.get("run", 0) + 1 if event["correct"] else 0  # this period's wins in a row
        for qid, _, counter, _, _ in (*DAILY, WEEKLY):
            if qid in rec["ids"]:
                got = _step(event | {"streak": n["run"]}).get(counter, 0)
                n[qid] = max(n.get(qid, 0), got) if counter in MOST else n.get(qid, 0) + got
        rec["n"] = n
    state = state | {"quests": quests, "counts": _counts(state.get("counts", {}), event)}
    done, xp = [], 0
    for old, new in zip(before, view(state, today, on), strict=True):
        if old["value"] < old["goal"] <= new["value"]:
            done.append(new["title"])
            xp += new["xp"]
    state = state | {"xp": state["xp"] + xp}
    have = state.get("achievements", {})
    earned = [a[0] for a in FLAT.values() if a[0] not in have and value(state, a[3]) >= a[4]]
    state = state | {"achievements": have | dict.fromkeys(earned, today.isoformat())}
    return state, earned, done


def broke(state: State) -> State:
    """A given-up round ends a quest's run of wins without counting toward anything."""
    quests = {k: r | {"n": r["n"] | {"run": 0}} for k, r in state.get("quests", {}).items()}
    return state | {"quests": quests} if quests else state
