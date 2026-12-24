"""Sport-neutral match maths: power, the win chance. docs/game-design.md."""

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
