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
from app.nfl import tiers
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
    db: Session,
    pack: str,
    open_slots: list[str],
    used: set[str],
    spent: list[str],
    difficulty: str = "medium",
) -> dict[str, Any]:
    """A constraint under which some open slot has an eligible player.

    A value repeats only when the pack has run out (there are three decades and four themes).
    """
    cutoff = info(db).cutoff
    every = dt._values(db, pack, cutoff)
    fresh = [v for v in every if v not in spent]
    again = [v for v in every if v in spent and v != spent[-1]]
    # the value just played comes last: better the same again than a draft that cannot finish
    last = [v for v in spent[-1:] if v in every]
    order = random.sample(fresh, len(fresh)) + random.sample(again, len(again)) + last
    famous = tiers.pool(db, difficulty) if difficulty == "easy" else None
    fallback = None
    for value in order:
        c = constraint(db, pack, value)
        found = dt.pool(db, c, cutoff)
        if any(
            p.player_id not in used and p.group in dt.SLOTS[s]
            for p in found.values()
            for s in open_slots
        ):
            if dt.well_known(found, famous, open_slots, used):
                return c
            fallback = fallback or c  # a thin pool of famous players still beats no spin
    if fallback:
        return fallback
    raise dt.NoValidConstraint


Lineup = list[tuple[str, dt.Candidate]]


ORDER = sorted(dt.SLOTS, key=lambda s: s == "FLEX")  # FLEX is filled from what is left


def _fill(
    ranked: dict[str, list[dt.Candidate]], slots: list[str], banned: set[str]
) -> Lineup | None:
    """Different players for these slots from one constraint; greedy is exact here."""
    used, out = set(banned), []
    for slot in slots:
        c = next((c for c in ranked[slot] if c.player_id not in used), None)
        if c is None:
            return None
        used.add(c.player_id)
        out.append((slot, c))
    return out


def best(pools: list[dict[str, dt.Candidate]]) -> Lineup:
    """(slot, player) with the largest total: one player per spin, no slot or player twice.

    Spins of the same constraint are one group that may fill that many slots. Exact: solve each
    set of groups ignoring that a player may be in two of them, and where one was used twice, try
    again with them left in only one group, best bound first.
    """
    groups: dict[frozenset[str], tuple[dict[str, dt.Candidate], int]] = {}
    for p in pools:
        key = frozenset(p)
        groups[key] = (p, groups.get(key, (p, 0))[1] + 1)
    ranked = [
        {
            s: sorted(
                (c for c in p.values() if c.group in g), key=lambda c: (-c.value, c.player_id)
            )
            for s, g in dt.SLOTS.items()
        }
        for p, _ in groups.values()
    ]
    counts = [n for _, n in groups.values()]
    masks = {
        m: [s for s in ORDER if m >> list(dt.SLOTS).index(s) & 1] for m in range(1 << len(dt.SLOTS))
    }

    def relaxed(banned: frozenset[tuple[int, str]]) -> tuple[float, Lineup]:
        states: dict[int, tuple[float, Lineup]] = {0: (0.0, [])}
        for i, (slots_of, n) in enumerate(zip(ranked, counts, strict=True)):
            out = {pid for g, pid in banned if g == i}
            options = []
            for m, slots in masks.items():
                if 0 < len(slots) <= n and (got := _fill(slots_of, slots, out)) is not None:
                    options.append((m, sum(c.value for _, c in got), got))
            after = dict(states)  # a group may also stay unused
            for mask, (total, chosen) in states.items():
                for m, value, got in options:
                    if mask & m:
                        continue
                    if mask | m not in after or total + value > after[mask | m][0]:
                        after[mask | m] = (total + value, chosen + got)
            states = after
        return max(states.values(), key=lambda x: x[0])

    order = itertools.count()
    seen: set[frozenset[tuple[int, str]]] = set()
    queue: list[tuple[float, int, frozenset[tuple[int, str]], Lineup]] = []

    def push(banned: frozenset[tuple[int, str]]) -> None:
        if banned not in seen:
            seen.add(banned)
            value, chosen = relaxed(banned)
            heapq.heappush(queue, (-value, next(order), banned, chosen))

    push(frozenset())
    keys = list(groups)
    while True:
        _, _, banned, chosen = heapq.heappop(queue)
        ids = [c.player_id for _, c in chosen]
        twice = next((p for p in ids if ids.count(p) > 1), None)
        if twice is None:
            return chosen
        holders = [i for i, k in enumerate(keys) if twice in k and (i, twice) not in banned]
        for keep in holders:  # only one of these groups may still offer them
            push(banned | {(i, twice) for i in holders if i != keep})
