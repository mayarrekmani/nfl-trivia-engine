"""Avatar parts and when each unlocks. Sport-neutral; the drawing is in the web app."""

from app.engine import tuning as t

# how many of each; the first two of each are free, accessory 0 is "none"
PARTS = {"shape": 3, "helmet": 10, "mask": 4, "jersey": 10, "eyeblack": 4, "accessory": 8}
DEFAULT: dict[str, int | str] = {**dict.fromkeys(PARTS, 0), "number": 0, "nickname": ""}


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


def next_unlock(level: int) -> int | None:
    return next((n for n in t.UNLOCK_LEVELS if n > level), None)


def locked(look: dict[str, int | str], level: int) -> str | None:
    """The first part of this look the level has not unlocked."""
    for part, locks in LOCKS.items():
        need = locks[int(look[part])]
        if need is None or need > level:
            return part
    return None
