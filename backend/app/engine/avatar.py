"""Avatar parts and when each unlocks. Sport-neutral; the drawing is in the web app."""

from app.engine import tuning as t

# how many of each; the first two of each are free, accessory 0 is "none"
PARTS = {"shape": 3, "helmet": 10, "mask": 4, "jersey": 10, "eyeblack": 4, "accessory": 8}
# jersey -1 is "team colour"; the number is text so that 00 and 0 differ
DEFAULT: dict[str, int | str] = {
    **dict.fromkeys(PARTS, 0),
    "jersey": -1,
    "number": "0",
    "nickname": "",
    "team": "",
}


def _locks() -> dict[str, list[int | None]]:
    """The level each part needs, dealt one kind at a time; None is left for achievements."""
    levels = iter(t.UNLOCK_LEVELS)
    locks: dict[str, list[int | None]] = {p: [0, 0] for p in PARTS}
    for i in range(2, max(PARTS.values())):
        for part, count in PARTS.items():
            if i < count:
                locks[part].append(next(levels, None))
    return locks


LOCKS = _locks()
# added after the others were dealt, so no level moves: the Champion trophy, won with a season
LOCKS["accessory"].append(None)
PARTS["accessory"] += 1
# the achievements that open the parts no level does
REWARDS = dict(
    zip(
        ("streak_10", "expert_10", "named_100", "grid_full", "days_30", "champion"),
        ((part, i) for part, locks in LOCKS.items() for i, n in enumerate(locks) if n is None),
        strict=True,
    )
)


def locks_for(earned: set[str]) -> dict[str, list[int | None]]:
    """LOCKS with the parts this player's achievements have opened set to free."""
    out = {part: list(locks) for part, locks in LOCKS.items()}
    for name, (part, i) in REWARDS.items():
        if name in earned:
            out[part][i] = 0
    return out


def next_unlock(level: int) -> int | None:
    return next((n for n in t.UNLOCK_LEVELS if n > level), None)


def locked(look: dict[str, int | str], level: int, earned: set[str]) -> str | None:
    """The first part of this look that is not unlocked yet."""
    for part, locks in locks_for(earned).items():
        if int(look[part]) < 0:
            continue
        need = locks[int(look[part])]
        if need is None or need > level:
            return part
    return None
