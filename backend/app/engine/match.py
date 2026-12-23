"""Sport-neutral match maths: power, the win chance and seeded draws. docs/game-design.md."""

import random

from app.engine import tuning as t

Curve = tuple[float, float, float]  # slope, floor, cap


def power(ratings: dict[str, float], weights: dict[str, float]) -> float:
    """The weighted sum; a slot that is missing counts as 0."""
    return sum(w * ratings.get(slot, 0) for slot, w in weights.items())


def chance(mine: float, theirs: float, curve: Curve) -> float:
    """The chance `mine` beats `theirs`, from the gap relative to their mean."""
    slope, floor, cap = curve
    mean = (mine + theirs) / 2
    gap = (mine - theirs) / mean if mean else 0.0
    return min(cap, max(floor, 0.5 + slope * gap))


def boosted_chance(base: float, boosted: float, theirs: float, curve: Curve) -> float:
    """A boost never moves a mismatch that was already at the floor."""
    if chance(base, theirs, curve) <= curve[1]:
        return curve[1]
    return chance(boosted, theirs, curve)


def boost(
    ratings: dict[str, float],
    weights: dict[str, float],
    targets: list[str],
    step: float,
    most: int = t.BOOSTS_PER_GAME,
) -> dict[str, float]:
    """Each target adds `step` of the unboosted team power, to one slot or spread over "team"."""
    if len(targets) > most:
        raise ValueError("too many boosts")
    base = power(ratings, weights)
    out = dict(ratings)
    for target in targets:
        if target == "team":
            for slot, r in ratings.items():
                out[slot] += r * step
        elif ratings.get(target):
            out[target] += base * step / weights[target]
        else:
            raise ValueError("no card to boost there")
    return out


def wins(seed: str, p: float) -> bool:
    return random.Random(seed).random() < p
