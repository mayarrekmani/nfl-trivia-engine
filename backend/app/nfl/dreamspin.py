"""Dream Team spin draft: a constraint is spun before every pick.

The best possible score is the best way to take one different player from each spun constraint
and put each in a different slot.
"""

import heapq
import itertools
import random
from typing import Any

from sqlalchemy.orm import Session

from app.nfl import dreamteam as dt
from app.nfl.data import info

PACKS = ("team", "college", "decade", "theme")
RESPINS = 2
GRADES = ((97, "A+"), (90, "A"), (80, "B"), (65, "C"), (50, "D"), (0, "F"))


def grade(percent: float) -> str:
    return next(g for floor, g in GRADES if percent >= floor)


def daily_queue(db: Session, seed: int) -> list[str]:
    """Today's teams in spin order. A team has players for every slot, so none can be impossible."""
    teams = sorted(dt._values(db, "team", info(db).cutoff))
    order = random.Random(seed).sample(teams, len(teams))
    return (order * len(dt.SLOTS))[: len(dt.SLOTS) + RESPINS]


def constraint(db: Session, kind: str, value: str) -> dict[str, Any]:
    cutoff = info(db).cutoff
    return {
        "type": kind,
        "value": value,
        "label": dt._label(db, kind, value),
        "cutoff": cutoff,
    }


def spin(
    db: Session, pack: str, open_slots: list[str], used: set[str], spent: list[str]
) -> dict[str, Any]:
    """A constraint under which some open slot has an eligible player. No value repeats."""
    cutoff = info(db).cutoff
    values = [v for v in dt._values(db, pack, cutoff) if v not in spent]
    for value in random.sample(values, len(values)):
        c = constraint(db, pack, value)
        if any(
            p.player_id not in used and p.group in dt.SLOTS[s]
            for p in dt.pool(db, c, cutoff).values()
            for s in open_slots
        ):
            return c
    raise dt.NoValidConstraint


Lineup = list[tuple[str, dt.Candidate]]


def _relaxed(
    top: list[dict[str, list[dt.Candidate]]], banned: frozenset[tuple[int, str]]
) -> tuple[float, int, Lineup]:
    """The best assignment of slots to pools if a player could be used twice: a DP over slots."""
    states: dict[int, tuple[float, Lineup]] = {0: (0.0, [])}
    for i, row in enumerate(top):
        choice = [
            next((c for c in cands if (i, c.player_id) not in banned), None)
            for cands in row.values()
        ]
        after = dict(states)  # a pool may also stay unused
        for mask, (total, chosen) in states.items():
            for bit, (slot, c) in enumerate(zip(row, choice, strict=True)):
                if c is None or mask >> bit & 1:
                    continue
                key, value = mask | 1 << bit, total + c.value
                if key not in after or value > after[key][0]:
                    after[key] = (value, [*chosen, (slot, c)])
        states = after
    mask = max(states, key=lambda m: states[m][0])
    return states[mask][0], mask, states[mask][1]


def best(pools: list[dict[str, dt.Candidate]]) -> Lineup:
    """(slot, player) with the largest total: one player per pool, no slot or player twice.

    Exact: solve without the one-use rule, and where a player came up twice, try again without
    them in one of the two pools, best bound first.
    """
    ranked = [sorted(p.values(), key=lambda c: (-c.value, c.player_id)) for p in pools]
    # a player can be banned from a pool at most once per other pool, so this many is enough
    top = [
        {s: [c for c in r if c.group in g][: len(pools) * 2] for s, g in dt.SLOTS.items()}
        for r in ranked
    ]
    order = itertools.count()
    seen: set[frozenset[tuple[int, str]]] = set()
    queue: list[tuple[float, int, frozenset[tuple[int, str]], Lineup]] = []

    def push(banned: frozenset[tuple[int, str]]) -> None:
        if banned not in seen:
            seen.add(banned)
            value, _, chosen = _relaxed(top, banned)
            heapq.heappush(queue, (-value, next(order), banned, chosen))

    push(frozenset())
    while True:
        _, _, banned, chosen = heapq.heappop(queue)
        ids = [c.player_id for _, c in chosen]
        twice = next((p for p in ids if ids.count(p) > 1), None)
        if twice is None:
            return chosen
        holders = [i for i, p in enumerate(pools) if twice in p and (i, twice) not in banned]
        for keep in holders:  # only one of these pools may still offer them
            push(banned | {(i, twice) for i in holders if i != keep})
