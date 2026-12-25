"""XP, levels and streaks. Pure functions on a progress state, so they are easy to test."""

from datetime import date
from typing import Any

from app.engine import tuning as t

State = dict[str, Any]


def new_state() -> State:
    return {
        "xp": 0, "streak": 0, "best_streak": 0, "rounds": 0, "correct": 0, "modes": {},
        "days": {"last": None, "streak": 0, "played": 0, "freezes": 0},
    }  # fmt: skip


def level(xp: int) -> tuple[int, int, int]:
    """(level, xp into it, xp it takes); the last level takes 0."""
    n = 1
    while n < t.MAX_LEVEL:
        need = t.LEVEL_BASE + t.LEVEL_STEP * (n - 1)
        if xp < need:
            return n, xp, need
        xp -= need
        n += 1
    return n, 0, 0


def title(n: int) -> str:
    return next(name for start, name in reversed(t.TITLES) if n >= start)


def multiplier(streak: int) -> float:
    """`streak` counts earlier correct rounds in a row."""
    return min(t.STREAK_MAX, 1 + t.STREAK_STEP * streak)


def play_day(days: dict[str, Any], today: date) -> dict[str, Any]:
    """A missed day spends a freeze; every FREEZE_EVERY days played earns one."""
    last = date.fromisoformat(days["last"]) if days["last"] else None
    if last is not None and today <= last:
        return days
    missed = (today - last).days - 1 if last else 0
    streak, freezes = days["streak"] + 1, days["freezes"]
    if last is None or missed > freezes:
        streak = 1
    else:
        freezes -= missed
    played = days["played"] + 1
    if played % t.FREEZE_EVERY == 0:
        freezes = min(t.FREEZE_MAX, freezes + 1)
    best = max(days.get("best", days["streak"]), streak)
    return {
        "last": today.isoformat(), "streak": streak, "played": played, "freezes": freezes,
        "best": best,
    }  # fmt: skip


def record(state: State, mode: str, xp: int, correct: int, today: date, done: bool = True) -> State:
    """The state after one ended round; a given-up one (not `done`) is not a day played."""
    streak = state["streak"] + 1 if correct else 0
    m = state["modes"].get(mode, {"rounds": 0, "correct": 0, "best_xp": 0, "best_streak": 0})
    return state | {
        "xp": state["xp"] + xp,
        "streak": streak,
        "best_streak": max(state["best_streak"], streak),
        "rounds": state["rounds"] + 1,
        "correct": state["correct"] + correct,
        "modes": state["modes"]
        | {
            mode: {
                "rounds": m["rounds"] + 1,
                "correct": m["correct"] + correct,
                "best_xp": max(m["best_xp"], xp),
                "best_streak": max(m["best_streak"], streak),
            }
        },
        "days": play_day(state["days"], today) if xp and done else state["days"],
    }


def merge(mine: State, other: State) -> State:
    """Sums what was earned and keeps the best of each record. The account's live streak stays."""
    modes = dict(mine["modes"])
    for name, o in other["modes"].items():
        m = modes.get(name)
        modes[name] = (
            o
            if m is None
            else {k: (m[k] + o[k]) if k in ("rounds", "correct") else max(m[k], o[k]) for k in m}
        )
    a, b = mine["days"], other["days"]
    later = max(a, b, key=lambda d: (d["last"] or "", d["streak"]))
    look = {"avatar": other["avatar"]} if "avatar" in other and "avatar" not in mine else {}
    if "achievements" in mine or "achievements" in other:
        have, got = mine.get("achievements", {}), other.get("achievements", {})
        mine_n, other_n = mine.get("counts", {}), other.get("counts", {})
        look |= {
            "achievements": got | have,
            "counts": {k: max(mine_n.get(k, 0), other_n.get(k, 0)) for k in mine_n | other_n},
        }
    return (
        mine
        | look
        | {
            **{k: mine[k] + other[k] for k in ("xp", "rounds", "correct")},
            "best_streak": max(mine["best_streak"], other["best_streak"]),
            "modes": modes,
            "days": later
            | {
                "best": max(d.get("best", d["streak"]) for d in (a, b)),
                "played": max(a["played"], b["played"]),
                "freezes": max(a["freezes"], b["freezes"]),
            },
        }
    )
